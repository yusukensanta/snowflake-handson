# 04b · Data sharing: switch accounts and users to prove the policies (optional)

<!-- nav:top -->
[🏠 7-day map](../../README.md#7-day-map) · ← [04 Governance](04-governance.md) · [06 BI & AI](06-bi-and-ai.md) →
<!-- /nav:top -->

**Japanese version:** [../ja/guides/04b-sharing.md](../ja/guides/04b-sharing.md)

**Prerequisite:** guide 02 (persona roles, `TF_ADMIN`), the `handson_admin` and `handson_tf` connections, and `PRIVATE_KEY_PASSPHRASE` exported. The per-user run of the guide 04 matrix also needs guide 04.

> **Status:** the scripts and SQL are covered by tests against a fake connection and were written from the official documentation. This lab has **not** been run end to end on a live account. If a step behaves differently, trust the account and report it.

## What you build
| Where | Object | Purpose |
|---|---|---|
| Your account | `HANBIT_SHARE` database (9 synthetic claim rows) | Standalone, so sharing never touches the pipeline |
| Your account | Database roles `SEOUL_READER`, `BUSAN_READER`, `PII_READER` | Identities that travel with the share |
| Your account | `RAP_SHARE` + mapping table `REGION_ACCESS`, `MASK_NAME`, `MASK_AMOUNT_OPEN` | Row and column control, one of them deliberately wrong |
| Your account | Share `HANBIT_CLAIMS_SHARE` | A live, read-only window; no data is copied |
| Your account | One `HANBIT_<ROLE>` service user per persona | Sign in *as* the persona, not as yourself with `USE ROLE` |
| Reader account `HANBIT_READER` | Database `HANBIT_SHARED`, `READER_WH`, a 1-credit resource monitor | The consumer side |
| Reader account | Users `HANBIT_R_SEOUL`, `HANBIT_R_BUSAN`, `HANBIT_R_PII` | Three consumers with different entitlements |

A [reader account](https://docs.snowflake.com/en/user-guide/data-sharing-reader-create) is an account you create for a consumer who has none. It lives in your organization and region, you administer it, and **you pay for its compute**. Trial accounts [can share with specific consumers, but not on the Marketplace](https://docs.snowflake.com/en/collaboration/provider-becoming). A direct share only reaches accounts in the same region.

## Steps
```bash
read -rs PRIVATE_KEY_PASSPHRASE && export PRIVATE_KEY_PASSPHRASE   # type the passphrase, then Enter
scripts/sharing-lab setup                   # preview
scripts/sharing-lab setup --execute         # a new reader account can take several minutes; the script waits
```
If it stops while waiting, run the same command again: it resumes. What it does, in order:

1. As `ACCOUNTADMIN` (the only privileged part): grants `CREATE SHARE` and `MANAGE SHARE TARGET` to `TF_ADMIN`.
2. Runs [sql/sharing/provider.sql](../../sql/sharing/provider.sql) as `TF_ADMIN`. Read it: it is the lab.
3. Creates the persona users here, each with its own key.
4. Creates the reader account (`ACCOUNTADMIN`). The generated administrator password is used once to register a key and is never shown. Until then it sits in a file only you can read next to `connections.toml`, so an interrupted run can resume.
5. Adds the reader to the share, mounts it there, runs [sql/sharing/reader.sql](../../sql/sharing/reader.sql) and creates the three consumer users.

Nothing confidential goes into the repository: account identifiers are read at run time, and keys and connections are written under `~/.snowflake`.

## Switch accounts and users
Every user has a connection with the same name in lower case. Switching means choosing `-c`.
```bash
snow connection list                                      # handson_* (yours) and hanbit_* (the lab)
snow sql -c hanbit_r_seoul -q "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()"
snow sql -c hanbit_r_seoul -q "SELECT * FROM HANBIT_SHARED.CLAIMS.CLAIMS ORDER BY CLAIM_ID"
snow sql -c hanbit_r_busan -q "SELECT * FROM HANBIT_SHARED.CLAIMS.CLAIMS ORDER BY CLAIM_ID"
snow sql -c hanbit_r_pii -q "SELECT * FROM HANBIT_SHARED.CLAIMS.CLAIMS ORDER BY CLAIM_ID"
snow sql -c hanbit_marketing_analyst -q "SELECT * FROM HANBIT_SHARE.CLAIMS.CLAIMS ORDER BY CLAIM_ID"   # your account
snow sql -c handson_admin -q "SHOW MANAGED ACCOUNTS"      # reader accounts do not appear in SHOW ACCOUNTS
```
Predict each result first, then compare:

| Connection | Account | Rows | `CUSTOMER_NAME` | `PAID_AMOUNT` |
|---|---|---|---|---|
| `hanbit_marketing_analyst` | yours | 4 Seoul | masked | `NULL` |
| `hanbit_r_seoul` | reader | 4 Seoul | masked | **visible** |
| `hanbit_r_busan` | reader | 3 Busan | masked | **visible** |
| `hanbit_r_pii` | reader | 4 Seoul | visible | visible |

Nobody sees the two Incheon rows: no database role is mapped to them. These service users sign in with keys only, so they cannot use Snowsight.

## Check it all at once
```bash
scripts/access-matrix --matrix sql/matrix/share-matrix.yaml   # both accounts, one sign-in per user
scripts/access-matrix --per-user                              # the guide 04 matrix, signing in as each persona's user
```
The second command differs from guide 04's run: there, your own user switches with `USE ROLE`; here each persona has a user that holds nothing else.

## The lesson: policies that fail open
Look at the amounts. `MASK_AMOUNT_OPEN` says "if the role is `MARKETING_ANALYST`, hide; otherwise show". In your account it works. In the consumer account [`IS_ROLE_IN_SESSION` and `CURRENT_ROLE` return `NULL` for shared objects](https://docs.snowflake.com/en/user-guide/data-sharing-policy-protected-data), the condition is never true, and every consumer sees the amounts.

`MASK_NAME` and `RAP_SHARE` ask the opposite question ("is this a database role I trust?") and fail closed: an unknown caller gets a mask and no rows. Write policies on shared data that way, with [`IS_DATABASE_ROLE_IN_SESSION`](https://docs.snowflake.com/en/sql-reference/functions/is_database_role_in_session).

The same trap exists in guide 04's own policies if you ever share CURATED: its masking and row policies would fail closed, but `AGG_MIN_GROUP_5` and `PROJ_ID_JOINABLE` restrict only a named role, so they would fail open (inferred from the documented behaviour above, not tested).

Close the leak, then run the share matrix again. The two amount checks for the Seoul and Busan readers now **fail**, because they expect the leak:
```bash
snow sql -c handson_tf -q "ALTER MASKING POLICY HANBIT_SHARE.POLICIES.MASK_AMOUNT_OPEN SET BODY -> CASE WHEN IS_DATABASE_ROLE_IN_SESSION('PII_READER') THEN VAL ELSE NULL END"
scripts/access-matrix --matrix sql/matrix/share-matrix.yaml
```
To restore the lesson's starting point:
```bash
snow sql -c handson_tf -q "ALTER MASKING POLICY HANBIT_SHARE.POLICIES.MASK_AMOUNT_OPEN SET BODY -> CASE WHEN IS_ROLE_IN_SESSION('MARKETING_ANALYST') THEN NULL ELSE VAL END"
```

## Revoke access, from both sides
**Provider, one entitlement.** Delete a row of the mapping table; the consumer changes nothing:
```bash
snow sql -c handson_tf -q "DELETE FROM HANBIT_SHARE.POLICIES.REGION_ACCESS WHERE DB_ROLE = 'BUSAN_READER'"
snow sql -c hanbit_r_busan -q "SELECT COUNT(*) FROM HANBIT_SHARED.CLAIMS.CLAIMS"   # expect 0
```
**Consumer, one role.** The consumer's administrator takes the database role back:
```bash
snow sql -c hanbit_reader_admin -q "REVOKE DATABASE ROLE HANBIT_SHARED.SEOUL_READER FROM ROLE READER_SEOUL"
snow sql -c hanbit_r_seoul -q "SELECT COUNT(*) FROM HANBIT_SHARED.CLAIMS.CLAIMS"   # expect: does not exist or not authorized
```
Restore both (rows, entitlements and grants are re-applied):
```bash
scripts/sharing-lab setup --execute
```
**Provider, the whole account.** `ALTER SHARE HANBIT_CLAIMS_SHARE REMOVE ACCOUNTS = <account locator>` cuts the consumer off at once (the locator is in `SHOW MANAGED ACCOUNTS`). After adding the account again the consumer must re-create the database: run `snow sql -c hanbit_reader_admin -q "DROP DATABASE HANBIT_SHARED"` and then the setup command.

## Limits worth knowing
- A reader account [cannot run some commands](https://docs.snowflake.com/en/user-guide/data-sharing-reader-create), including `INSERT`, `COPY INTO` a table, `CREATE SHARE` and creating masking or row access policies. Protection is the provider's job.
- A share cannot receive future grants, and one share grants usage on one database.
- Reference the shared table by its full name. `IS_DATABASE_ROLE_IN_SESSION` resolves the role in the protected table's database and can fail in some query shapes; the function's page lists them.
- The provider can follow reader usage in `SNOWFLAKE.READER_ACCOUNT_USAGE` (with a delay).

## Clean up
```bash
scripts/sharing-lab cleanup               # preview
scripts/sharing-lab cleanup --execute     # reader account, share, HANBIT_SHARE, persona users, local keys and connections
```
`scripts/teardown` (guide 09) runs this too. Managed accounts you created by hand are not touched: list them with `SHOW MANAGED ACCOUNTS` and remove each with [`DROP MANAGED ACCOUNT`](https://docs.snowflake.com/en/sql-reference/sql/drop-managed-account), which cannot be undone.

## Cost of this step
Under 1 credit for short queries on `BI_WH` and `READER_WH` (an estimate, not measured). Reader compute is billed to **your** trial. The account resource monitor of guide 01 covers your warehouses, not the reader's; the reader's cap is its own `READER_MONITOR` (1 credit a month, then suspend). Do not raise it without a reason, and clean up when you are done.

## Verify

```bash
snow sql -c handson_admin -q "SHOW MANAGED ACCOUNTS"                          # HANBIT_READER
snow sql -c handson_tf -q "SHOW GRANTS TO SHARE HANBIT_CLAIMS_SHARE"          # the database and three database roles
snow sql -c hanbit_reader_admin -q "SHOW RESOURCE MONITORS"                   # READER_MONITOR, quota 1
scripts/access-matrix --matrix sql/matrix/share-matrix.yaml                   # no FAIL line (with the original policy)
```
`scripts/verify-step` does not cover this optional guide.

---
<!-- nav:bottom -->
[🏠 7-day map](../../README.md#7-day-map) · ← [04 Governance](04-governance.md) · [06 BI & AI](06-bi-and-ai.md) →
<!-- /nav:bottom -->
