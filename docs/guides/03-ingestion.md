# 03 · Ingestion

<!-- nav:top -->
[🏠 7-day map](../../README.md#7-day-map) · ← [02 RBAC & Terraform](02-rbac-and-terraform.md) · [05 Transform & Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:top -->

**Japanese version:** [../ja/guides/03-ingestion.md](../ja/guides/03-ingestion.md)

You need no AWS account: files go to a Snowflake **internal stage** (encrypted by Snowflake), and rows can also be pushed with **Snowpipe Streaming**.

| Path | When | Cloud analogue |
|---|---|---|
| `PUT` + `COPY INTO` (batch) | Files you already have | `aws s3 cp` + a Redshift `COPY`, or a BigQuery load job |
| Snowpipe Streaming (rows) | Event/row producers, low latency | Kinesis Firehose / BigQuery Storage Write API |
| (Appendix) S3 + Snowpipe auto-ingest | You own an AWS account | S3 event → SQS → loader |

## 1. Generate synthetic data
```bash
scripts/gen-data --execute       # 200,000 rows x 6 domains → data/out/*.csv.gz (about 21 MB compressed, 85 MB raw)
scripts/gen-data --execute --rows 1000  # tiny run while you learn
```
Same seed ⇒ identical bytes. National-ID-like numbers have an invalid check digit by design. Every table ends with `updated_at`, the time the source last wrote the row.

## 2. Create schemas, stages and file formats (Terraform)
`terraform -chdir=terraform/envs/handson apply` creates `HANBIT_RAW/CURATED/MARTS`, one managed-access schema per domain, a `LANDING` internal stage and a `CSV_GZ` file format per RAW schema.

## 3. Batch load
```bash
scripts/load-batch               # preview
scripts/load-batch --execute     # run as the TERRAFORM identity until guide 02's roles are granted
scripts/load-batch --execute     # again: loads 0 new rows (COPY remembers loaded files)
```
`sql/raw_tables.sql` is generated from the single schema definition (`scripts/gen-data --execute --emit-ddl sql/raw_tables.sql`); a test fails if they drift.

**Loaded the data with an earlier version of this repo?** The tables have no `UPDATED_AT` column, and `IF NOT EXISTS` keeps them that way. Drop them and the staged files (lab data only), then repeat sections 1 and 3, and rebuild CURATED (guide 05) and its tags and policies (guide 04):
```bash
for d in UNDERWRITING CLAIMS LENDING FINANCE RISK_FRAUD MARKETING; do
  snow sql -c handson_tf -q "DROP DYNAMIC TABLE IF EXISTS HANBIT_CURATED.$d.$d; DROP TABLE IF EXISTS HANBIT_RAW.$d.$d; DROP TABLE IF EXISTS HANBIT_RAW.$d.${d}_STREAM; REMOVE @HANBIT_RAW.$d.LANDING"
done
```

## 4. Streaming load
```bash
scripts/stream-load --execute --domain claims --file data/out/claims.csv.gz
```
Rows land in `HANBIT_RAW.CLAIMS.CLAIMS_STREAM` through the high-performance SDK (key-pair auth, offset tokens per batch). Needs `PRIVATE_KEY_PASSPHRASE` exported. This streams the same file the batch step loaded, on purpose: guide 05 unions both tables and keeps one row per claim. `sdk_properties` in `src/sfops/streaming.py` maps the `handson_tf` profile to the SDK's keys (`url`, `user`, `private_key_file`, `private_key_passphrase`, `role`). **Not yet confirmed to complete on a live account**; if it fails, paste the error.

## 5. Load a broken file
Real sources send bad rows. This lab loads a small claims file with three of them into a temporary table, so the pipeline is not touched. Run it from the repo root.
```bash
scripts/gen-data --execute --bad                    # data/bad/claims.bad.csv.gz: 5 good rows, 3 broken
snow sql -c handson_tf -f sql/labs/bad-file.sql
```
Open `sql/labs/bad-file.sql` and predict each result before you run it:

| Statement | Result |
|---|---|
| `COPY ... VALIDATION_MODE = RETURN_ERRORS` | 3 errors (text in a number column, an impossible date, a missing column); nothing loaded |
| `COPY ... ON_ERROR = CONTINUE` | 5 rows loaded, 3 skipped |
| `VALIDATE(..., JOB_ID => '_last')` | the 3 rejected records and why |

`COPY INTO` defaults to `ON_ERROR = ABORT_STATEMENT`: one bad row loads nothing. Remove the option from the second statement to see it. Which would you choose for claims, and who looks at the rejected rows?

## Cost of this step
About 8 credits (XS `LOAD_WH`, auto-suspend 60 s). Streaming is billed per ingested volume, not warehouse time. The broken-file lab adds a few seconds of `LOAD_WH`.

## Verify

```bash
snow sql -c handson_tf --warehouse LOAD_WH -q "SELECT COUNT(*) AS n FROM HANBIT_RAW.CLAIMS.CLAIMS"
snow sql -c handson_tf --warehouse LOAD_WH -q "SELECT COUNT(*) AS n FROM HANBIT_RAW.CLAIMS.CLAIMS_STREAM"   # after the streaming step
snow sql -c handson_tf -q "LIST @HANBIT_RAW.CLAIMS.LANDING"                                                # the staged claims.csv.gz
scripts/verify-step 03 --execute
```
Expect:
- The first count equals `--rows` (200,000 by default). Repeat for the other five domains (`LENDING`, `FINANCE`, `UNDERWRITING`, `RISK_FRAUD`, `MARKETING`) by changing the schema and table name.
- The second `scripts/load-batch --execute` ends each `COPY` with `0 files processed` and the counts do not change.
- The `_STREAM` count equals the rows in the file you streamed.
- `scripts/verify-step 03` only checks that the CLAIMS table has rows, so read the counts yourself.

---
<!-- nav:bottom -->
[🏠 7-day map](../../README.md#7-day-map) · ← [02 RBAC & Terraform](02-rbac-and-terraform.md) · [05 Transform & Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:bottom -->
