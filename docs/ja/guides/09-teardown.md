# 09 · 後片付け

<!-- nav:top -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [付録 AWS](appendix-aws.md)
<!-- /nav:top -->

**English:** [../../guides/09-teardown.md](../../guides/09-teardown.md)

最後に、または途中でやめる日に実行します。[ガイド 08](08-ci-and-apply.md) と[付録](appendix-aws.md)は任意で、稼働中のアカウントが必要なので、先に済ませてください。

## 一時停止する場合
後で再開する場合は、削除せずにサスペンドします: `scripts/cost-guard --suspend-all --execute`。ウェアハウス、Dynamic Table、そのデータ品質チェックは止まりますが、アラート、タスク、パイプは対象外です([ガイド 07](07-monitoring-finops-teardown.md))。再開方法は[ガイド 05](05-transform-and-iceberg.md) を参照してください。

## 実行する前に
- **`terraform init` の前(ガイド 02 の前)でやめた場合**は、先に `terraform -chdir=terraform/envs/handson init` を実行してください。実行しないと destroy の手順が失敗します。
- **ガイド 08 を実施した場合**、ステートは HCP Terraform にあります。同じシェルで、ステップ 1d と同様に `TF_CLOUD_ORGANIZATION` と `TF_WORKSPACE` を export し、`terraform -chdir=terraform/envs/handson state list` が空でないことを確認してください。
- **残したいものは先に退避してください。** `HANBIT_GOV` の仮名用ソルトを含め、ラボのデータはすべて削除されます。

## 後片付けを実行する
`terraform destroy` は認証情報を `SNOWFLAKE_*` 変数から読み取りますが、`scripts/teardown` はそれらを読み込みません。リポジトリのルートで、すべて同じシェルで実行してください:
```bash
read -rs PRIVATE_KEY_PASSPHRASE && export PRIVATE_KEY_PASSPHRASE   # パスフレーズを入力して Enter
source scripts/tf-env                                              # Terraform が読む変数を export する
scripts/teardown               # プレビュー
scripts/teardown --execute --yes  # コンピュートをサスペンドし、HANBIT_LAB と共有ラボを削除、ポリシーを解除、terraform destroy、OPS DB・モニター(アカウントとウェアハウス)・TERRAFORM ユーザー・TF_ADMIN を削除
```
スクリプト内の `snow sql -c handson_admin` の手順は、その接続のユーザー、ロール、鍵をそのまま使います。破壊的な操作のため、`--execute` がなければプレビューのみで、`--execute` を付けても `--yes` なしでは実行を拒否します。エラーで止まった場合、それ以降の手順は実行されていません。原因を直して再実行してください。

**先にポリシーを解除する理由:** `scripts/apply-policies` は、行アクセスポリシー、集計ポリシー、プロジェクションポリシーをテーブルに、サービス用の認証ポリシーを `TERRAFORM` ユーザーに、Terraform の外で設定します。Snowflake は[設定中のポリシーの削除を拒否する](https://docs.snowflake.com/en/sql-reference/sql/drop-row-access-policy)ため、スクリプトは `terraform destroy` の前にそれらを解除します。一度も設定していないものに `not detached, continuing` の行が出るのは正常です。

**[ガイド 04b](04b-sharing.md) を実施した場合**、スクリプトは最初に `scripts/sharing-lab cleanup` を実行し、リーダーアカウント、シェア、`HANBIT_SHARE`、ペルソナユーザーを削除して、その鍵と接続設定も消します。`sharing lab not fully removed` と表示されても後片付けは続行するので、`SHOW MANAGED ACCOUNTS` と `SHOW SHARES` を自分で確認してください。残ったリーダーアカウントはクレジットを消費する可能性があります。

## スクリプトが削除しないもの
- 手作業で作ったマネージドアカウント(`SHOW MANAGED ACCOUNTS`)。
- ローカルの鍵: 生成した `~/.snowflake/*.p8` を削除し、下の確認の後で[ガイド 01](01-setup-and-guardrails.md) の説明に従って管理者の鍵も削除してください。
- ガイド 08: 別途作成した plan 用のユーザーとロール、GitHub 環境のシークレット、HCP Terraform の API トークンとワークスペース。
- 付録: 作成した AWS リソース。
- トライアルアカウント自体: 学習が終わったら解約してください。

## このステップのコスト
0.5 クレジット未満。後片付けにより、継続的なコストはすべて止まります。

## 確認

```bash
# 管理者用の鍵がまだあるうちに実行する
snow sql -c handson_admin -q "SHOW WAREHOUSES"            # LOAD_WH、TRANSFORM_WH、BI_WH、MONITOR_WH が残っていない
snow sql -c handson_admin -q "SHOW RESOURCE MONITORS"     # *_WH_MONITOR と HANDSON_ACCOUNT_MONITOR が残っていない
snow sql -c handson_admin -q "SHOW DATABASES LIKE 'HANBIT%'"   # 行が返らない
snow sql -c handson_admin -q "SHOW USERS LIKE 'TERRAFORM'"   # 行が返らない
snow sql -c handson_admin -q "SHOW MANAGED ACCOUNTS"         # HANBIT_READER がない
snow sql -c handson_admin -q "SHOW USERS LIKE 'HANBIT%'"     # 行が返らない
```
後片付けの後は `handson_tf` 接続が使えなくなるため、これらの確認には `handson_admin` を使います。

---
<!-- nav:bottom -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [付録 AWS](appendix-aws.md)
<!-- /nav:bottom -->
