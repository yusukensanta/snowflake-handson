# 09 · Teardown

<!-- nav:top -->
[🏠 7-day map](../../README.md#7-day-map) · ← [Appendix AWS](appendix-aws.md)
<!-- /nav:top -->

**Japanese version:** [../ja/guides/09-teardown.md](../ja/guides/09-teardown.md)

Do this last, or on whatever day you stop. [Guide 08](08-ci-and-apply.md) and the [appendix](appendix-aws.md) are optional and need the live account, so finish them first.

## Pausing instead
Coming back later? Suspend rather than destroy: `scripts/cost-guard --suspend-all --execute`. It stops warehouses, Dynamic Tables and their data quality checks, not alerts, tasks or pipes ([guide 07](07-monitoring-finops-teardown.md)). To resume, see [guide 05](05-transform-and-iceberg.md).

## Before you run it
- **Stopped before `terraform init`** (before guide 02)? Run `terraform -chdir=terraform/envs/handson init` first, or the destroy step fails.
- **Did guide 08?** The state now lives in HCP Terraform. In the same shell, export `TF_CLOUD_ORGANIZATION` and `TF_WORKSPACE` as in its step 1d, and check that `terraform -chdir=terraform/envs/handson state list` is not empty.
- **Keep what you want to keep.** All lab data goes, including the pseudonym salt in `HANBIT_GOV`.

## Tear down
`terraform destroy` reads its credentials from `SNOWFLAKE_*` variables, and `scripts/teardown` does not load them. Run all of this in one shell, from the repo root:
```bash
read -rs PRIVATE_KEY_PASSPHRASE && export PRIVATE_KEY_PASSPHRASE   # type the passphrase, then Enter
source scripts/tf-env                                              # exports the variables Terraform reads
scripts/teardown               # preview
scripts/teardown --execute --yes  # suspend compute, drop HANBIT_LAB and the sharing lab, detach policies, terraform destroy, drop OPS db, monitors, TERRAFORM user, TF_ADMIN
```
The `snow sql -c handson_admin` steps inside the script keep the user, role and key of that connection. It is destructive: without `--execute` it only previews, and with `--execute` it refuses to run without `--yes`. If it stops with an error, nothing after that step ran: fix the cause and run it again.

**Why detach first?** `scripts/apply-policies` attaches the row access, aggregation and projection policies to tables, and a service authentication policy to the `TERRAFORM` user, outside Terraform. Snowflake [refuses to drop an attached policy](https://docs.snowflake.com/en/sql-reference/sql/drop-row-access-policy), so the script removes them before `terraform destroy`. A `not detached, continuing` line is normal for anything you never attached.

**If you ran [guide 04b](04b-sharing.md),** the script first runs `scripts/sharing-lab cleanup`, which drops the reader account, the share, `HANBIT_SHARE` and the persona users, and removes their keys and connections. If it prints `sharing lab not fully removed`, the teardown continues; check `SHOW MANAGED ACCOUNTS` and `SHOW SHARES` yourself, because a reader account left behind can still use credits.

## What the script leaves behind
- Managed accounts you created by hand (`SHOW MANAGED ACCOUNTS`).
- Local keys: delete the `~/.snowflake/*.p8` files you generated, and remove the admin key as [guide 01](01-setup-and-guardrails.md) describes, after the checks below.
- Guide 08: any separate plan user and role you created, the GitHub environment secrets, the HCP Terraform API token and workspace.
- Appendix: your AWS resources.
- The trial account itself: cancel it if you are finished.

## Cost of this step
Under 0.5 credits; teardown stops all recurring cost.

## Verify

```bash
# run while the admin key still exists
snow sql -c handson_admin -q "SHOW WAREHOUSES"            # none of LOAD_WH, TRANSFORM_WH, BI_WH, MONITOR_WH
snow sql -c handson_admin -q "SHOW RESOURCE MONITORS"     # no *_WH_MONITOR and no HANDSON_ACCOUNT_MONITOR
snow sql -c handson_admin -q "SHOW DATABASES LIKE 'HANBIT%'"   # no rows
snow sql -c handson_admin -q "SHOW USERS LIKE 'TERRAFORM'"   # no rows
snow sql -c handson_admin -q "SHOW MANAGED ACCOUNTS"         # no HANBIT_READER
snow sql -c handson_admin -q "SHOW USERS LIKE 'HANBIT%'"     # no rows
```
After teardown the `handson_tf` connection no longer works, so use `handson_admin` for these checks.

---
<!-- nav:bottom -->
[🏠 7-day map](../../README.md#7-day-map) · ← [Appendix AWS](appendix-aws.md)
<!-- /nav:bottom -->
