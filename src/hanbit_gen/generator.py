"""Deterministic row generation and gzip writers."""
from __future__ import annotations

import csv
import gzip
import io
import json
import random
from collections.abc import Callable, Generator, Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from . import fakers as f
from .schema import REGIONS, SCHEMAS

Row = dict[str, object]

FIRST_UPDATE = datetime(2026, 1, 1)
NULL_KEY_ROWS = 3
BAD_GOOD_ROWS = 5
# What an update changes in the second batch, per domain. Each function returns a value different from the old one.
UPDATES: dict[str, tuple[str, Callable[[Any], object]]] = {
    "underwriting": ("annual_premium", lambda v: v + 1000),
    "claims": ("status", lambda v: "denied" if v == "paid" else "paid"),
    "lending": ("status", lambda v: "default" if v == "closed" else "closed"),
    "finance": ("amount", lambda v: v + 1000),
    "risk_fraud": ("score", lambda v: round((v + 1) % 100, 2)),
    "marketing": ("converted", lambda v: not v),
}


def _customer(rng: random.Random, pool: int) -> str:
    return f"C{rng.randrange(pool):07d}"


def _region(rng: random.Random) -> str:
    return rng.choice(REGIONS)


def _make_rows(domain: str) -> Callable[[random.Random, int, int], Row]:
    def underwriting(rng, i, pool):
        region = _region(rng)
        return {"policy_id": f"P{i:08d}", "customer_id": _customer(rng, pool),
                "customer_name": f.fake_name(rng), "rrn": f.fake_rrn(rng), "phone": f.fake_phone(rng),
                "address": f.fake_address(rng, region), "region": region,
                "product": rng.choice(["auto", "health", "life", "property"]),
                "annual_premium": rng.randrange(200, 5000) * 1000, "start_date": f.fake_date(rng)}

    def claims(rng, i, pool):
        return {"claim_id": f"CL{i:08d}", "policy_id": f"P{rng.randrange(max(i, 1)):08d}",
                "customer_id": _customer(rng, pool), "region": _region(rng),
                "diagnosis_code": f.fake_diagnosis(rng), "claim_note": f.fake_note(rng),
                "claim_amount": rng.randrange(50, 20000) * 1000,
                "status": rng.choice(["filed", "review", "paid", "denied"]), "filed_date": f.fake_date(rng)}

    def lending(rng, i, pool):
        region = _region(rng)
        return {"loan_id": f"L{i:08d}", "customer_id": _customer(rng, pool),
                "customer_name": f.fake_name(rng), "rrn": f.fake_rrn(rng),
                "branch": f"{region}-{rng.randrange(1, 4)}", "region": region,
                "credit_score": rng.randrange(300, 1000), "annual_income": rng.randrange(20, 200) * 1_000_000,
                "loan_amount": rng.randrange(5, 500) * 1_000_000,
                "status": rng.choice(["applied", "approved", "active", "closed", "default"])}

    def finance(rng, i, pool):
        return {"entry_id": f"E{i:09d}", "account_code": rng.choice(["1100", "2100", "4100", "5100"]),
                "region": _region(rng), "amount": rng.randrange(-5000, 5000) * 1000,
                "posted_date": f.fake_date(rng)}

    def risk_fraud(rng, i, pool):
        return {"flag_id": f"F{i:08d}", "claim_id": f"CL{rng.randrange(max(i, 1)):08d}",
                "customer_id": _customer(rng, pool), "score": round(rng.random() * 100, 2),
                "flag_reason": rng.choice(["duplicate claim", "timing", "network link", "amount outlier"])}

    def marketing(rng, i, pool):
        return {"segment_id": f"S{i:08d}", "customer_id": _customer(rng, pool), "region": _region(rng),
                "age_band": rng.choice(["20s", "30s", "40s", "50s", "60+"]),
                "campaign": rng.choice(["spring", "summer", "autumn", "winter"]),
                "converted": rng.random() < 0.12}

    return {"underwriting": underwriting, "claims": claims, "lending": lending, "finance": finance,
            "risk_fraud": risk_fraud, "marketing": marketing}[domain]


def _updated_at(sequence: int) -> str:
    # From the row's position, not the random stream, so it never disturbs the other values.
    return str(FIRST_UPDATE + timedelta(seconds=sequence))


def _check_domain(domain: str) -> None:
    if domain not in SCHEMAS:
        raise ValueError(f"unknown domain: {domain}")


def _first_batch(domain: str, seed: int, rows: int) -> Iterator[Row]:
    rng = random.Random(f"{seed}:{domain}")
    make = _make_rows(domain)
    for i in range(rows):
        yield make(rng, i, max(rows // 3, 1)) | {"updated_at": _updated_at(i)}


@contextmanager
def _gzip_text(path: Path) -> Generator[io.TextIOWrapper]:
    path.parent.mkdir(parents=True, exist_ok=True)
    # mtime=0 and empty filename keep the gzip header (and so the bytes) reproducible
    with (
        open(path, "wb") as raw,
        gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz,
        io.TextIOWrapper(gz, encoding="utf-8", newline="") as text,
    ):
        yield text


def _write(path: Path, domain: str, rows: Iterable[Row], fmt: Literal["csv", "ndjson"]) -> Path:
    with _gzip_text(path) as text:
        if fmt == "csv":
            writer = csv.DictWriter(text, fieldnames=[c.name for c in SCHEMAS[domain]], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        else:
            text.writelines(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
    return path


def generate(domain: str, seed: int, rows: int, out_dir: Path,
             fmt: Literal["csv", "ndjson"] = "csv") -> Path:
    """Write `<domain>.<fmt>.gz` into out_dir; identical output for identical arguments."""
    _check_domain(domain)
    return _write(out_dir / f"{domain}.{fmt}.gz", domain, _first_batch(domain, seed, rows), fmt)


def generate_changes(domain: str, seed: int, rows: int, out_dir: Path,
                     fmt: Literal["csv", "ndjson"] = "csv") -> Path:
    """Write `<domain>.batch2.<fmt>.gz`: what a source might send after `generate(domain, seed, rows, ...)`.

    With k = max(rows // 200, 1): k updates of existing keys, k exact duplicates, k new keys, and 3 rows without a key.
    """
    _check_domain(domain)
    if rows < 2:
        raise ValueError("a second batch needs at least 2 rows in the first batch")
    k = max(rows // 200, 1)
    rng = random.Random(f"{seed}:{domain}:changes")
    picked = rng.sample(range(rows), 2 * k)
    updated, repeated = set(picked[:k]), set(picked[k:])
    column, change = UPDATES[domain]
    batch: list[Row] = []
    for i, row in enumerate(_first_batch(domain, seed, rows)):
        if i in updated:
            batch.append(row | {column: change(row[column]), "updated_at": _updated_at(rows + len(batch))})
        elif i in repeated:
            batch.append(row)
    make, key = _make_rows(domain), SCHEMAS[domain][0].name
    for i in range(rows, rows + k + NULL_KEY_ROWS):
        row = make(rng, i, max(rows // 3, 1)) | {"updated_at": _updated_at(rows + len(batch))}
        if i >= rows + k:
            row[key] = None
        batch.append(row)
    return _write(out_dir / f"{domain}.batch2.{fmt}.gz", domain, batch, fmt)


def generate_bad(seed: int, out_dir: Path) -> Path:
    """Write `claims.bad.csv.gz`: 5 loadable rows, then one row each with a bad number, a bad date, a missing column."""
    columns = [c.name for c in SCHEMAS["claims"]]
    rows = [[row[c] for c in columns] for row in _first_batch("claims", seed, BAD_GOOD_ROWS + 3)]
    rows[BAD_GOOD_ROWS][columns.index("claim_amount")] = "twelve thousand"
    rows[BAD_GOOD_ROWS + 1][columns.index("filed_date")] = "2026-02-30"
    del rows[BAD_GOOD_ROWS + 2][-1]
    path = out_dir / "claims.bad.csv.gz"
    with _gzip_text(path) as text:
        csv.writer(text, lineterminator="\n").writerows([columns, *rows])
    return path
