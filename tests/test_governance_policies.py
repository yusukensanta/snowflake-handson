"""Policy bodies that Snowflake accepts at CREATE time but rejects when a query uses them."""
import re
from pathlib import Path

import pytest

TF = (Path(__file__).parents[1] / "terraform/modules/governance/main.tf").read_text()
BODY = re.search(r'resource "snowflake_projection_policy" "id_joinable" \{.*?body\s*=\s*"([^"]*)"', TF, re.DOTALL)


def test_projection_constraint_takes_only_literal_booleans():
    assert BODY
    arguments = re.findall(r"PROJECTION_CONSTRAINT\(ALLOW => (.*?)\)(?= ELSE| END|$)", BODY[1])
    assert arguments and set(arguments) <= {"true", "false"}, arguments


def test_projection_is_denied_to_marketing_and_allowed_to_everyone_else():
    assert BODY
    assert BODY[1] == (
        "CASE WHEN IS_ROLE_IN_SESSION('MARKETING_ANALYST') THEN PROJECTION_CONSTRAINT(ALLOW => false) "
        "ELSE PROJECTION_CONSTRAINT(ALLOW => true) END"
    )


TAG = re.search(r'resource "snowflake_tag" "sensitivity" \{.*?\n\}', TF, re.DOTALL)


def test_tag_resource_manages_its_masking_policies_so_a_plan_detects_detachment():
    assert TAG
    for policy in ("sensitive_string", "sensitive_number"):
        assert f"snowflake_masking_policy.{policy}.fully_qualified_name" in TAG[0]
    assert "ignore_changes" not in TAG[0]


def test_nothing_attaches_masking_outside_drift_detection():
    assert 'resource "snowflake_execute" "tag_masking"' not in TF
    # forget the old resource without running its revert, which would UNSET the policies
    assert re.search(
        r"removed \{\s*from = snowflake_execute\.tag_masking\s*lifecycle \{\s*destroy = false\s*\}\s*\}", TF
    )


ENV = Path(__file__).parents[1]
VARIABLES = (ENV / "terraform/modules/governance/variables.tf").read_text()


def policy_body(name: str) -> str:
    m = re.search(
        rf'resource "snowflake_masking_policy" "{name}" \{{.*?body\s*=\s*<<-EOT\n(.*?)\n\s*EOT', TF, re.DOTALL
    )
    assert m, name
    return " ".join(m[1].split())


@pytest.mark.parametrize("name", ["sensitive_string", "sensitive_number"])
def test_pipeline_owner_is_exempt_before_any_other_masking_branch(name):
    # Dynamic Tables refresh as their owner role: without this, tagging RAW would store masked values in CURATED.
    assert policy_body(name).startswith("CASE WHEN IS_ROLE_IN_SESSION('TF_ADMIN') THEN VAL ELSE CASE ")


@pytest.mark.parametrize("name", ["sensitive_string", "sensitive_number"])
def test_pipeline_owner_exemption_does_not_leave_an_unbalanced_case(name):
    words = re.findall(r"\b(CASE|END)\b", policy_body(name))
    assert words.count("CASE") == words.count("END")


def test_column_tags_cover_raw_and_curated_by_default():
    block = re.search(r'variable "tag_layers" \{.*?\n\}', VARIABLES, re.DOTALL)
    assert block
    default = re.search(r"default\s*=\s*\[(.*?)\]", block[0])
    assert default and set(re.findall(r'"(\w+)"', default[1])) == {"HANBIT_RAW", "HANBIT_CURATED"}


def test_raw_stream_tables_are_tagged_too():
    # <DOMAIN>_STREAM tables hold the same sensitive columns as the batch tables.
    assert re.search(r'HANBIT_RAW\s*=\s*\["",\s*"_STREAM"\]', TF)


@pytest.mark.parametrize("name", ["sensitive_string", "sensitive_number"])
def test_masking_policies_return_no_guessable_hash(name):
    # An unsalted SHA2 of an ID or phone number can be reversed by hashing every candidate.
    assert "SHA2(" not in policy_body(name)
