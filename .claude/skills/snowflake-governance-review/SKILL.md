---
name: snowflake-governance-review
description: Use when reviewing or changing masking, row access, tags, network/auth policies or roles in this repo
---
# Governance review
Check: no ACCOUNTADMIN for routine work; service users key-pair only; new sensitive columns have a SENSITIVITY tag (`src/hanbit_gen/schema.py`) and are covered by `sql/matrix/access-matrix.yaml`; tag-based masking covers RAW (batch and `_STREAM`) and CURATED with `TF_ADMIN` exempt, while row, aggregation and projection policies attach to CURATED only; Dynamic Tables use IF NOT EXISTS so policies survive; Iceberg tables hold no raw PII. Finish with `scripts/access-matrix --dry-run`. Report findings as a table (file, issue, severity).
