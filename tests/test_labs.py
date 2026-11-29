"""The fundamentals labs experiment freely, so they must stay inside their own database and clean up after themselves."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
LABS = sorted((ROOT / "sql/labs").glob("fundamentals-*.sql"))


def code(path: Path) -> str:
    return re.sub(r"--.*", "", path.read_text())


def resized(sql: str) -> dict[str, str]:
    """The last size each lab sets, per warehouse."""
    return dict(re.findall(r"ALTER WAREHOUSE (\w+) SET WAREHOUSE_SIZE = '(\w+)'", sql))


def test_there_is_one_lab_per_topic():
    assert [p.stem.split("-", 2)[2] for p in LABS] == [
        "pruning-and-cache", "warehouse-size", "time-travel-and-clone", "semi-structured", "streams-and-tasks",
        "compute-and-storage"]


@pytest.mark.parametrize("lab", LABS, ids=lambda p: p.stem)
def test_lab_works_only_in_the_lab_database(lab):
    sql = code(lab)
    assert sql.split(";")[0].strip() == "USE ROLE TF_ADMIN"
    assert "USE SCHEMA HANBIT_LAB.DEMO;" in sql
    assert set(re.findall(r"\bHANBIT_[A-Z]+", sql)) == {"HANBIT_LAB"}
    assert not re.search(r"\b(GRANT|REVOKE|ACCOUNT)\b", sql)


@pytest.mark.parametrize("lab", LABS, ids=lambda p: p.stem)
def test_lab_leaves_nothing_spending(lab):
    sql = code(lab)
    # Only the separation lab needs a second warehouse.
    expected = {"TRANSFORM_WH", "BI_WH"} if lab.stem.endswith("compute-and-storage") else {"TRANSFORM_WH"}
    assert set(re.findall(r"(?:USE|ALTER) WAREHOUSE (\w+)", sql)) == expected
    assert set(resized(sql).values()) <= {"XSMALL"}
    assert not re.search(r"ALTER TASK \w+ RESUME|CREATE( OR REPLACE)? DYNAMIC TABLE", sql)


@pytest.mark.parametrize("guides", ["docs/guides", "docs/ja/guides"])
def test_guide_runs_every_lab_and_drops_the_lab_database(guides):
    text = (ROOT / guides / "03b-fundamentals.md").read_text()
    for lab in LABS:
        assert f"snow sql -c handson_tf -f sql/labs/{lab.name}" in text
        for warehouse in resized(code(lab)):  # how to recover if the script stops half way
            assert f"ALTER WAREHOUSE {warehouse} SET WAREHOUSE_SIZE = 'XSMALL'" in text
    assert 'snow sql -c handson_tf -q "DROP DATABASE IF EXISTS HANBIT_LAB"' in text
