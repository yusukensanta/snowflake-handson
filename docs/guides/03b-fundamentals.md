# 03b · Snowflake fundamentals

<!-- nav:top -->
[🏠 7-day map](../../README.md#7-day-map) · ← [03 Ingestion](03-ingestion.md) · [05 Transform & Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:top -->

**Japanese version:** [../ja/guides/03b-fundamentals.md](../ja/guides/03b-fundamentals.md)

The other guides use Snowflake; this one takes the engine apart. Five short labs run in a sandbox database, `HANBIT_LAB`, that no later guide needs. Run them from the repo root. For each: open the file, predict the result, then run it.

If you ran `scripts/bootstrap` before this guide existed, grant what lab 5 needs once:
```bash
snow sql -c handson_admin -q "GRANT EXECUTE TASK ON ACCOUNT TO ROLE TF_ADMIN"
```

## 1. Micro-partitions, pruning and caches
A table is stored as immutable, compressed **micro-partitions** (50 to 500 MB uncompressed each). Snowflake records the minimum and maximum of every column in each one and skips those that cannot match your filter: **pruning**. There are no indexes to maintain. Cloud analogue: Parquet row-group statistics, or BigQuery partitioning and clustering, applied automatically.
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-1-pruning-and-cache.sql
```
| Compare | Expect |
|---|---|
| 1a and 1b: `PARTITIONS_SCANNED` | almost all of them for the random table, only a few for the sorted one |
| 1c: `average_depth` | high for the random layout, close to 1 for the sorted one |
| 2: share read from the warehouse cache | about 0 on the first run after a suspend, higher on the second |
| 3: the two `result-cache` rows | the second is much faster and scans 0 bytes |

Two caches, two lifetimes. The **warehouse cache** lives on the running warehouse and is lost on suspend, which is the price of `auto_suspend = 60`. The [**result cache**](https://docs.snowflake.com/en/user-guide/querying-persisted-results) lasts 24 hours (extended by reuse) and needs the same query text over unchanged data; it needs no running warehouse. Turn it off when you benchmark.

To get pruning on real tables, load data in the order you filter it. A clustering key keeps a large table sorted for you, at a serverless cost.

## 2. Warehouse size
Each size doubles compute and credits per hour (X-Small 1, Small 2, Medium 4). Billing is per second, with a 60-second minimum each time a warehouse resumes.
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-2-warehouse-size.sql
```
Compare `SECONDS` and `QUERY_CREDITS`. If Small takes half the time, the query costs the same and you waited less. If it does not, you paid for idle compute. **Scale up** for one slow query (especially one that spills to disk); **scale out** (multi-cluster warehouses, Enterprise Edition) for many queries queueing.

The script sets the size back. If it stopped half way, run this, or Terraform will report drift:
```bash
snow sql -c handson_tf -q "ALTER WAREHOUSE TRANSFORM_WH SET WAREHOUSE_SIZE = 'XSMALL'"
```

## 3. Time Travel, UNDROP and zero-copy clone
Because micro-partitions are immutable, old versions of a table remain readable for its [retention period](https://docs.snowflake.com/en/user-guide/data-time-travel): 1 day by default, up to 90 for permanent tables on Enterprise Edition. After that, permanent tables enter Fail-safe, which only Snowflake can restore from; transient tables have none.
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-3-time-travel-and-clone.sql
```
Expect totals of 1,000,000, then 0, then 1,000,000 again twice (read from the past, and restored); 1,000 rows after `UNDROP`; and a clone total of 2,000,000 beside an unchanged source of 1,000,000.

A **clone** copies metadata only: it is instant and adds storage only for what changes afterwards. Use it to test against production-sized data, or to keep a copy before a risky change.

## 4. Semi-structured data
A `VARIANT` column holds JSON as it arrives. Snowflake still stores many of its paths in columns, so you can filter on them without a schema.
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-4-semi-structured.sql
```
Expect two claims, `CHANNEL` empty for `CL1` (a missing key is NULL), `WRONG_CASE` empty for both (keys are case-sensitive), then three history rows from `FLATTEN`.

## 5. Streams and tasks, compared with Dynamic Tables
A **stream** is a bookmark on a table's changes. A **task** runs SQL on a schedule or when a stream has data. A DML statement that reads the stream moves the bookmark.
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-5-streams-and-tasks.sql
```
Expect two `INSERT` changes in the stream, a succeeded task run, one row in `ORDER_TOTALS` (2 orders, 350), and 0 rows left in the stream. If the task run is not finished yet, query the last three statements again a little later. A new task is suspended; `EXECUTE TASK` runs it once without scheduling it.

| | Streams and tasks | Dynamic Table (guide 05) |
|---|---|---|
| You write | how to apply each change | the result you want |
| Scheduling and order | yours | `TARGET_LAG`, managed by Snowflake |
| Choose it for | procedural steps, `MERGE` rules, calls to other code | joins, aggregates and deduplication kept fresh |

## 6. Data sharing (concept only)
[Secure Data Sharing](https://docs.snowflake.com/en/user-guide/data-sharing-intro) lets another Snowflake account query your tables without a copy or a pipeline: you grant objects to a **share**, and the consumer pays for their own compute. It needs a second account, so there is no lab. Cloud analogue: Redshift data sharing or BigQuery Analytics Hub.

## Clean up
```bash
snow sql -c handson_tf -q "DROP DATABASE IF EXISTS HANBIT_LAB"
```

## Cost of this step
About 1 credit on `TRANSFORM_WH` (an estimate, not measured), taken from the reserve. Its monitor allows 15 credits a month and guide 05 needs about 8, so check `scripts/cost-guard --status` if you repeat the labs.

## Verify

```bash
snow sql -c handson_tf -q "SHOW DATABASES LIKE 'HANBIT_LAB'"        # no rows
snow sql -c handson_tf -q "SHOW WAREHOUSES LIKE 'TRANSFORM_WH'"     # size X-Small
```

---
<!-- nav:bottom -->
[🏠 7-day map](../../README.md#7-day-map) · ← [03 Ingestion](03-ingestion.md) · [05 Transform & Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:bottom -->
