"""The vocabulary doc: both languages list the same terms and links, and the entry points reach it."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "docs/glossary.md"
JA = ROOT / "docs/ja/glossary.md"
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SECTION = re.compile(r"^## ", re.MULTILINE)


def term_rows(path: Path) -> list[list[str]]:
    """Cells of every row in the four-column term tables (the rename table has three columns)."""
    rows = [[c.strip() for c in line.strip("|").split("|")]
            for line in path.read_text().splitlines() if line.startswith("| [")]
    return [r for r in rows if len(r) == 4]


def test_every_term_links_to_the_snowflake_docs():
    rows = term_rows(EN)
    assert len(rows) > 100
    wrong = [r[0] for r in rows if not re.fullmatch(r"\[.+\]\(https://docs\.snowflake\.com/en/\S+\)", r[0])]
    assert not wrong, wrong


def test_no_term_is_listed_twice():
    names = [r[0] for r in term_rows(EN)]
    assert not {n for n in names if names.count(n) > 1}


def test_every_equivalent_is_a_link_or_an_explicit_dash():
    wrong = [(r[0], cell) for f in (EN, JA) for r in term_rows(f) for cell in r[2:]
             if cell != "—" and not LINK.search(cell)]
    assert not wrong, wrong


def test_japanese_glossary_has_the_same_terms_and_links():
    en, ja = term_rows(EN), term_rows(JA)
    assert [r[0] for r in en] == [r[0] for r in ja]
    assert [[LINK.findall(c) for c in r] for r in en] == [[LINK.findall(c) for c in r] for r in ja]
    assert len(SECTION.findall(EN.read_text())) == len(SECTION.findall(JA.read_text()))
    assert sorted(u for u in LINK.findall(EN.read_text()) if u.startswith("https://")) == sorted(
        u for u in LINK.findall(JA.read_text()) if u.startswith("https://"))


@pytest.mark.parametrize(("source", "target"), [
    ("README.md", EN), ("README.ja.md", JA),
    ("docs/guides/00-orientation.md", EN), ("docs/ja/guides/00-orientation.md", JA),
])
def test_entry_points_link_to_the_glossary(source, target):
    path = ROOT / source
    linked = {(path.parent / u.split("#")[0]).resolve() for u in LINK.findall(path.read_text()) if "://" not in u}
    assert target.resolve() in linked
