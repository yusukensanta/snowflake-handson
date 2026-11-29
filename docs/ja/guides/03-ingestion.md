# 03 · データ取り込み

<!-- nav:top -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [02 RBAC と Terraform](02-rbac-and-terraform.md) · [05 変換と Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:top -->

**English:** [../../guides/03-ingestion.md](../../guides/03-ingestion.md)

AWS アカウントは不要です。ファイルは Snowflake の**内部ステージ**(Snowflake が暗号化)に置き、行は **Snowpipe Streaming** で直接送ることもできます。

| 経路 | 使う場面 | クラウドでの類似 |
|---|---|---|
| `PUT` + `COPY INTO`(バッチ) | すでにあるファイル | `aws s3 cp` + Redshift の `COPY`、BigQuery のロードジョブ |
| Snowpipe Streaming(行単位) | イベント/行を送るプロデューサー、低遅延 | Kinesis Firehose / BigQuery Storage Write API |
| (付録)S3 + Snowpipe 自動取り込み | AWS アカウントがある場合 | S3 イベント → SQS → ローダー |

## 1. 合成データの生成
```bash
scripts/gen-data --execute       # 6 ドメイン × 20 万行 → data/out/*.csv.gz(圧縮後 約 21 MB、非圧縮 約 85 MB)
scripts/gen-data --execute --rows 1000  # 学習中は小さく実行
```
同じシードなら同一のバイト列になります。国民 ID 風の番号は、チェックディジットを意図的に不正にしています。どのテーブルも最後の列は `updated_at`(ソース側で行を最後に書き込んだ時刻)です。

## 2. スキーマ、ステージ、ファイル形式の作成(Terraform)
`terraform -chdir=terraform/envs/handson apply` で `HANBIT_RAW/CURATED/MARTS`、ドメインごとのマネージドアクセススキーマ、RAW の各スキーマに `LANDING` 内部ステージと `CSV_GZ` ファイル形式が作られます。

## 3. バッチロード
```bash
scripts/load-batch               # プレビュー
scripts/load-batch --execute     # ガイド 02 のロール付与が済むまでは TERRAFORM のアイデンティティで実行
scripts/load-batch --execute     # もう一度: 新規ロードは 0 行(COPY はロード済みファイルを記憶)
```
`sql/raw_tables.sql` は単一のスキーマ定義から生成されます(`scripts/gen-data --execute --emit-ddl sql/raw_tables.sql`)。差異が出るとテストが失敗します。

**以前のバージョンのリポジトリでデータをロードしましたか?** そのテーブルには `UPDATED_AT` 列がなく、`IF NOT EXISTS` のためにそのまま残ります。テーブルとステージ上のファイルを削除し(ラボのデータだけです)、第 1 節と第 3 節をやり直してから、CURATED(ガイド 05)とそのタグ・ポリシー(ガイド 04)を作り直してください:
```bash
for d in UNDERWRITING CLAIMS LENDING FINANCE RISK_FRAUD MARKETING; do
  snow sql -c handson_tf -q "DROP DYNAMIC TABLE IF EXISTS HANBIT_CURATED.$d.$d; DROP TABLE IF EXISTS HANBIT_RAW.$d.$d; DROP TABLE IF EXISTS HANBIT_RAW.$d.${d}_STREAM; REMOVE @HANBIT_RAW.$d.LANDING"
done
```

## 4. ストリーミングロード
```bash
scripts/stream-load --execute --domain claims --file data/out/claims.csv.gz
```
行は高性能 SDK(鍵ペア認証、バッチごとのオフセットトークン)を通じて `HANBIT_RAW.CLAIMS.CLAIMS_STREAM` に入ります。`PRIVATE_KEY_PASSPHRASE` の export が必要です。ここではバッチ手順で読み込んだのと同じファイルを、意図的にストリーミングします。ガイド 05 は両方のテーブルを結合し、請求ごとに 1 行を残します。`src/sfops/streaming.py` の `sdk_properties` が、`handson_tf` プロファイルを SDK のキー(`url`、`user`、`private_key_file`、`private_key_passphrase`、`role`)に変換します。**実アカウントでの完了は未確認です**。失敗した場合はエラーを貼ってください。

## 5. 壊れたファイルをロードする
実際のソースは不正な行も送ってきます。このラボでは、不正な行を 3 つ含む小さな請求ファイルを一時テーブルにロードするので、パイプラインには影響しません。リポジトリのルートで実行してください。
```bash
scripts/gen-data --execute --bad                    # data/bad/claims.bad.csv.gz: 正常 5 行、不正 3 行
snow sql -c handson_tf -f sql/labs/bad-file.sql
```
`sql/labs/bad-file.sql` を開き、実行する前に各結果を予想してください。

| 文 | 結果 |
|---|---|
| `COPY ... VALIDATION_MODE = RETURN_ERRORS` | エラー 3 件(数値列の文字列、存在しない日付、列の不足)。何もロードされない |
| `COPY ... ON_ERROR = CONTINUE` | 5 行ロード、3 行スキップ |
| `VALIDATE(..., JOB_ID => '_last')` | 拒否された 3 レコードとその理由 |

`COPY INTO` の既定は `ON_ERROR = ABORT_STATEMENT` で、不正な行が 1 つあると何もロードされません。2 つ目の文からこのオプションを外して確かめてください。請求データではどれを選びますか。拒否された行は誰が確認しますか。

## このステップのコスト
約 8 クレジット(XS の `LOAD_WH`、auto-suspend 60 秒)。ストリーミングはウェアハウス時間ではなく取り込み量に課金されます。壊れたファイルのラボで増えるのは `LOAD_WH` の数秒分です。

## 確認

```bash
snow sql -c handson_tf --warehouse LOAD_WH -q "SELECT COUNT(*) AS n FROM HANBIT_RAW.CLAIMS.CLAIMS"
snow sql -c handson_tf --warehouse LOAD_WH -q "SELECT COUNT(*) AS n FROM HANBIT_RAW.CLAIMS.CLAIMS_STREAM"   # ストリーミングの手順の後
snow sql -c handson_tf -q "LIST @HANBIT_RAW.CLAIMS.LANDING"                                                # ステージされた claims.csv.gz
scripts/verify-step 03 --execute
```
期待する結果:
- 1 つ目の件数が `--rows`(既定 20 万)と一致すること。ほかの 5 ドメイン(`LENDING`、`FINANCE`、`UNDERWRITING`、`RISK_FRAUD`、`MARKETING`)も、スキーマとテーブル名を変えて同様に確認します。
- 2 回目の `scripts/load-batch --execute` では、各 `COPY` が `0 files processed` で終わり、件数が変わらないこと。
- `_STREAM` の件数が、ストリーミングしたファイルの行数と一致すること。
- `scripts/verify-step 03` は CLAIMS テーブルに行があることしか確認しないので、件数は自分の目で確認してください。

---
<!-- nav:bottom -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [02 RBAC と Terraform](02-rbac-and-terraform.md) · [05 変換と Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:bottom -->
