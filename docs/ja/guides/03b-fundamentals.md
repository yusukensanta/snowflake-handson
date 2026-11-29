# 03b · Snowflake の基礎

<!-- nav:top -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [03 データ取り込み](03-ingestion.md) · [05 変換と Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:top -->

**English:** [../../guides/03b-fundamentals.md](../../guides/03b-fundamentals.md)

ほかのガイドは Snowflake を使います。このガイドはエンジンの中身を確かめます。6 つの短いラボは、後続のガイドでは使わないサンドボックス用データベース `HANBIT_LAB` で実行します。リポジトリのルートで実行してください。それぞれ、ファイルを開き、結果を予想してから実行します。

このガイドが追加される前に `scripts/bootstrap` を実行した場合は、ラボ 5 に必要な権限を一度だけ付与してください:
```bash
snow sql -c handson_admin -q "GRANT EXECUTE TASK ON ACCOUNT TO ROLE TF_ADMIN"
```

## 1. マイクロパーティション、プルーニング、キャッシュ
テーブルは、変更されない圧縮された**マイクロパーティション**(非圧縮で 1 つあたり 50 〜 500 MB)として保存されます。Snowflake は各パーティションの全列の最小値と最大値を記録し、フィルター条件に一致し得ないものを読み飛ばします。これが**プルーニング**です。保守が必要なインデックスはありません。クラウドとの対応: Parquet の行グループ統計や、BigQuery のパーティショニングとクラスタリングが自動で効くイメージです。
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-1-pruning-and-cache.sql
```
| 比較するもの | 期待する結果 |
|---|---|
| 1a と 1b の `PARTITIONS_SCANNED` | ランダム順のテーブルはほぼすべて、ソート済みはごく一部 |
| 1c の `average_depth` | ランダム順は大きく、ソート済みは 1 に近い |
| 2: ウェアハウスキャッシュから読んだ割合 | サスペンド直後の 1 回目は約 0、2 回目は高くなる |
| 3: `result-cache` の 2 行 | 2 回目は大幅に速く、スキャンは 0 バイト |

2 つのキャッシュは寿命が異なります。**ウェアハウスキャッシュ**は稼働中のウェアハウス上にあり、サスペンドで失われます。これが `auto_suspend = 60` の代償です。[**結果キャッシュ**](https://docs.snowflake.com/en/user-guide/querying-persisted-results)は 24 時間保持され(再利用で延長)、変更されていないデータに対する同じクエリ文が条件です。ウェアハウスが稼働していなくても使えます。性能測定のときは無効にしてください。

実テーブルでプルーニングを効かせるには、フィルターする順にデータをロードします。クラスタリングキーを使うと大きなテーブルのソートを自動で維持できますが、サーバーレスの費用がかかります。

## 2. ウェアハウスサイズ
サイズを 1 段上げるごとに、計算資源と 1 時間あたりのクレジットが 2 倍になります(X-Small 1、Small 2、Medium 4)。課金は秒単位で、ウェアハウスの再開ごとに最低 60 秒です。
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-2-warehouse-size.sql
```
`SECONDS` と `QUERY_CREDITS` を比較してください。Small で時間が半分になれば、クエリの費用は同じで待ち時間が減ります。半分にならなければ、使っていない計算資源に払ったことになります。遅いクエリが 1 本なら(特にディスクへのスピルがある場合は)**スケールアップ**、多数のクエリが待たされるなら**スケールアウト**(マルチクラスターウェアハウス、Enterprise Edition)です。

スクリプトはサイズを元に戻します。途中で止まった場合は次を実行してください。実行しないと Terraform が差分(ドリフト)を報告します:
```bash
snow sql -c handson_tf -q "ALTER WAREHOUSE TRANSFORM_WH SET WAREHOUSE_SIZE = 'XSMALL'"
```

## 3. Time Travel、UNDROP、ゼロコピークローン
マイクロパーティションは変更されないため、テーブルの過去の版は[保持期間](https://docs.snowflake.com/en/user-guide/data-time-travel)の間は読み取れます。既定は 1 日で、Enterprise Edition の永続テーブルは最大 90 日です。その後、永続テーブルは Fail-safe に入り、復元できるのは Snowflake だけになります。一時的(transient)テーブルには Fail-safe がありません。
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-3-time-travel-and-clone.sql
```
合計が 1,000,000、次に 0、その後 2 回 1,000,000(過去の読み取りと復元後)になること。`UNDROP` 後は 1,000 行、クローンの合計は 2,000,000 で、元テーブルは 1,000,000 のままであること。

**クローン**はメタデータだけをコピーします。一瞬で完了し、ストレージが増えるのはその後に変更した分だけです。本番サイズのデータでのテストや、危険な変更前のコピーに使います。

## 4. 半構造化データ
`VARIANT` 列は、届いた JSON をそのまま保持します。Snowflake は内部で多くのパスを列として保存するため、スキーマを定義せずにフィルターできます。
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-4-semi-structured.sql
```
請求が 2 件、`CL1` の `CHANNEL` が空(存在しないキーは NULL)、`WRONG_CASE` が両方とも空(キーは大文字と小文字を区別)、続いて `FLATTEN` による履歴 3 行が返ること。

## 5. ストリームとタスク、Dynamic Table との比較
**ストリーム**はテーブルの変更に付けるしおりです。**タスク**はスケジュールに従って、またはストリームにデータがあるときに SQL を実行します。ストリームを読む DML 文を実行すると、しおりが先に進みます。
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-5-streams-and-tasks.sql
```
ストリームに `INSERT` の変更が 2 件、タスク実行が成功、`ORDER_TOTALS` に 1 行(注文 2 件、350)、ストリームの残りが 0 行になること。タスクがまだ完了していない場合は、少し待って最後の 3 つの文をもう一度実行してください。新しいタスクはサスペンド状態です。`EXECUTE TASK` はスケジュールを有効にせずに 1 回だけ実行します。

| | ストリームとタスク | Dynamic Table(ガイド 05) |
|---|---|---|
| 書く内容 | 各変更の適用方法 | 欲しい結果 |
| スケジュールと実行順 | 自分で管理 | `TARGET_LAG` を指定し、Snowflake が管理 |
| 向いている用途 | 手続き的な処理、`MERGE` のルール、ほかのコードの呼び出し | 結合、集計、重複排除を最新に保つ |

## 6. 計算資源とストレージの分離
テーブルは Snowflake が管理するストレージにあり、[ウェアハウス](https://docs.snowflake.com/en/user-guide/warehouses-overview)は計算資源だけです。ここでは 2 つのウェアハウス `TRANSFORM_WH` と `BI_WH` が 1 つのテーブルを扱います。
```bash
snow sql -c handson_tf -f sql/labs/fundamentals-6-compute-and-storage.sql
```
| ファイル内のステップ | 期待する結果 | 分かること |
|---|---|---|
| 2: サスペンド後 | `SHOW TABLES` に 1,000,000 行とバイト数が表示され、`COUNT(*)` が返り、`TRANSFORM_WH` はサスペンドのまま | データは稼働中の計算資源に依存しない。件数はメタデータから得られる |
| 3: `BI_WH` で読み取り | 結果が返る。`BI_WH` は起動し、`TRANSFORM_WH` はサスペンドのまま | 2 つ目のウェアハウスにコピーもロードも不要 |
| 4: `TRANSFORM_WH` で挿入し、`BI_WH` で読み取り | 追加した行が返る | データは 1 つなので、同期が不要 |
| 5: `BI_WH` のサイズ変更 | 変わるのは `BI_WH` のサイズだけで、`bytes` は前後で同じ | ストレージに触れずに計算資源のサイズを決められる |
| 6: クエリ履歴 | 両方のウェアハウス名が出る。`COUNT(*)` の行はサイズが空で、スキャンは 0 バイト | どの計算資源が何をしたか |

任意: 分離性を確かめるには、次を 2 つの端末で実行します。2 つはデータを共有しても計算資源は共有しないため、2 番目のクエリは 1 番目を待ちません。
```bash
# 端末 1: TRANSFORM_WH で意図的に重い自己結合を実行(結合後は約 10 億行)
snow sql -c handson_tf -q "USE ROLE TF_ADMIN; USE WAREHOUSE TRANSFORM_WH; SELECT COUNT(*), SUM(a.AMOUNT + b.AMOUNT) FROM HANBIT_LAB.DEMO.SHARED_ORDERS a JOIN HANBIT_LAB.DEMO.SHARED_ORDERS b ON a.CUSTOMER_NO = b.CUSTOMER_NO"
```
```bash
# 端末 2: 端末 1 の実行中に
snow sql -c handson_tf -q "USE ROLE TF_ADMIN; USE WAREHOUSE BI_WH; SELECT SUM(AMOUNT) FROM HANBIT_LAB.DEMO.SHARED_ORDERS"
```

稼働中のウェアハウスは読み取ったデータをキャッシュするため(ラボ 1)、計算資源が完全にステートレスというわけではありません。スクリプトは `BI_WH` のサイズを元に戻します。途中で止まった場合は次を実行してください:
```bash
snow sql -c handson_tf -q "ALTER WAREHOUSE BI_WH SET WAREHOUSE_SIZE = 'XSMALL'"
```

## 7. データ共有(概念のみ)
[Secure Data Sharing](https://docs.snowflake.com/en/user-guide/data-sharing-intro) を使うと、別の Snowflake アカウントが、コピーやパイプラインなしであなたのテーブルを照会できます。オブジェクトを**共有(share)**に付与し、利用側は自分の計算資源の費用を払います。2 つ目のアカウントが必要なので、ラボはありません。クラウドとの対応: Redshift のデータ共有、BigQuery の Analytics Hub。

## 後始末
```bash
snow sql -c handson_tf -q "DROP DATABASE IF EXISTS HANBIT_LAB"
```

## このステップのコスト
`TRANSFORM_WH` で約 1 クレジット、さらにラボ 6 で 0.5 未満(`TRANSFORM_WH` と `BI_WH` の合計)です(いずれも推定で、実測していません)。予備枠から使います。このウェアハウスのモニターは月 15 クレジットで、ガイド 05 に約 8 必要なため、ラボを繰り返す場合は `scripts/cost-guard --status` を確認してください。

## 確認

```bash
snow sql -c handson_tf -q "SHOW DATABASES LIKE 'HANBIT_LAB'"        # 行が返らない
snow sql -c handson_tf -q "SHOW WAREHOUSES LIKE '%_WH'"             # TRANSFORM_WH と BI_WH が X-Small
```

---
<!-- nav:bottom -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [03 データ取り込み](03-ingestion.md) · [05 変換と Iceberg](05-transform-and-iceberg.md) →
<!-- /nav:bottom -->
