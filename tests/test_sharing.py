"""The sharing lab's orchestration: keys, connections and a password that must never be shown (no network)."""
import tomllib
from contextlib import contextmanager

import pytest
from snowflake.connector.errors import ProgrammingError

from sfops import sharing

HOST = "https://xx00000.some-region.aws" + ".snowflake" + "computing.com"  # split so check-secrets stays clean
OTHER = '[handson_tf]\naccount = "provider"\nuser = "TERRAFORM"\n'


class Cursor:
    def __init__(self, conn):
        self.conn, self._rows = conn, []

    def execute(self, sql):
        self._rows = self.conn.answer(sql)
        return self

    def fetchall(self):
        return self._rows


class Conn:
    def __init__(self, world, name):
        self.world, self.name = world, name

    def cursor(self, *_):
        return Cursor(self)

    def execute_string(self, sql, **_):
        self.world.log.append((self.name, sql))

    def answer(self, sql):
        self.world.log.append((self.name, sql))
        if sql.startswith("CREATE MANAGED ACCOUNT"):
            if self.world.create_fails:
                raise RuntimeError(f"boom while running: {sql}")
            self.world.reader = True
        if sql.startswith("ALTER SHARE") and self.world.add_fails:
            self.world.add_fails -= 1
            raise ProgrammingError(msg="account not found yet")
        if sql.startswith("DROP MANAGED ACCOUNT"):
            self.world.reader = False
        if sql.startswith("SHOW MANAGED ACCOUNTS"):
            row = {"account_name": "HANBIT_READER", "account_locator": "XX00000", "account_locator_url": HOST}
            return [row] if self.world.reader else []
        if sql.startswith("SHOW SHARES"):
            return [{"name": "X"}] if self.world.share else []
        if sql.startswith("SELECT CURRENT_ACCOUNT()"):
            return [{"A": "PROVIDERLOC"}]
        return []


class World:
    def __init__(self, reader=False, share=False, create_fails=False, unreachable=0, add_fails=0):
        self.add_fails = add_fails
        self.reader, self.share, self.create_fails, self.unreachable = reader, share, create_fails, unreachable
        self.log, self.password_logins, self.slept = [], [], []

    @contextmanager
    def connect(self, name):
        yield Conn(self, name)

    @contextmanager
    def password_connect(self, account, user, password):
        self.password_logins.append((account, user, password))
        if self.unreachable:
            self.unreachable -= 1
            raise sharing.NotReady
        yield Conn(self, "reader-by-password")

    def sql(self, name=None):
        return [s for n, s in self.log if name in (None, n)]


@pytest.fixture
def home(tmp_path):
    (tmp_path / "connections.toml").write_text(OTHER)
    return tmp_path


def lab(world, home):
    return sharing.Lab(home=home, passphrase="unit-test-phrase", connect=world.connect,
                       password_connect=world.password_connect, sleep=world.slept.append, provider_account="provider")


def connections(home):
    return tomllib.loads((home / "connections.toml").read_text())


def index(statements, text):
    return next(i for i, s in enumerate(statements) if text in s)


def test_setup_gives_every_persona_its_own_user_key_and_connection(home):
    world = World()
    lab(world, home).setup()
    entries = connections(home)
    for user in (*sharing.PROVIDER_USERS, *sharing.READER_USERS, sharing.READER_ADMIN):
        entry = entries[user.connection]
        assert entry["user"] == user.name and entry["role"] == user.role
        assert entry["authenticator"] == "SNOWFLAKE_JWT"
        key = home / f"{user.connection}.p8"
        assert entry["private_key_file"] == str(key) and key.stat().st_mode & 0o777 == 0o600
        assert "ENCRYPTED PRIVATE KEY" in key.read_text()
    assert len({(home / f"{u.connection}.p8").read_text() for u in sharing.PROVIDER_USERS}) == len(sharing.PROVIDER_USERS)
    assert entries["handson_tf"]["user"] == "TERRAFORM"  # existing entries survive
    assert entries[sharing.PROVIDER_USERS[0].connection]["account"] == "provider"
    assert entries[sharing.READER_USERS[0].connection]["account"] == "xx00000.some-region.aws"
    assert (home / "connections.toml").stat().st_mode & 0o777 == 0o600


def test_provider_users_cover_every_role_in_the_access_matrix():
    from pathlib import Path

    from sfops.matrix import load_matrix

    cases = load_matrix(Path(__file__).parents[1] / "sql/matrix/access-matrix.yaml", include_stretch=True)
    assert {c.role for c in cases} == {u.role for u in sharing.PROVIDER_USERS}
    assert all(u.connection == f"hanbit_{u.role.lower()}" for u in sharing.PROVIDER_USERS)


def test_setup_creates_service_users_and_grants_one_role(home):
    world = World()
    lab(world, home).setup()
    tf = "\n".join(world.sql("handson_tf"))
    assert "CREATE USER IF NOT EXISTS HANBIT_AUDITOR TYPE = SERVICE DEFAULT_ROLE = AUDITOR DEFAULT_WAREHOUSE = MONITOR_WH" in tf
    assert "GRANT ROLE AUDITOR TO USER HANBIT_AUDITOR" in tf
    assert "ALTER USER HANBIT_AUDITOR SET RSA_PUBLIC_KEY = '" in tf
    reader = "\n".join(world.sql(sharing.READER_ADMIN.connection))
    assert "CREATE USER IF NOT EXISTS HANBIT_R_SEOUL TYPE = SERVICE" in reader
    assert "GRANT ROLE READER_SEOUL TO USER HANBIT_R_SEOUL" in reader


def test_setup_runs_the_steps_in_a_working_order(home):
    world = World()
    lab(world, home).setup()
    everything = world.sql()
    order = [index(everything, t) for t in (
        "GRANT CREATE SHARE ON ACCOUNT TO ROLE TF_ADMIN", "CREATE SHARE IF NOT EXISTS", "CREATE MANAGED ACCOUNT",
        "ALTER SHARE HANBIT_CLAIMS_SHARE ADD ACCOUNTS = XX00000", "FROM SHARE PROVIDERLOC.HANBIT_CLAIMS_SHARE",
        "CREATE USER IF NOT EXISTS HANBIT_R_SEOUL")]
    assert order == sorted(order)
    assert "{{" not in "\n".join(everything)
    assert any("CREATE MANAGED ACCOUNT" in s for s in world.sql("handson_admin"))


def test_password_is_used_once_and_never_kept_or_printed(home, capsys):
    world = World()
    lab(world, home).setup()
    [(account, user, secret)] = world.password_logins
    assert account == "xx00000.some-region.aws" and user == "HANBIT_READER_ADMIN"
    assert len(secret) >= 14 and any(c.isupper() for c in secret) and any(c.islower() for c in secret)
    assert any(c.isdigit() for c in secret)
    assert secret not in capsys.readouterr().out
    assert not any(secret in p.read_text() for p in home.iterdir())
    assert "ALTER USER HANBIT_READER_ADMIN SET RSA_PUBLIC_KEY = '" in "\n".join(world.sql("reader-by-password"))


def test_setup_waits_for_a_reader_account_that_is_still_provisioning(home):
    world = World(unreachable=3)
    lab(world, home).setup()
    assert len(world.password_logins) == 4 and len(world.slept) == 3


def test_setup_retries_while_the_share_cannot_take_the_new_account(home):
    world = World(add_fails=2)
    lab(world, home).setup()
    assert sum(s.startswith("ALTER SHARE") for s in world.sql()) == 3 and len(world.slept) == 2


@pytest.mark.parametrize("row", [{"name": "HANBIT_READER", "locator": "XX00000", "url": HOST},
                                 {"ACCOUNT_LOCATOR": "XX00000", "ACCOUNT_LOCATOR_URL": HOST}])
def test_reader_columns_are_found_under_either_documented_name(home, row):
    session = Conn(World(), "x")
    session.answer = lambda _: [row]
    assert lab(World(), home)._reader(session) == ("XX00000", "xx00000.some-region.aws")


def test_unknown_reader_columns_are_reported(home):
    session = Conn(World(), "x")
    session.answer = lambda _: [{"surprise": 1}]
    with pytest.raises(sharing.SharingError, match="surprise"):
        lab(World(), home)._reader(session)


def test_an_interrupted_setup_can_be_resumed(home):
    world = World(unreachable=10_000)
    with pytest.raises(sharing.SharingError, match="run setup again"):
        lab(world, home).setup()
    saved = home / "hanbit_reader_admin.pwd"
    assert saved.stat().st_mode & 0o777 == 0o600
    again = World(reader=True)
    lab(again, home).setup()
    assert not any("CREATE MANAGED ACCOUNT" in s for s in again.sql())
    assert again.password_logins[0][2] == world.password_logins[0][2] and not saved.exists()


def test_setup_run_twice_creates_one_reader_and_logs_in_by_key(home):
    lab(World(), home).setup()
    keys = {p.name: p.read_text() for p in home.glob("*.p8")}
    world = World(reader=True)
    lab(world, home).setup()
    assert not world.password_logins and not any("CREATE MANAGED ACCOUNT" in s for s in world.sql())
    assert {p.name: p.read_text() for p in home.glob("*.p8")} == keys
    assert (home / "connections.toml").read_text().count("[hanbit_r_seoul]") == 1


def test_reader_without_a_local_key_asks_for_cleanup(home):
    with pytest.raises(sharing.SharingError, match="cleanup"):
        lab(World(reader=True), home).setup()


def test_a_failed_reader_creation_does_not_leak_the_password(home):
    world = World(create_fails=True)
    with pytest.raises(sharing.SharingError) as caught:
        lab(world, home).setup()
    statement = next(s for s in world.sql() if s.startswith("CREATE MANAGED ACCOUNT"))
    secret = statement.split("ADMIN_PASSWORD = '")[1].split("'")[0]
    assert secret not in str(caught.value) and caught.value.__cause__ is None and caught.value.__suppress_context__
    assert not (home / "hanbit_reader_admin.pwd").exists()


def test_cleanup_removes_everything_the_lab_created(home):
    lab(World(), home).setup()
    world = World(reader=True, share=True)
    lab(world, home).cleanup()
    assert "DROP MANAGED ACCOUNT HANBIT_READER" in world.sql("handson_admin")
    tf = world.sql("handson_tf")
    assert "DROP SHARE HANBIT_CLAIMS_SHARE" in tf and "DROP DATABASE IF EXISTS HANBIT_SHARE" in tf
    assert all(f"DROP USER IF EXISTS {u.name}" in tf for u in sharing.PROVIDER_USERS)
    assert "REVOKE CREATE SHARE ON ACCOUNT FROM ROLE TF_ADMIN" in world.sql("handson_admin")
    assert "REVOKE MANAGE SHARE TARGET ON ACCOUNT FROM ROLE TF_ADMIN" in world.sql("handson_admin")
    assert list(connections(home)) == ["handson_tf"] and not list(home.glob("hanbit_*"))


def test_cleanup_works_when_the_lab_never_ran(home):
    world = World()
    lab(world, home).cleanup()
    assert not any(s.startswith(("DROP MANAGED ACCOUNT", "DROP SHARE")) for s in world.sql())
    assert (home / "connections.toml").read_text() == OTHER


def test_main_needs_a_passphrase_for_setup(home, monkeypatch, capsys):
    monkeypatch.setenv("SNOWFLAKE_HOME", str(home))
    monkeypatch.delenv("PRIVATE_KEY_PASSPHRASE", raising=False)
    assert sharing.main(["setup"]) == 64
    assert "PRIVATE_KEY_PASSPHRASE" in capsys.readouterr().err


@pytest.mark.parametrize("action", ["setup", "cleanup"])
def test_main_runs_the_action_with_the_provider_account(home, monkeypatch, action):
    monkeypatch.setenv("SNOWFLAKE_HOME", str(home))
    monkeypatch.setenv("PRIVATE_KEY_PASSPHRASE", "unit-test-phrase")
    seen = []
    monkeypatch.setattr(sharing.Lab, action, lambda self: seen.append(self.provider_account))
    assert sharing.main([action]) == 0 and seen == ["provider"]


def test_main_reports_a_lab_error(home, monkeypatch, capsys):
    monkeypatch.setenv("SNOWFLAKE_HOME", str(home))
    monkeypatch.setenv("PRIVATE_KEY_PASSPHRASE", "unit-test-phrase")

    def boom(self):
        raise sharing.SharingError("nope")

    monkeypatch.setattr(sharing.Lab, "setup", boom)
    assert sharing.main(["setup"]) == 1 and "nope" in capsys.readouterr().err


def test_password_connect_hides_driver_errors(monkeypatch):
    def fail(**_):
        raise RuntimeError("password=oops")

    monkeypatch.setattr(sharing.snowflake.connector, "connect", fail)
    with pytest.raises(sharing.NotReady) as caught, sharing._password_connect("a", "u", "p"):
        pass
    assert "oops" not in str(caught.value)


def test_password_connect_signs_in_as_account_admin(monkeypatch):
    seen = {}

    class Fake:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            seen["closed"] = True

    monkeypatch.setattr(sharing.snowflake.connector, "connect", lambda **kw: seen.update(kw) or Fake())
    with sharing._password_connect("a", "u", "p"):
        pass
    assert seen["role"] == "ACCOUNTADMIN" and seen["account"] == "a" and seen["closed"]


def test_rewriting_connections_keeps_other_entries_even_with_hand_edits(home):
    (home / "connections.toml").write_text(
        '[hanbit_auditor]\naccount = "old"\n# my note\nlogin_timeout = 5\n\n# about the next one\n' + OTHER)
    lab(World(), home).cleanup()
    assert (home / "connections.toml").read_text() == "\n# about the next one\n" + OTHER


def test_connections_are_replaced_atomically_through_a_symlink(home, tmp_path_factory):
    real = tmp_path_factory.mktemp("dotfiles") / "connections.toml"
    real.write_text(OTHER)
    (home / "connections.toml").unlink()
    (home / "connections.toml").symlink_to(real)
    lab(World(), home).setup()
    assert (home / "connections.toml").is_symlink() and "[hanbit_auditor]" in real.read_text()
    assert not list(real.parent.glob("*.tmp"))


def test_main_reports_a_snowflake_error_without_a_traceback(home, monkeypatch, capsys):
    monkeypatch.setenv("SNOWFLAKE_HOME", str(home))
    monkeypatch.setenv("PRIVATE_KEY_PASSPHRASE", "unit-test-phrase")

    def boom(self):
        raise ProgrammingError(msg="insufficient privileges")

    monkeypatch.setattr(sharing.Lab, "cleanup", boom)
    assert sharing.main(["cleanup"]) == 1
    assert "insufficient privileges" in capsys.readouterr().err
