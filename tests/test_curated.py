import re
import subprocess
from pathlib import Path

import pytest

from hanbit_gen.curated import curated_dynamic_tables_sql, dmf_sql
from hanbit_gen.schema import DOMAINS, SCHEMAS

ROOT = Path(__file__).parents[1]


def test_one_dynamic_table_per_domain_with_target_lag_and_warehouse():
    sql = curated_dynamic_tables_sql()
    for d in DOMAINS:
        assert f"CREATE DYNAMIC TABLE IF NOT EXISTS HANBIT_CURATED.{d.upper()}.{d.upper()}" in sql
    assert sql.count("TARGET_LAG = '1 hour'") == len(DOMAINS)
    assert sql.count("WAREHOUSE = TRANSFORM_WH") == len(DOMAINS)


@pytest.mark.parametrize("domain", DOMAINS)
def test_each_table_unions_the_batch_and_streaming_sources(domain):
    d = domain.upper()
    body = curated_dynamic_tables_sql().split(f"HANBIT_CURATED.{d}.{d}\n")[1].split(";")[0]
    cols = ",\n    ".join(c.name.upper() for c in SCHEMAS[domain])
    # explicit columns, not SELECT *: UNION ALL matches by position
    assert (
        f"FROM (\n  SELECT\n    {cols}\n  FROM HANBIT_RAW.{d}.{d}\n  UNION ALL\n"
        f"  SELECT\n    {cols}\n  FROM HANBIT_RAW.{d}.{d}_STREAM\n) AS R"
    ) in body
    # deduplication runs over the union, so a row delivered by both paths is kept once
    assert body.index("UNION ALL") < body.index("QUALIFY")


def test_dedupes_on_first_column_keeping_latest_batch():
    sql = curated_dynamic_tables_sql()
    assert "QUALIFY ROW_NUMBER() OVER (PARTITION BY CLAIM_ID ORDER BY UPDATED_AT DESC NULLS LAST) = 1" in sql


def test_sensitive_columns_keep_names_so_tag_policies_apply():
    sql = curated_dynamic_tables_sql()
    for c in SCHEMAS["claims"]:
        assert c.name.upper() in sql


def test_pseudo_id_hashes_a_secret_salt_with_the_customer_id():
    sql = curated_dynamic_tables_sql()
    salted = sum(1 for d in DOMAINS if any(c.name == "customer_id" for c in SCHEMAS[d]))
    assert sql.count("SHA2(S.SALT || CUSTOMER_ID, 256) AS CUSTOMER_PSEUDO_ID") == salted
    # a join, not a scalar subquery: subqueries outside FROM force a full refresh
    assert sql.count("CROSS JOIN HANBIT_GOV.SECRETS.PSEUDO_SALT AS S") == salted


def test_no_salt_is_committed_in_the_generated_sql():
    assert not re.search(r"SHA2\([^)]*'", curated_dynamic_tables_sql())


def test_salt_is_generated_inside_snowflake_and_never_replaced():
    sql = (ROOT / "sql/pseudo_salt.sql").read_text()
    assert "CREATE TABLE IF NOT EXISTS HANBIT_GOV.SECRETS.PSEUDO_SALT" in sql
    assert "SELECT UUID_STRING() || UUID_STRING()" in sql and "WHERE N = 0" in sql
    assert not re.search(r"\b(DELETE|UPDATE|TRUNCATE|OVERWRITE|OR REPLACE|GRANT)\b", re.sub(r"--.*", "", sql))


def test_apply_curated_creates_the_salt_before_the_tables_that_join_it():
    r = subprocess.run([str(ROOT / "scripts/apply-curated")], check=True, capture_output=True, text=True)
    assert 0 <= r.stdout.index("pseudo_salt.sql") < r.stdout.index("curated.sql")


def test_dmf_sql_attaches_null_and_duplicate_checks_on_key_columns():
    sql = dmf_sql()
    assert "ADD DATA METRIC FUNCTION SNOWFLAKE.CORE.NULL_COUNT ON (CLAIM_ID)" in sql
    assert "ADD DATA METRIC FUNCTION SNOWFLAKE.CORE.DUPLICATE_COUNT ON (CLAIM_ID)" in sql
    assert "DATA_METRIC_SCHEDULE" in sql


def test_committed_sql_files_in_sync():
    root = ROOT / "sql"
    assert (root / "curated.sql").read_text() == curated_dynamic_tables_sql()
    assert (root / "dmf.sql").read_text() == dmf_sql()
