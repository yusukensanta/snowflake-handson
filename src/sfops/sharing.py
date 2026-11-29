"""The data sharing lab (guide 04b): a share, a reader account and one key-pair user per persona.

setup creates, cleanup drops. Run them through scripts/sharing-lab, which previews unless --execute is given.
Account identifiers are read at run time. The reader admin password is generated here, used once to register a
key, never printed, and kept in a 0600 file only while that registration is pending (so setup can be resumed).
"""
from __future__ import annotations

import argparse
import base64
import os
import re
import secrets
import string
import sys
import time
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import snowflake.connector
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from snowflake.connector import DictCursor
from snowflake.connector.errors import Error, ProgrammingError

from . import conn

SHARE = "HANBIT_CLAIMS_SHARE"
DATABASE = "HANBIT_SHARE"
MOUNTED = "HANBIT_SHARED"  # the shared database, as the reader account names it
READER = "HANBIT_READER"
COMMENT = "snowflake-handson sharing lab"
PRIVILEGES = ("CREATE SHARE", "MANAGE SHARE TARGET")  # TF_ADMIN needs these only for this lab
SQL_DIR = Path(__file__).resolve().parents[2] / "sql" / "sharing"
ATTEMPTS, PAUSE_SECONDS = 20, 30  # a new reader account can take several minutes to become usable


@dataclass(frozen=True)
class User:
    """A service user that holds exactly one role, with a key and a connection entry of the same name."""

    name: str
    role: str
    warehouse: str

    @property
    def connection(self) -> str:
        return self.name.lower()


PROVIDER_USERS = tuple(User(f"HANBIT_{role}", role, warehouse) for role, warehouse in (
    ("CLAIMS_ADJUSTER", "BI_WH"), ("UNDERWRITER", "BI_WH"), ("LOAN_OFFICER", "BI_WH"),
    ("MARKETING_ANALYST", "BI_WH"), ("FRAUD_ANALYST", "BI_WH"), ("FINANCE_CONTROLLER", "BI_WH"),
    ("AUDITOR", "MONITOR_WH"), ("DATA_PLATFORM_ENGINEER", "TRANSFORM_WH")))
READER_USERS = tuple(User(f"HANBIT_R_{persona}", f"READER_{persona}", "READER_WH")
                     for persona in ("SEOUL", "BUSAN", "PII"))
READER_ADMIN = User("HANBIT_READER_ADMIN", "ACCOUNTADMIN", "READER_WH")


class SharingError(RuntimeError):
    """A step failed. Messages never contain credential values."""


class NotReady(Exception):
    """The reader account did not accept a sign-in (usually because it is still being created)."""


@contextmanager
def _password_connect(account: str, user: str, password: str) -> Generator[Any, None, None]:
    try:
        session = snowflake.connector.connect(
            account=account, user=user, password=password, role="ACCOUNTADMIN", login_timeout=30)
    except Exception as exc:  # noqa: BLE001 - never forward driver text: it may echo parameters
        raise NotReady(f"{type(exc).__name__} {getattr(exc, 'errno', '')}".strip()) from None
    with session:
        yield session


def _sql(session: Any, statement: str) -> list[dict]:
    cursor = session.cursor(DictCursor)
    cursor.execute(statement)
    return cursor.fetchall()


def _write_private(path: Path, data: bytes) -> None:
    """Replace the file in one step (through a symlink), readable by the owner only."""
    target = path.resolve()
    draft = target.with_name(f"{target.name}.tmp")
    fd = os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        os.fchmod(fh.fileno(), 0o600)
        fh.write(data)
    os.replace(draft, target)


def _new_password() -> str:
    """Meets the default policy: 14+ characters with upper case, lower case and a digit."""
    alphabet = string.ascii_letters + string.digits
    while True:
        candidate = "".join(secrets.choice(alphabet) for _ in range(32))
        if all(any(c in group for c in candidate)
               for group in (string.ascii_lowercase, string.ascii_uppercase, string.digits)):
            return candidate


def _without_entry(text: str, name: str) -> str:
    """connections.toml text minus one [name] table; every other line is left alone."""
    body = r"(?:(?:[A-Za-z_][\w-]*[ \t]*=|#).*\n?)*"  # its keys and the comments among them
    return re.sub(rf"\n?^\[{name}\]\n{body}", "", text, flags=re.MULTILINE)


def _first(row: dict, *columns: str) -> str:
    for column in columns:
        if row.get(column):
            return str(row[column])
    raise SharingError(f"SHOW MANAGED ACCOUNTS has none of {columns}; it returned {sorted(row)}")


@dataclass
class Lab:
    home: Path  # the directory of connections.toml; keys are stored next to it
    passphrase: str
    provider_account: str  # account identifier used by the existing handson_tf connection
    connect: Callable[[str], AbstractContextManager[Any]] = conn.connect
    password_connect: Callable[[str, str, str], AbstractContextManager[Any]] = _password_connect
    sleep: Callable[[float], None] = time.sleep

    @property
    def _pending_password(self) -> Path:
        return self.home / f"{READER_ADMIN.connection}.pwd"

    def _key_path(self, user: User) -> Path:
        return self.home / f"{user.connection}.p8"

    def setup(self) -> None:
        with self.connect("handson_admin") as admin, self.connect("handson_tf") as tf:
            _sql(admin, "USE ROLE ACCOUNTADMIN")  # only for the grants and the reader account
            reader = self._reader(admin)
            if reader and not (self._pending_password.exists()
                               or self._key_path(READER_ADMIN).exists()):
                raise SharingError(f"reader account {READER} exists but this machine has no key "
                                   "for it; run cleanup, then setup")
            for privilege in PRIVILEGES:
                _sql(admin, f"GRANT {privilege} ON ACCOUNT TO ROLE TF_ADMIN")
            tf.execute_string((SQL_DIR / "provider.sql").read_text(), remove_comments=True)
            print(f"[ok] {DATABASE} and share {SHARE}")
            for user in PROVIDER_USERS:
                self._user(tf, user, self.provider_account)
            print(f"[ok] {len(PROVIDER_USERS)} persona users in this account")
            if not reader:
                self._create_reader(admin)
                reader = self._reader(admin)
            if not reader:
                raise SharingError(f"{READER} is not listed yet; run setup again in a minute")
            locator, account = reader
            self._write_connection(READER_ADMIN, account)
            if self._pending_password.exists():
                self._register_admin_key(account)
            self._wait(lambda: _sql(tf, f"ALTER SHARE {SHARE} ADD ACCOUNTS = {locator}"),
                       ProgrammingError, "the reader account cannot be added to the share yet")
            print(f"[ok] share added to reader account {READER}")
            provider = _sql(tf, "SELECT CURRENT_ACCOUNT() AS A")[0]["A"]
        with self.connect(READER_ADMIN.connection) as session:
            _sql(session, "USE ROLE ACCOUNTADMIN")
            if not _sql(session, f"SHOW DATABASES LIKE '{MOUNTED}'"):
                _sql(session, f"CREATE DATABASE {MOUNTED} FROM SHARE {provider}.{SHARE}")
            session.execute_string((SQL_DIR / "reader.sql").read_text(), remove_comments=True)
            for user in READER_USERS:
                self._user(session, user, account)
        names = ", ".join(u.connection for u in READER_USERS)
        print(f"[ok] reader account ready; try: snow sql -c {READER_USERS[0].connection}")
        print(f"[ok] reader connections: {names}, {READER_ADMIN.connection} (its admin)")

    def cleanup(self) -> None:
        with self.connect("handson_admin") as admin, self.connect("handson_tf") as tf:
            _sql(admin, "USE ROLE ACCOUNTADMIN")
            if _sql(admin, f"SHOW MANAGED ACCOUNTS LIKE '{READER}'"):
                _sql(admin, f"DROP MANAGED ACCOUNT {READER}")
                print(f"[ok] dropped reader account {READER}")
            if _sql(tf, f"SHOW SHARES LIKE '{SHARE}'"):
                _sql(tf, f"DROP SHARE {SHARE}")
                print(f"[ok] dropped share {SHARE}")
            _sql(tf, f"DROP DATABASE IF EXISTS {DATABASE}")
            for user in PROVIDER_USERS:
                _sql(tf, f"DROP USER IF EXISTS {user.name}")
            for privilege in PRIVILEGES:
                _sql(admin, f"REVOKE {privilege} ON ACCOUNT FROM ROLE TF_ADMIN")
        self._forget_local_files()
        print("[ok] removed the lab's database, users, keys and connections")

    def _reader(self, admin: Any) -> tuple[str, str] | None:
        """(account locator, account identifier for connections), or None when there is no reader."""
        rows = _sql(admin, f"SHOW MANAGED ACCOUNTS LIKE '{READER}'")
        if not rows:
            return None
        row = {str(k).lower(): v for k, v in rows[0].items()}
        # The documentation names these columns in two ways, so accept both.
        locator = _first(row, "account_locator", "locator")
        url = _first(row, "account_locator_url", "url", "account_url")
        return locator, url.removeprefix("https://").split(".snowflakecomputing")[0]

    def _create_reader(self, admin: Any) -> None:
        password = _new_password()
        _write_private(self._pending_password, password.encode())  # saved first, so a crash resumes
        try:
            _sql(admin, f"CREATE MANAGED ACCOUNT {READER} ADMIN_NAME = {READER_ADMIN.name}, "
                        f"ADMIN_PASSWORD = '{password}', TYPE = READER, COMMENT = '{COMMENT}'")
        except Exception as exc:  # noqa: BLE001 - the driver text may quote the statement
            self._pending_password.unlink()
            raise SharingError(
                f"CREATE MANAGED ACCOUNT failed (errno {getattr(exc, 'errno', None)}); the statement "
                "holds a password, so its text is withheld. Check the managed account limit with "
                "SHOW MANAGED ACCOUNTS") from None
        print(f"[ok] created reader account {READER}")

    def _register_admin_key(self, account: str) -> None:
        public = self._public_key(READER_ADMIN)

        def register() -> None:
            password = self._pending_password.read_text()
            with self.password_connect(account, READER_ADMIN.name, password) as session:
                _sql(session, f"ALTER USER {READER_ADMIN.name} SET RSA_PUBLIC_KEY = '{public}'")

        self._wait(register, NotReady, "the reader account is not reachable yet")
        self._pending_password.unlink()
        print("[ok] reader admin signs in with its key; the password was discarded")

    def _wait(self, action: Callable[[], object], error: type[Exception], what: str) -> None:
        for attempt in range(1, ATTEMPTS + 1):
            try:
                action()
                return
            except error as exc:
                if attempt == ATTEMPTS:
                    raise SharingError(
                        f"{what} ({exc}); wait a few minutes and run setup again") from None
                print(f"[wait] {what}; retrying in {PAUSE_SECONDS}s ({attempt}/{ATTEMPTS})")
                self.sleep(PAUSE_SECONDS)

    def _user(self, session: Any, user: User, account: str) -> None:
        public = self._public_key(user)
        _sql(session, f"CREATE USER IF NOT EXISTS {user.name} TYPE = SERVICE DEFAULT_ROLE = {user.role} "
                      f"DEFAULT_WAREHOUSE = {user.warehouse} COMMENT = '{COMMENT}'")
        _sql(session, f"ALTER USER {user.name} SET RSA_PUBLIC_KEY = '{public}'")
        _sql(session, f"GRANT ROLE {user.role} TO USER {user.name}")
        self._write_connection(user, account)

    def _public_key(self, user: User) -> str:
        """Base64 public key for RSA_PUBLIC_KEY, creating the encrypted private key on first use."""
        path, secret = self._key_path(user), self.passphrase.encode()
        if path.exists():
            public = serialization.load_pem_private_key(path.read_bytes(), password=secret).public_key()
        else:
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            _write_private(path, key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                serialization.BestAvailableEncryption(secret)))
            public = key.public_key()
        der = public.public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        return base64.b64encode(der).decode()

    def _write_connection(self, user: User, account: str) -> None:
        path = self.home / "connections.toml"
        text = _without_entry(path.read_text() if path.exists() else "", user.connection)
        text += (f'\n[{user.connection}]\naccount = "{account}"\nuser = "{user.name}"\n'
                 f'authenticator = "SNOWFLAKE_JWT"\nprivate_key_file = "{self._key_path(user)}"\n'
                 f'role = "{user.role}"\nwarehouse = "{user.warehouse}"\n')
        _write_private(path, text.encode())

    def _forget_local_files(self) -> None:
        config = self.home / "connections.toml"
        users = (*PROVIDER_USERS, *READER_USERS, READER_ADMIN)
        if config.exists():
            before = text = config.read_text()
            for user in users:
                text = _without_entry(text, user.connection)
            if text != before:
                _write_private(config, text.encode())
        for user in users:
            self._key_path(user).unlink(missing_ok=True)
        self._pending_password.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sharing-lab")
    parser.add_argument("action", choices=["setup", "cleanup"])
    action = parser.parse_args(argv).action
    passphrase = os.environ.get("PRIVATE_KEY_PASSPHRASE", "")
    if action == "setup" and not passphrase:
        print("[error] export PRIVATE_KEY_PASSPHRASE first (guide 01)", file=sys.stderr)
        return 64
    home = Path(os.environ.get("SNOWFLAKE_HOME", Path.home() / ".snowflake"))
    try:
        account = conn.load_profile("handson_tf")["account"]
        lab = Lab(home=home, passphrase=passphrase, provider_account=account)
        getattr(lab, action)()
    except (SharingError, conn.ConnectionConfigError) as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1
    except Error as exc:  # a statement failed; both actions are safe to run again
        print(f"[error] Snowflake: {exc.msg} (errno {exc.errno})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
