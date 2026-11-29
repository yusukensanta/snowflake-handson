# 05 · Transform and Iceberg

<!-- nav:top -->
[🏠 7-day map](../../README.md#7-day-map) · ← [03b Fundamentals](03b-fundamentals.md) · [04 Governance](04-governance.md) →
<!-- /nav:top -->

**Japanese version:** [../ja/guides/05-transform-and-iceberg.md](../ja/guides/05-transform-and-iceberg.md)

## 1. Transform with Dynamic Tables (do this before guide 04)
A **Dynamic Table** is a declarative query Snowflake keeps fresh within a `TARGET_LAG`. You describe the result; Snowflake schedules incremental refreshes. Cloud analogue: a materialized view with a freshness SLA, or a dbt model plus its scheduler, in one object.

```bash
scripts/gen-data --execute --emit-curated sql/curated.sql  # already committed; regenerates from the one schema definition
scripts/apply-curated                              # preview
scripts/apply-curated --execute                    # 6 Dynamic Tables in HANBIT_CURATED + data metric functions
```
What the curated layer does: unions each domain's batch table and `_STREAM` table, keeps the latest version of each business key by `UPDATED_AT` (so a row delivered by both paths appears once, and an update replaces the old row), keeps the column names (so tag-based masking applies unchanged), and adds `CUSTOMER_PSEUDO_ID = SHA2(secret salt || customer_id)` so fraud and marketing can join without raw identifiers.

**A hash is a pseudonym only if the input cannot be guessed.** Customer ids have 7 digits, so with a salt published in a repo anyone could hash all 10 million candidates and match them. `sql/pseudo_salt.sql` therefore generates a random salt inside Snowflake, in `HANBIT_GOV.SECRETS`, readable by `TF_ADMIN` only; `apply-curated` runs it first and never replaces an existing value. Know the limits: whoever holds `TF_ADMIN` can recompute pseudonyms, replacing the salt breaks joins with earlier data, and `CUSTOMER_ID` itself is still in CURATED, so the pseudonym protects data that leaves CURATED (section 2). To see the difference, compare in a worksheet: `SHA2('C0000001', 256)` is the same for everyone; the stored `CUSTOMER_PSEUDO_ID` is not.

**Why `IF NOT EXISTS`:** `CREATE OR REPLACE` would silently drop the masking/row policies attached to the table. If you change a definition (or `git pull` a changed one), drop that table deliberately (`DROP DYNAMIC TABLE HANBIT_CURATED.<DOMAIN>.<DOMAIN>`) and re-run `scripts/apply-curated --execute`. Column tags and policies go with the dropped table, so then run `terraform apply` and `scripts/apply-policies --execute` (guide 04). `CLAIMS_FACT` in section 2 is also a copy: drop it before re-running `sql/iceberg.sql`.

**Lag versus cost:** `TARGET_LAG = '1 hour'` keeps refreshes rare. A 1-minute lag would keep `TRANSFORM_WH` awake and cost many times more. Measure: after one day compare `V_CREDITS_BY_WAREHOUSE` for `TRANSFORM_WH`. Suspend when idle:
```bash
scripts/cost-guard --suspend-all --execute  # warehouses via handson_admin, Dynamic Tables and data quality checks via handson_tf (TF_ADMIN owns them); exits 1 if any suspend fails
```
**Data quality:** `sql/dmf.sql` attaches `NULL_COUNT` and `DUPLICATE_COUNT` data metric functions (hourly) to each key column; results appear in `SNOWFLAKE.LOCAL.DATA_QUALITY_MONITORING_RESULTS`. These checks are serverless: they keep costing credits until suspended, and no resource monitor stops them.

To resume after a suspend (this starts spending again):
```bash
for t in UNDERWRITING.UNDERWRITING CLAIMS.CLAIMS LENDING.LENDING FINANCE.FINANCE RISK_FRAUD.RISK_FRAUD MARKETING.MARKETING; do
  snow sql -c handson_tf -q "ALTER DYNAMIC TABLE HANBIT_CURATED.$t RESUME"
  snow sql -c handson_tf -q "ALTER TABLE HANBIT_CURATED.$t SET DATA_METRIC_SCHEDULE = '60 MINUTE'"
done
```

## Cost of this step (transform)
About 8 credits, mostly the first full refresh of 1.2 million rows on XS. The second-batch exercise adds a few minutes of `LOAD_WH` and `TRANSFORM_WH`.

## Verify (transform)

```bash
snow sql -c handson_tf -q "SHOW DYNAMIC TABLES IN DATABASE HANBIT_CURATED"   # 6 rows, scheduling_state ACTIVE
snow sql -c handson_tf --warehouse TRANSFORM_WH -q "SELECT (SELECT COUNT(*) FROM HANBIT_RAW.CLAIMS.CLAIMS) AS batch_n, (SELECT COUNT(*) FROM HANBIT_RAW.CLAIMS.CLAIMS_STREAM) AS stream_n, (SELECT COUNT(*) FROM HANBIT_CURATED.CLAIMS.CLAIMS) AS curated_n"
scripts/verify-step 05 --execute
```
Expect six Dynamic Tables and `curated_n` equal to `batch_n`. If you streamed `claims.csv.gz` in guide 03, `stream_n` equals `batch_n` too: RAW holds every claim twice and CURATED once. Predict the three numbers before you run the query. Right after creation the first refresh may still be running; wait a few minutes and re-run. In Snowsight: **Monitoring > Dynamic tables**.

## Exercise: change the data and watch the refresh
Until now nothing changed after the first load. Send a second batch: for every domain, updates to existing keys, exact duplicates, new keys, and 3 rows without a key.
```bash
scripts/gen-data --execute --changes                # data/changes; if you passed --rows or --seed in guide 03, pass the same here
scripts/load-batch --execute --dir data/changes
```
With the default 200,000 rows each of the first three groups has 1,000 rows (rows / 200, at least 1). **Predict `batch_n` and `curated_n` for claims before you continue.** Then open `sql/labs/second-batch.sql`, read each query, and run it:
```bash
snow sql -c handson_tf -f sql/labs/second-batch.sql
```
Expect:
- `batch_n` goes up by 3,003, to 203,003. After the refresh `curated_n` is 201,001: the 1,000 new keys, plus one row for the missing key. Updates replace rows, duplicates disappear, and all rows without a key fall into one partition.
- The refresh history shows `INCREMENTAL` for your `MANUAL` refresh. If a scheduled refresh got there first, yours shows `NO_DATA` and the earlier row holds the change. If you see `FULL`, read `refresh_mode_reason`.
- `NULL_KEYS` is 1 and `DUPLICATE_KEYS` is 0: deduplication works, and the data metric function catches what it does not handle. Where would you filter that row out, and what would you no longer notice?
- The last query needs the grant `scripts/bootstrap` gives `TF_ADMIN`. If you ran bootstrap with an earlier version, run once: `snow sql -c handson_admin -q "GRANT APPLICATION ROLE SNOWFLAKE.DATA_QUALITY_MONITORING_VIEWER TO ROLE TF_ADMIN"`.

## 2. Iceberg v3 on Snowflake-managed storage
Apache Iceberg is an open table format: data is Parquet files plus metadata that any engine can read. With **Snowflake as the catalog and Snowflake-managed storage** you get an open-format table without owning an S3 bucket or IAM role (the AWS-bucket variant is in the appendix and is never applied by the repo owner). Cloud analogue: a Glue/Hive-style Iceberg table, minus the storage plumbing.

```bash
snow sql -c handson_tf -f sql/iceberg.sql      # creates HANBIT_MARTS.LAKE.CLAIMS_FACT (ICEBERG_VERSION = 3)
```
- `ICEBERG_VERSION` is fixed at creation (`ALTER` cannot change it). The default is v2; this lab sets v3 explicitly. Check with `SHOW PARAMETERS LIKE 'ICEBERG_VERSION' IN TABLE ...`.
- The table holds only pseudonymised, non-sensitive columns. **External engines are outside your masking and row policies unless they connect through the Horizon catalog**, so never publish raw PII in an open table. This is the main governance lesson of this section.

### Read it from outside Snowflake
Create a programmatic access token for a least-privilege user/role, export it (never commit it), then:
```bash
export SNOWFLAKE_ACCOUNT_URL="https://<your-account>.snowflakecomputing.com"
export SNOWFLAKE_PAT="<token>"
scripts/open-read          # PyIceberg through the Horizon Iceberg REST catalog
```

### Fallback
Snowflake-managed Iceberg storage or v3 may not be enabled in ap-northeast-2 for your trial; `scripts/preflight --execute` probes this. If `sql/iceberg.sql` fails, read the section as concept only, record the error in your notes, and continue: nothing later depends on it.

## Cost of this step (Iceberg)
About 1 credit (one CTAS on XS plus storage).

## Verify (Iceberg)

```bash
snow sql -c handson_tf --warehouse TRANSFORM_WH -q "SELECT COUNT(*) AS n FROM HANBIT_MARTS.LAKE.CLAIMS_FACT"
snow sql -c handson_tf -q "SHOW PARAMETERS LIKE 'ICEBERG_VERSION' IN TABLE HANBIT_MARTS.LAKE.CLAIMS_FACT"
```
Expect `n` equal to the curated claims count at the time you created the table (`CLAIMS_FACT` is a copy and does not refresh) and the parameter value `3`. If `sql/iceberg.sql` failed, use the Fallback above and continue.

---
<!-- nav:bottom -->
[🏠 7-day map](../../README.md#7-day-map) · ← [03b Fundamentals](03b-fundamentals.md) · [04 Governance](04-governance.md) →
<!-- /nav:bottom -->
