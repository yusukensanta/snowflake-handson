# snowflake-handson

Public tutorial repo: governed Snowflake pipeline for a fictional insurance + lending group
("Hanbit Insurance & Capital"). Design: `docs/superpowers/specs/`, plan: `docs/superpowers/plans/`.

## Commands
- Tools: `scripts/install-tools --execute`; checks: `scripts/preflight` (`--execute` adds the Iceberg probe)
- Python 3.15.2 (pinned in `.python-version`; uv fetches it). Python (uv): `uv run pytest --cov --cov-fail-under=80`, `uv run ruff check`, `uv run ty check src`
- Shell: `find scripts tests -type f \( -perm -u+x -o -name "*.sh" \) | xargs shellcheck`; secrets: `scripts/check-secrets`
- Terraform: `terraform -chdir=terraform fmt -check -recursive; terraform -chdir=terraform/envs/handson validate | plan`
- Cost: `scripts/cost-report`, emergency stop: `scripts/cost-guard --suspend-all --execute`

## Rules that matter
- PUBLIC repo: never commit account ids, users, passwords, tokens, keys, tfstate, filled tfvars, connections.toml. Templates are `*.example`. Run `scripts/check-secrets` before any commit.
- Never commit/push unless the owner asks. CI exists (`.github/workflows`): branch + PR, never push to `main`. `terraform apply` runs only from the `terraform` workflow after approval; local is plan-only (guide 08).
- Docs are bilingual: English source in `docs/guides/`, Japanese mirror in `docs/ja/guides/` (and `README.ja.md`). Update both in the same change; never translate code/commands. After adding/renaming a guide, edit `ORDER`/`LABEL` in `scripts/sync_doc_nav.py` and run `uv run python scripts/sync_doc_nav.py --execute` (prev/next + 7-day-map links; tests enforce it).
- Budget: $400 trial, ~88 credits at $4.50; hard stop 80 credits (resource monitor; warehouses only, not serverless). Every guide ends with a "Cost of this step" box.
- No ACCOUNTADMIN for routine work; service users use key-pair auth.
- Scripts are idempotent, source `scripts/lib/common.sh`, and **preview by default**: changes need `--execute` (read-only
  checks do not; `--dry-run` stays accepted). Never add `--execute` on your own without the owner asking for the change.
- Python ships with tests (>=80% coverage); data is synthetic, seeded, with invalid-check-digit IDs.

## Layout
`docs/guides` (EN) · `docs/ja/guides` (JA) · `docs/glossary.md` + `docs/ja/glossary.md` (same rows and links) · `terraform/modules,envs` · `sql/` (non-Terraform DDL, access matrix) ·
`src/hanbit_gen` (generator) · `src/sfops` (connection, cost, matrix, sharing, streaming) · `scripts/` · `apps/streamlit` · `.claude/{commands,skills}`
