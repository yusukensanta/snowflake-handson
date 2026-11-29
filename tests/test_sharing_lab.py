"""The sharing lab's SQL, matrix and guides stay consistent with each other and with the lab's boundaries."""
import re
from pathlib import Path

import pytest

from sfops import sharing
from sfops.matrix import load_matrix

ROOT = Path(__file__).parents[1]


def code(name: str) -> str:
    return re.sub(r"--.*", "", (ROOT / "sql/sharing" / name).read_text())


def test_provider_script_stays_out_of_the_pipeline_databases():
    sql = code("provider.sql")
    assert set(re.findall(r"\bHANBIT_[A-Z_]+", sql)) == {"HANBIT_SHARE", "HANBIT_CLAIMS_SHARE"}
    assert "ACCOUNTADMIN" not in sql


def test_shared_policies_use_database_roles_and_a_local_mapping_table():
    sql = code("provider.sql")
    rap = sql.split("ROW ACCESS POLICY IF NOT EXISTS HANBIT_SHARE.POLICIES.RAP_SHARE")[1].split(";")[0]
    assert "IS_DATABASE_ROLE_IN_SESSION(A.DB_ROLE)" in rap and "HANBIT_SHARE.POLICIES.REGION_ACCESS" in rap
    assert "CURRENT_ROLE" not in sql
    for role in ("SEOUL_READER", "BUSAN_READER", "PII_READER"):
        assert f"GRANT DATABASE ROLE HANBIT_SHARE.{role} TO SHARE HANBIT_CLAIMS_SHARE" in sql


def test_one_policy_is_deliberately_written_to_fail_open():
    sql = code("provider.sql")
    body = sql.split("MASK_AMOUNT_OPEN")[1].split(";")[0]
    assert "WHEN IS_ROLE_IN_SESSION('MARKETING_ANALYST') THEN NULL ELSE VAL END" in body


def test_reader_compute_is_capped():
    sql = code("reader.sql")
    assert "CREDIT_QUOTA = 1 " in sql and "ON 100 PERCENT DO SUSPEND_IMMEDIATE" in sql
    assert "ALTER WAREHOUSE READER_WH SET RESOURCE_MONITOR = READER_MONITOR" in sql
    assert "AUTO_SUSPEND = 60" in sql
    for user in sharing.READER_USERS:
        assert f"CREATE ROLE IF NOT EXISTS {user.role}" in sql


def test_share_matrix_uses_only_lab_connections_and_covers_both_accounts():
    cases = load_matrix(ROOT / "sql/matrix/share-matrix.yaml")
    users = {u.connection: u for u in (*sharing.PROVIDER_USERS, *sharing.READER_USERS)}
    assert all(c.connection in users and users[c.connection].role == c.role for c in cases)
    assert {u.connection for u in sharing.READER_USERS} <= {c.connection for c in cases}
    assert {c.object.split(".")[0] for c in cases} == {"HANBIT_SHARE", "HANBIT_SHARED"}


@pytest.mark.parametrize("guides", ["docs/guides", "docs/ja/guides"])
def test_guide_covers_setup_checks_revoke_and_cleanup(guides):
    text = (ROOT / guides / "04b-sharing.md").read_text()
    for command in ("scripts/sharing-lab setup --execute", "scripts/access-matrix --per-user",
                    "scripts/access-matrix --matrix sql/matrix/share-matrix.yaml",
                    "snow sql -c hanbit_r_seoul", "REVOKE DATABASE ROLE HANBIT_SHARED.SEOUL_READER",
                    "scripts/sharing-lab cleanup --execute"):
        assert command in text, command
