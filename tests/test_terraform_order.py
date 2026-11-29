"""Destroy order that terraform cannot infer, because tag targets are plain strings."""
import re
from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / "terraform/envs/handson/main.tf"


def test_tag_associations_are_destroyed_before_the_databases_they_point_into():
    block = re.search(r'^module "governance" \{$(.*?)^\}$', MAIN.read_text(), re.MULTILINE | re.DOTALL)
    assert block and re.search(r"depends_on\s*=\s*\[module\.databases\]", block.group(1))
