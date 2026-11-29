# Snowflake Hands-On: Insurance & Financing Edition

[日本語版はこちら / Japanese: README.ja.md](README.ja.md)

Learn Snowflake by building a **governed, end-to-end data pipeline** for a fictional insurance and
consumer-lending group, within a **$400 trial budget**. Written for data engineers who already know
AWS, GCP or another cloud, so every Snowflake concept is mapped to something you know.

## What you build
Synthetic source data → ingestion (batch and Snowpipe Streaming) → RAW → curated Dynamic Tables →
Iceberg v3 tables and marts → Streamlit BI and AI, with **column, row and role-level restriction**
proven by an automated access test matrix, plus monitoring, FinOps and a clean teardown.

## 7-day map
| Day | Guide | Focus |
|---|---|---|
| 1 | [00 Orientation](docs/guides/00-orientation.md), [01 Setup](docs/guides/01-setup-and-guardrails.md), [02 RBAC & Terraform](docs/guides/02-rbac-and-terraform.md) | Orientation, guardrails first, RBAC, Terraform, import lab |
| 2 | [03 Ingestion](docs/guides/03-ingestion.md), [03b Fundamentals](docs/guides/03b-fundamentals.md) | Ingestion; pruning, caches, warehouses, Time Travel, clones, JSON, streams and tasks, compute/storage separation |
| 3 | [05 Transform & Iceberg](docs/guides/05-transform-and-iceberg.md) (part 1) | Transform to CURATED (policies attach there, so this comes first) |
| 4-5 | [04 Governance](docs/guides/04-governance.md) | Governance: tags, masking, row access, access matrix |
| opt | [04b Sharing](docs/guides/04b-sharing.md) | Share with a reader account; switch accounts and users to prove the policies |
| 5 | [05 Transform & Iceberg](docs/guides/05-transform-and-iceberg.md) (part 2) | Iceberg v3 |
| 6 | [06 BI & AI](docs/guides/06-bi-and-ai.md) | BI and AI |
| 7 | [07 Monitoring & FinOps](docs/guides/07-monitoring-finops-teardown.md) | Monitoring, FinOps |
| 7+ | [08 CI & apply](docs/guides/08-ci-and-apply.md) | CI and apply from GitHub Actions |
| opt | [Appendix AWS](docs/guides/appendix-aws.md) | Your own S3 bucket |
| end | [09 Teardown](docs/guides/09-teardown.md) | Remove everything: last, or whenever you stop |

## Cost
Planned ~53 credits (about $240 at $4.50), reserve ~20, hard stop 80 credits via resource monitor
(warehouses only; serverless features are not covered, see [guide 07](docs/guides/07-monitoring-finops-teardown.md)).
Details in [guide 00](docs/guides/00-orientation.md).
New to the terms? See the [Snowflake vocabulary with AWS and Google Cloud equivalents](docs/glossary.md).

## Security baseline
Nothing confidential is ever committed: no account ids, passwords, tokens, keys or Terraform state.
Run `scripts/check-secrets` before every commit. See guide 00.

## Start
`scripts/install-tools --execute && scripts/preflight`, then read guide 01.

## Status and disclaimer
- **Tested offline, not yet live-verified.** Unit tests, linters, `terraform validate` and CI pass, but the guides have not
  all been run end to end against a real Snowflake account. Syntax or availability that depends on your edition or region
  (Cortex, managed Iceberg storage, semantic views, Snowpipe Streaming) may differ; each guide says how to check.
- **Costs are yours.** Credit figures are estimates at an assumed $4.50/credit. Verify your own rate with
  `scripts/preflight`, keep the resource monitor, and use `scripts/cost-guard --suspend-all --execute` when idle.
- The company, people and data are **fictional and synthetic**. Not affiliated with or endorsed by Snowflake Inc.;
  Snowflake is a trademark of its owner.

## License and contributing
[MIT](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## Questions and sharing
Use [Discussions](https://github.com/yusukensanta/snowflake-handson/discussions): ask questions (Q&A), suggest guides (Ideas), or tell us how you used the
hands-on (Show and tell: edition, region, how far you got, credits you actually used). Bugs and doc fixes go to
issues or pull requests. English or Japanese is fine. Never post account identifiers or credentials.
