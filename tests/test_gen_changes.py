"""The second batch and the broken file: what the learner loads to see deduplication, refresh and load errors."""
import csv
import gzip
import io
import re
from pathlib import Path

import pytest

from hanbit_gen.cli import main
from hanbit_gen.generator import generate, generate_bad, generate_changes
from hanbit_gen.schema import DOMAINS, SCHEMAS

ROOT = Path(__file__).parents[1]
ROWS, K = 1000, 5  # K = rows // 200


def read(path):
    with gzip.open(path, "rb") as raw, io.TextIOWrapper(raw, encoding="utf-8", newline="") as text:
        return list(csv.DictReader(text))


@pytest.fixture(params=DOMAINS)
def batches(request, tmp_path):
    d = request.param
    first = read(generate(d, 1, ROWS, tmp_path / "a"))
    second = read(generate_changes(d, 1, ROWS, tmp_path / "b"))
    key = SCHEMAS[d][0].name
    return d, key, {r[key]: r for r in first}, first, second


def test_second_batch_mixes_updates_duplicates_new_keys_and_null_keys(batches):
    _, key, by_key, _, second = batches
    updates = [r for r in second if r[key] in by_key and r != by_key[r[key]]]
    duplicates = [r for r in second if r[key] in by_key and r == by_key[r[key]]]
    new = [r for r in second if r[key] and r[key] not in by_key]
    nulls = [r for r in second if not r[key]]
    assert (len(updates), len(duplicates), len(new), len(nulls)) == (K, K, K, 3)
    assert len(second) == 3 * K + 3
    assert len({r[key] for r in updates} | {r[key] for r in duplicates}) == 2 * K


def test_an_update_changes_one_business_column_and_the_timestamp(batches):
    _, key, by_key, _, second = batches
    for r in second:
        old = by_key.get(r[key])
        if old and r != old:
            changed = {c for c in r if r[c] != old[c]}
            assert "updated_at" in changed and len(changed) == 2, changed


def test_every_change_is_later_than_the_whole_first_batch(batches):
    _, _, _, first, second = batches
    latest = max(r["updated_at"] for r in first)
    assert all(r["updated_at"] > latest for r in second if r not in first)


def test_latest_row_per_key_gives_the_count_the_guide_predicts(batches):
    _, key, _, first, second = batches
    kept = {r[key] for r in [*first, *second]}  # all NULL keys fall into one partition
    assert len(kept) == ROWS + K + 1


def test_second_batch_is_deterministic_and_named_apart(tmp_path):
    a = generate_changes("claims", 7, 300, tmp_path / "a")
    b = generate_changes("claims", 7, 300, tmp_path / "b")
    assert a.name == "claims.batch2.csv.gz" and a.read_bytes() == b.read_bytes()


@pytest.mark.parametrize("rows", [2, 3, 199])
def test_tiny_first_batch_still_gets_one_of_each(rows, tmp_path):
    assert len(read(generate_changes("claims", 1, rows, tmp_path))) == 6


def test_second_batch_needs_two_rows(tmp_path):
    with pytest.raises(ValueError, match="at least 2 rows"):
        generate_changes("claims", 1, 1, tmp_path)


def test_updated_at_counts_up_one_second_per_row(tmp_path):
    rows = read(generate("finance", 1, 3, tmp_path))
    assert [r["updated_at"] for r in rows] == [f"2026-01-01 00:00:0{i}" for i in range(3)]


def test_bad_file_has_five_good_rows_and_one_row_per_defect(tmp_path):
    path = generate_bad(1, tmp_path)
    assert path.name == "claims.bad.csv.gz"
    with gzip.open(path, "rt", encoding="utf-8", newline="") as text:
        header, *rows = list(csv.reader(text))
    assert header == [c.name for c in SCHEMAS["claims"]] and len(rows) == 8
    col = header.index
    assert all(len(r) == len(header) and r[col("claim_amount")].isdigit() and r[col("filed_date")] != "2026-02-30"
               for r in rows[:5])
    assert not rows[5][col("claim_amount")].isdigit()
    assert rows[6][col("filed_date")] == "2026-02-30"
    assert len(rows[7]) == len(header) - 1


def test_cli_writes_each_kind_of_file_to_its_own_default_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["--rows", "10"]) == 0
    assert main(["--rows", "10", "--changes"]) == 0
    assert main(["--bad"]) == 0
    assert len(list(Path("data/out").iterdir())) == len(DOMAINS)
    assert len(list(Path("data/changes").glob("*.batch2.csv.gz"))) == len(DOMAINS)
    assert [p.name for p in Path("data/bad").iterdir()] == ["claims.bad.csv.gz"]


@pytest.mark.parametrize("args", [["--changes", "--rows", "1"], ["--bad", "--domain", "finance"]])
def test_cli_rejects_requests_it_cannot_serve(args, tmp_path, capsys):
    assert main([*args, "--out", str(tmp_path)]) == 64
    assert capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_bad_file_lab_loads_only_a_temporary_table():
    sql = re.sub(r"--.*", "", (ROOT / "sql/labs/bad-file.sql").read_text())
    assert "CREATE OR REPLACE TEMPORARY TABLE CLAIMS_BAD_LAB LIKE HANBIT_RAW.CLAIMS.CLAIMS" in sql
    assert set(re.findall(r"COPY INTO (\S+)", sql)) == {"CLAIMS_BAD_LAB"}
    assert sql.index("VALIDATION_MODE = RETURN_ERRORS") < sql.index("ON_ERROR = CONTINUE") < sql.index(
        "VALIDATE(CLAIMS_BAD_LAB, JOB_ID => '_last')")


def test_second_batch_lab_refreshes_then_reports_history_and_quality():
    sql = (ROOT / "sql/labs/second-batch.sql").read_text()
    assert sql.index("ALTER DYNAMIC TABLE HANBIT_CURATED.CLAIMS.CLAIMS REFRESH") < sql.index(
        "DYNAMIC_TABLE_REFRESH_HISTORY")
    for needed in ("SHOW DYNAMIC TABLES", "SNOWFLAKE.CORE.NULL_COUNT", "SNOWFLAKE.LOCAL.DATA_QUALITY_MONITORING_RESULTS"):
        assert needed in sql
