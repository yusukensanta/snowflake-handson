# 05 · 変換と Iceberg

<!-- nav:top -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [03 データ取り込み](03-ingestion.md) · [04 ガバナンス](04-governance.md) →
<!-- /nav:top -->

**English:** [../../guides/05-transform-and-iceberg.md](../../guides/05-transform-and-iceberg.md)

## 1. Dynamic Tables による変換(ガイド 04 より先に行います)
**Dynamic Table** は、`TARGET_LAG` の範囲内で Snowflake が最新状態に保つ宣言的なクエリです。結果を記述すると、Snowflake が増分更新をスケジュールします。クラウドでの類似: 鮮度 SLA 付きのマテリアライズドビュー、または dbt モデルとそのスケジューラを 1 つにまとめたもの。

```bash
scripts/gen-data --execute --emit-curated sql/curated.sql  # コミット済み。単一のスキーマ定義から再生成可能
scripts/apply-curated                              # プレビュー
scripts/apply-curated --execute                    # HANBIT_CURATED に Dynamic Table 6 つとデータメトリックファンクション
```
CURATED 層で行うこと: ドメインごとのバッチ用テーブルと `_STREAM` テーブルを結合(UNION ALL)し、ビジネスキーごとに `UPDATED_AT` が最新の版を残して(両方の経路で届いた行は 1 回だけ現れ、更新は古い行を置き換えます)、列名を維持して(タグベースのマスキングがそのまま効くように)、`CUSTOMER_PSEUDO_ID = SHA2(秘密のソルト || customer_id)` を追加します。これにより、不正対策やマーケティングは生の識別子なしで結合できます。

**ハッシュが仮名になるのは、入力を推測できない場合だけです。** 顧客 ID は 7 桁なので、ソルトがリポジトリで公開されていると、誰でも 1,000 万通りの候補をすべてハッシュ化して突き合わせられます。そのため `sql/pseudo_salt.sql` は、ランダムなソルトを Snowflake 内で生成して `HANBIT_GOV.SECRETS` に保存し、読めるのは `TF_ADMIN` だけにします。`apply-curated` はこれを最初に実行し、既存の値は置き換えません。限界も理解してください。`TF_ADMIN` を持つ人は仮名を再計算でき、ソルトを置き換えると以前のデータとの結合が壊れます。また `CUSTOMER_ID` 自体は CURATED に残るため、仮名が保護するのは CURATED の外に出るデータ(第 2 節)です。違いを確かめるには、ワークシートで比べてください。`SHA2('C0000001', 256)` は誰が実行しても同じ値ですが、保存された `CUSTOMER_PSEUDO_ID` は異なります。

**`IF NOT EXISTS` を使う理由:** `CREATE OR REPLACE` は、テーブルに付けたマスキング/行ポリシーを黙って削除してしまいます。定義を変えるとき(または変更された定義を `git pull` したとき)は、そのテーブルを意図的に削除し(`DROP DYNAMIC TABLE HANBIT_CURATED.<DOMAIN>.<DOMAIN>`)、`scripts/apply-curated --execute` を再実行してください。列タグとポリシーは削除したテーブルと一緒に消えるので、続けて `terraform apply` と `scripts/apply-policies --execute` を実行します(ガイド 04)。第 2 節の `CLAIMS_FACT` もコピーなので、`sql/iceberg.sql` を再実行する前に削除してください。

**ラグとコスト:** `TARGET_LAG = '1 hour'` なら更新は少なく済みます。ラグ 1 分では `TRANSFORM_WH` が起き続け、コストが何倍にもなります。計測するには、1 日後に `TRANSFORM_WH` の `V_CREDITS_BY_WAREHOUSE` を比較します。使わないときはサスペンドします:
```bash
scripts/cost-guard --suspend-all --execute  # ウェアハウスは handson_admin、Dynamic Table とデータ品質チェックは handson_tf(所有者は TF_ADMIN)でサスペンド。失敗があれば終了コード 1
```
**データ品質:** `sql/dmf.sql` が、各キー列に `NULL_COUNT` と `DUPLICATE_COUNT` のデータメトリックファンクションを(毎時)付与します。結果は `SNOWFLAKE.LOCAL.DATA_QUALITY_MONITORING_RESULTS` に出ます。これらのチェックはサーバーレスのため、サスペンドするまでクレジットを消費し続け、リソースモニターでは停止できません。

サスペンド後に再開するには(再びコストがかかります):
```bash
for t in UNDERWRITING.UNDERWRITING CLAIMS.CLAIMS LENDING.LENDING FINANCE.FINANCE RISK_FRAUD.RISK_FRAUD MARKETING.MARKETING; do
  snow sql -c handson_tf -q "ALTER DYNAMIC TABLE HANBIT_CURATED.$t RESUME"
  snow sql -c handson_tf -q "ALTER TABLE HANBIT_CURATED.$t SET DATA_METRIC_SCHEDULE = '60 MINUTE'"
done
```

## このステップ(変換)のコスト
約 8 クレジット。ほとんどは XS での 120 万行の初回フルリフレッシュです。2 回目のバッチの演習で増えるのは `LOAD_WH` と `TRANSFORM_WH` の数分分です。

## 確認(変換)

```bash
snow sql -c handson_tf -q "SHOW DYNAMIC TABLES IN DATABASE HANBIT_CURATED"   # 6 行、scheduling_state は ACTIVE
snow sql -c handson_tf --warehouse TRANSFORM_WH -q "SELECT (SELECT COUNT(*) FROM HANBIT_RAW.CLAIMS.CLAIMS) AS batch_n, (SELECT COUNT(*) FROM HANBIT_RAW.CLAIMS.CLAIMS_STREAM) AS stream_n, (SELECT COUNT(*) FROM HANBIT_CURATED.CLAIMS.CLAIMS) AS curated_n"
scripts/verify-step 05 --execute
```
Dynamic Table が 6 つあり、`curated_n` と `batch_n` が一致すること。ガイド 03 で `claims.csv.gz` をストリーミングした場合は `stream_n` も `batch_n` と同じになります。RAW にはすべての請求が 2 回、CURATED には 1 回入ります。クエリを実行する前に 3 つの値を予想してみてください。作成直後は最初のリフレッシュが実行中のことがあるので、数分待ってから再実行してください。Snowsight では **Monitoring > Dynamic tables** で見られます。

## 演習: データを変更してリフレッシュを観察する
ここまでは、最初のロード以降に何も変わっていません。2 回目のバッチを送ります。どのドメインにも、既存キーの更新、完全な重複、新しいキー、キーのない 3 行が含まれます。
```bash
scripts/gen-data --execute --changes                # data/changes。ガイド 03 で --rows や --seed を指定した場合は同じ値を指定
scripts/load-batch --execute --dir data/changes
```
既定の 20 万行では、最初の 3 種類はそれぞれ 1,000 行です(行数 / 200、最低 1)。**先に進む前に、claims の `batch_n` と `curated_n` を予想してください。** 次に `sql/labs/second-batch.sql` を開き、各クエリを読んでから実行します:
```bash
snow sql -c handson_tf -f sql/labs/second-batch.sql
```
期待する結果:
- `batch_n` は 3,003 増えて 203,003。リフレッシュ後の `curated_n` は 201,001 です。新しいキー 1,000 件と、キーなしの行 1 件が増えます。更新は行を置き換え、重複は消え、キーのない行はすべて 1 つのパーティションにまとまります。
- リフレッシュ履歴では、手動(`MANUAL`)リフレッシュが `INCREMENTAL` になります。定期リフレッシュが先に実行された場合、手動分は `NO_DATA` になり、変更はその前の行に記録されています。`FULL` の場合は `refresh_mode_reason` を確認してください。
- `NULL_KEYS` は 1、`DUPLICATE_KEYS` は 0 です。重複排除は機能し、それで扱えないものはデータメトリック関数が検出します。その行はどこで除外しますか。除外すると何に気付けなくなりますか。
- 最後のクエリには、`scripts/bootstrap` が `TF_ADMIN` に与える権限が必要です。以前のバージョンで bootstrap を実行した場合は、一度だけ実行してください: `snow sql -c handson_admin -q "GRANT APPLICATION ROLE SNOWFLAKE.DATA_QUALITY_MONITORING_VIEWER TO ROLE TF_ADMIN"`。

## 2. Snowflake 管理ストレージ上の Iceberg v3
Apache Iceberg はオープンなテーブルフォーマットです。データは Parquet ファイルとメタデータで構成され、どのエンジンからも読めます。**Snowflake をカタログ、Snowflake 管理ストレージを保存先**にすると、S3 バケットや IAM ロールを自分で用意せずにオープン形式のテーブルを使えます(AWS バケット版は付録にあり、リポジトリのオーナーは適用しません)。クラウドでの類似: Glue/Hive 方式の Iceberg テーブルから、ストレージ周りの配線を除いたもの。

```bash
snow sql -c handson_tf -f sql/iceberg.sql      # HANBIT_MARTS.LAKE.CLAIMS_FACT を作成(ICEBERG_VERSION = 3)
```
- `ICEBERG_VERSION` は作成時に固定されます(`ALTER` では変更できません)。既定は v2 で、このラボでは v3 を明示します。確認は `SHOW PARAMETERS LIKE 'ICEBERG_VERSION' IN TABLE ...` で行います。
- テーブルには仮名化済みで機微でない列だけを入れます。**外部エンジンは、Horizon カタログ経由で接続しない限り、マスキングポリシーや行アクセスポリシーの対象外**です。そのため、生の PII をオープン形式のテーブルに公開してはいけません。これがこの節のガバナンス上の最大の教訓です。

### Snowflake の外から読む
最小権限のユーザー/ロール用にプログラマティックアクセストークンを作成し、環境変数に設定します(コミットしないこと)。その後:
```bash
export SNOWFLAKE_ACCOUNT_URL="https://<your-account>.snowflakecomputing.com"
export SNOWFLAKE_PAT="<token>"
scripts/open-read          # Horizon Iceberg REST カタログ経由で PyIceberg が読み取り
```

### フォールバック
ap-northeast-2 のトライアルでは、Snowflake 管理の Iceberg ストレージや v3 が有効でない場合があります。`scripts/preflight --execute` が確認します。`sql/iceberg.sql` が失敗したら、この節は概念の学習にとどめ、エラーをメモして先へ進んでください。後続のガイドはこれに依存しません。

## このステップ(Iceberg)のコスト
約 1 クレジット(XS での CTAS 1 回とストレージ)。

## 確認(Iceberg)

```bash
snow sql -c handson_tf --warehouse TRANSFORM_WH -q "SELECT COUNT(*) AS n FROM HANBIT_MARTS.LAKE.CLAIMS_FACT"
snow sql -c handson_tf -q "SHOW PARAMETERS LIKE 'ICEBERG_VERSION' IN TABLE HANBIT_MARTS.LAKE.CLAIMS_FACT"
```
`n` がテーブル作成時点の CURATED の claims 件数と一致し(`CLAIMS_FACT` はコピーなのでリフレッシュされません)、パラメータ値が `3` であること。`sql/iceberg.sql` が失敗した場合は、上のフォールバックに従って先へ進んでください。

---
<!-- nav:bottom -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [03 データ取り込み](03-ingestion.md) · [04 ガバナンス](04-governance.md) →
<!-- /nav:bottom -->
