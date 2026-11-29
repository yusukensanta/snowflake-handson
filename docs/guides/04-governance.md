# 04 · Governance: column, row and role control

<!-- nav:top -->
[🏠 7-day map](../../README.md#7-day-map) · ← [05 Transform & Iceberg](05-transform-and-iceberg.md) · [04b Sharing](04b-sharing.md) →
<!-- /nav:top -->

**Japanese version:** [../ja/guides/04-governance.md](../ja/guides/04-governance.md)

**Prerequisite:** the CURATED tables exist (guide 05 §1, Dynamic Tables). Business personas read CURATED only; just `DATA_PLATFORM_ENGINEER` can also read RAW.

## What you build
| Control | Object | Effect |
|---|---|---|
| Tag | `HANBIT_GOV.TAGS.SENSITIVITY` = PII / HEALTH / CREDIT / FINANCIAL | Classifies columns |
| Masking (columns) | `MASK_SENSITIVE_STRING`, `MASK_SENSITIVE_NUMBER` attached **to the tag** | Every tagged column is protected, now and in the future |
| Row access | `RAP_REGION` + table `ENTITLEMENTS.ROLE_REGION` | Who sees which region is **data** |
| Projection | `PROJ_ID_JOINABLE` on `MARKETING.CUSTOMER_ID` | Joinable and filterable, never selectable by marketing |
| Aggregation | `AGG_MIN_GROUP_5` on `MARKETING` | Marketing sees only groups of 5 or more |

## Steps
Guide 02's apply already created the policies, the tag, `RAP_REGION` and `ROLE_REGION`. What is left is attaching them to the data, which needs the CURATED tables (guide 05 §1, `scripts/apply-curated --execute`). Run from the repo root with `PRIVATE_KEY_PASSPHRASE` exported and `source scripts/tf-env` active.

```bash
# 1. The CURATED tables must exist (expect six dynamic tables)
snow sql -c handson_tf -q "SHOW DYNAMIC TABLES IN DATABASE HANBIT_CURATED"

# 2. Column tags on RAW (batch and _STREAM tables) and CURATED
scripts/gen-data --execute --emit-tag-map terraform/envs/handson/tags.auto.tfvars.json  # git-ignored; Terraform loads *.auto.tfvars.json by itself
grep -c . terraform/envs/handson/tags.auto.tfvars.json                      # expect 13 lines: 11 columns across 4 domains
echo 'apply_column_tags = true' >> terraform/envs/handson/terraform.tfvars   # git-ignored; keeps the tags on every later plan/apply
terraform -chdir=terraform/envs/handson plan                                 # expect 33 snowflake_tag_association to add (11 columns x 3 tables)
terraform -chdir=terraform/envs/handson apply

# 3. Row access, aggregation policy, service-user authentication policy
scripts/apply-policies --execute                                             # safe to re-run
```
Then prove it with the access matrix (below).

- Put `apply_column_tags = true` in `terraform.tfvars` rather than passing `-var` once: with a one-off `-var`, the next plain `plan` or `apply` (yours or the CI workflow's) sees the tags as unwanted and removes them. `terraform.tfvars` is git-ignored, so CI needs the flag in `TFVARS_JSON` (guide 08); the workflow generates `tags.auto.tfvars.json` itself.
- **A clean `terraform plan` does not mean this guide is done.** Without the flag, Terraform plans no column tags at all.
- If `apply-policies` once failed with "already has a AUTHENTICATION_POLICY": an earlier, failed Terraform apply had already attached `AP_SERVICE` to the `TERRAFORM` user (the provider could not read it back and reported an error). The script now uses `SET ... FORCE`, so re-running is safe.

## Why these choices
- **Masking follows the tag, not the data.** A copy in another table is unprotected until that column is tagged too, so RAW (including the `_STREAM` tables) and CURATED are both tagged.
- **The pipeline owner is exempt.** Dynamic Tables [refresh as their owner role](https://docs.snowflake.com/en/user-guide/dynamic-tables/supported-queries). Without the `TF_ADMIN` branch in each masking policy, a refresh would read masked RAW values and store them in CURATED. The price: anyone holding `TF_ADMIN` sees real values, so its key is as sensitive as the data, and no persona may inherit that role.
- **Tag-based masking** scales: new tagged columns are protected without new DDL. Snowflake allows one masking policy per data type per tag, so the policy branches on the tag value.
- **Entitlement tables** keep access rules out of code review cycles and make audits a `SELECT`.
- **`IS_ROLE_IN_SESSION`** respects role hierarchy; `CURRENT_ROLE()` is used only for the entitlement lookup.
- Cloud mapping: masking ≈ BigQuery policy tags / Lake Formation column filters; row access ≈ Lake Formation data cell filters / BigQuery row access policies.
- **Business Critical only (not built):** Tri-Secret Secure customer-managed keys, PrivateLink, failover.

## Cost of this step
About 6 credits including classification and policy tests.

## Verify

```bash
snow sql -c handson_tf -q "SHOW MASKING POLICIES IN SCHEMA HANBIT_GOV.POLICIES"      # MASK_SENSITIVE_STRING, MASK_SENSITIVE_NUMBER
snow sql -c handson_tf -q "SHOW ROW ACCESS POLICIES IN SCHEMA HANBIT_GOV.POLICIES"   # RAP_REGION
snow sql -c handson_tf -q "SELECT * FROM TABLE(HANBIT_CURATED.INFORMATION_SCHEMA.TAG_REFERENCES_ALL_COLUMNS('HANBIT_CURATED.CLAIMS.CLAIMS','table'))"   # tagged columns (e.g. DIAGNOSIS_CODE)
scripts/access-matrix                                                               # every core case passes
scripts/verify-step 04 --execute
```
Expect the two masking policies and `RAP_REGION` in the lists, tagged columns in the third result (empty means the column tags are not applied yet), and no `FAIL` line from the matrix. Prerequisite: guide 05 section 1 is done (CURATED tables exist) and `source scripts/tf-env` is active for the `terraform` commands above. To see it as a persona in Snowsight, run these in one worksheet: `USE ROLE CLAIMS_ADJUSTER;`, `USE SECONDARY ROLES NONE;`, then `SELECT * FROM HANBIT_CURATED.CLAIMS.CLAIMS LIMIT 5;`. Do not skip the second one: users [default to all secondary roles](https://docs.snowflake.com/en/release-notes/bcr-bundles/2024_08/bcr-1692), and [`IS_ROLE_IN_SESSION`](https://docs.snowflake.com/en/sql-reference/functions/is_role_in_session) counts them, so you could see rows and values this persona should not (your `TF_ADMIN` role alone exempts you from masking) (needs `grant_personas_to_user` from guide 02; you see only Seoul rows, and this role may read diagnosis while other personas see it masked, which the access matrix checks).

## Proof: the access matrix
Governance you cannot test is a claim, not a control. `sql/matrix/access-matrix.yaml` lists persona × object × expectation (`visible`, `masked`, `hashed`, `denied`, `rows`, `regions`). The runner switches role with `USE ROLE`, runs the query, and compares.
```bash
scripts/access-matrix --dry-run     # parse only
scripts/access-matrix               # core cases (6 personas); add --stretch for cross-domain cases
```
- Tagging RAW changes what the pipeline reads. After the first apply, refresh and run the matrix: the `visible` cases fail if CURATED stored masked values (not yet confirmed on a live account):
  ```bash
  for t in UNDERWRITING.UNDERWRITING CLAIMS.CLAIMS LENDING.LENDING FINANCE.FINANCE; do
    snow sql -c handson_tf -q "ALTER DYNAMIC TABLE HANBIT_CURATED.$t REFRESH"
  done
  scripts/access-matrix
  ```
- **A denial needs a positive control.** A missing grant or table also returns "denied", so every persona and object with a `denied` case also has a case that must succeed (`AUDITOR` holds no data roles and is the exception). For marketing: an aggregate by `AGE_BAND` and a count filtered on `CUSTOMER_ID` succeed, while selecting those rows or that column fails. Predict each result before you run the matrix.
- `denied` passes only for privilege/policy errors. Network or warehouse errors abort the run (they would otherwise look like a "pass").
- **Break it on purpose:** `ALTER TAG HANBIT_GOV.TAGS.SENSITIVITY UNSET MASKING POLICY HANBIT_GOV.POLICIES.MASK_SENSITIVE_STRING;` then re-run: the `masked` cases FAIL with "leak". Fix it with `terraform apply`.
- To sign in as a separate user per persona (and to test sharing across accounts), see [guide 04b](04b-sharing.md).
- Afterwards, audit the matrix's own reads: `sql/audit.sql` (guide 07).

---
<!-- nav:bottom -->
[🏠 7-day map](../../README.md#7-day-map) · ← [05 Transform & Iceberg](05-transform-and-iceberg.md) · [04b Sharing](04b-sharing.md) →
<!-- /nav:bottom -->
