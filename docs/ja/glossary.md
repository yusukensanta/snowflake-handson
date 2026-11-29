# Snowflake 用語集(AWS / Google Cloud との対応)

[🏠 README](../../README.ja.md) · [00 概要](guides/00-orientation.md) · [English](../glossary.md)

このチュートリアルと Snowflake の主要機能で出てくる用語です。Snowflake ドキュメントの全用語ではありません。
リンクは 2026-11-29 に確認しました。

**読み方**
- 用語は Snowflake の公式ドキュメント(英語)にリンクしています。URL の `/en/` を `/ja/` に変えると日本語版を読める場合があります。
- AWS / Google Cloud の欄は「まず比較して見るもの」で、そのまま置き換えられるものではありません。**(部分的)** は一部しか重ならないか、
  仕組みがかなり違うことを表します。**—** は挙げるほど近いものがないことを表します。
- かっこ内のエディションは必要な最低エディションです。提供状況は変わるため、リンク先で確認してください。

**目次:** [アカウントと基盤](#アカウントと基盤) · [コンピュート](#コンピュート) · [データベース、テーブル、ストレージ](#データベーステーブルストレージ) · [データ取り込みとパイプライン](#データ取り込みとパイプライン) · [ID、アクセス制御、ネットワーク](#idアクセス制御ネットワーク) · [ガバナンスと監査](#ガバナンスと監査) · [データ共有と事業継続](#データ共有と事業継続) · [AI、ML、アプリケーション](#aimlアプリケーション) · [監視とコスト](#監視とコスト) · [最近の名称変更](#最近の名称変更)

## アカウントと基盤

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Organization](https://docs.snowflake.com/en/user-guide/organizations) | 1 顧客の全アカウントをまとめる単位。アカウント作成や組織全体の利用状況を扱う | [AWS Organizations](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_introduction.html) | [Organization resource](https://docs.cloud.google.com/resource-manager/docs/cloud-platform-resource-hierarchy) |
| [Account](https://docs.snowflake.com/en/user-guide/admin-account-identifier) | 1 つのクラウドリージョンにある環境。ユーザー、ロール、データベース、コンピュートを独自に持つ | [AWS account](https://docs.aws.amazon.com/accounts/latest/reference/accounts-welcome.html)(部分的) | [Project](https://docs.cloud.google.com/resource-manager/docs/creating-managing-projects)(部分的) |
| [Account identifier / locator](https://docs.snowflake.com/en/user-guide/admin-account-identifier) | 接続先アカウントの指定方法。`組織-アカウント` 名、または旧来のロケーター | [Account ID](https://docs.aws.amazon.com/accounts/latest/reference/manage-acct-identifiers.html)(部分的) | [Project ID](https://docs.cloud.google.com/resource-manager/docs/creating-managing-projects)(部分的) |
| [Region](https://docs.snowflake.com/en/user-guide/intro-regions) | アカウントが稼働するクラウドと場所。ダイレクトシェアは同一リージョン内のみ | [Region](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-regions-availability-zones.html) | [Location](https://docs.cloud.google.com/bigquery/docs/locations) |
| [Edition](https://docs.snowflake.com/en/user-guide/intro-editions) | サービス階層(Standard、Enterprise、Business Critical、VPS)。使える機能とクレジット単価が変わる | — | [BigQuery editions](https://docs.cloud.google.com/bigquery/docs/editions-intro)(部分的) |
| [Cloud services layer](https://docs.snowflake.com/en/user-guide/intro-key-concepts) | 認証、メタデータ、最適化を担う管理層。ウェアハウス使用量の一定割合を超えた分のみ課金 | — | — |
| [Credit](https://docs.snowflake.com/en/user-guide/cost-understanding-compute) | コンピュート消費の単位。単価はエディションとリージョンで決まる | [RPU-hour](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-capacity.html)(部分的) | [Slot-hour](https://docs.cloud.google.com/bigquery/docs/slots)(部分的) |
| [Snowsight](https://docs.snowflake.com/en/user-guide/ui-snowsight) | Web 画面。ワークシート、監視、管理 | [Redshift query editor v2](https://docs.aws.amazon.com/redshift/latest/mgmt/query-editor-v2.html)(部分的) | [BigQuery Studio](https://docs.cloud.google.com/bigquery/docs/query-overview)(部分的) |
| [Snowflake CLI (`snow`)](https://docs.snowflake.com/en/developer-guide/snowflake-cli/index) | コマンドラインクライアント。SQL が中心で、一部の開発作業にサブコマンドがある | [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-welcome.html)(部分的) | [bq tool](https://docs.cloud.google.com/bigquery/docs/reference/bq-cli-reference)(部分的) |
| [SnowSQL](https://docs.snowflake.com/en/user-guide/snowsql) | 旧コマンドラインクライアント。新規には Snowflake CLI を使う | — | — |

## コンピュート

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Virtual warehouse](https://docs.snowflake.com/en/user-guide/warehouses-overview) | 起動・サイズ変更・停止ができる名前付きの計算クラスタ。ストレージと分離し、稼働中は秒課金(最小 60 秒) | [Redshift Serverless workgroup](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-workgroup-namespace.html)(部分的) | [Slot reservation](https://docs.cloud.google.com/bigquery/docs/reservations-intro)(部分的) |
| [Multi-cluster warehouse](https://docs.snowflake.com/en/user-guide/warehouses-multicluster) | クエリが待たされるとクラスタを追加(Enterprise)。同時実行性を上げ、1 クエリは速くならない | [Concurrency scaling](https://docs.aws.amazon.com/redshift/latest/dg/concurrency-scaling.html) | [Slot autoscaling](https://docs.cloud.google.com/bigquery/docs/slots#slot-autoscaling)(部分的) |
| [Generation 2 (Gen2) standard warehouse](https://docs.snowflake.com/en/user-guide/warehouses-gen2) | より高速なハードウェアと改良を加えた新世代の標準ウェアハウス | — | — |
| [Auto-suspend / auto-resume](https://docs.snowflake.com/en/user-guide/warehouses-considerations) | アイドル時に停止し、次のクエリで再開する。主なコスト対策 | — | — |
| [Snowpark-optimized warehouse](https://docs.snowflake.com/en/user-guide/warehouses-snowpark-optimized) | ノードあたりのメモリが大きいウェアハウス。ML や重い Python 向け | — | — |
| [Interactive warehouse](https://docs.snowflake.com/en/user-guide/interactive) | ダッシュボードや API のような低レイテンシ・高同時実行向けのウェアハウス | — | — |
| [Adaptive Compute](https://docs.snowflake.com/en/user-guide/warehouses-adaptive) | 手動のサイズ指定なしに、資源の割り当てと拡縮を自動で行う計算(Enterprise) | [Redshift Serverless](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-whatis.html)(部分的) | [Slot autoscaling](https://docs.cloud.google.com/bigquery/docs/slots#slot-autoscaling)(部分的) |
| [Query Acceleration Service](https://docs.snowflake.com/en/user-guide/query-acceleration-service) | 突出して重いクエリのスキャン部分に、サーバーレスの追加計算を割り当てる | — | — |
| [Serverless compute](https://docs.snowflake.com/en/user-guide/cost-understanding-compute) | パイプやサーバーレスタスクなどに使う Snowflake 管理の計算資源。リソースモニターの対象外 | [Redshift Serverless](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-whatis.html)(部分的) | [On-demand compute](https://docs.cloud.google.com/bigquery/docs/slots)(部分的) |
| [Resource monitor](https://docs.snowflake.com/en/user-guide/resource-monitors) | ウェアハウスのクレジット上限。通知や停止ができる | [Redshift usage limits](https://docs.aws.amazon.com/redshift/latest/mgmt/rs-mgmt-set-limit-cluster.html)(部分的) | [Custom quotas](https://docs.cloud.google.com/bigquery/docs/custom-quotas)(部分的) |
| [Budget](https://docs.snowflake.com/en/user-guide/budgets) | サーバーレス機能も対象にできる支出上限と通知 | [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) | [Cloud Billing budgets](https://docs.cloud.google.com/billing/docs/how-to/budgets) |
| [Result cache (persisted results)](https://docs.snowflake.com/en/user-guide/querying-persisted-results) | 同一クエリでデータが未変更なら、ウェアハウスを使わず結果を再利用(24 時間、再利用で延長) | [Result caching](https://docs.aws.amazon.com/redshift/latest/dg/c_challenges_achieving_high_performance_queries.html) | [Cached results](https://docs.cloud.google.com/bigquery/docs/cached-results) |

## データベース、テーブル、ストレージ

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Database / schema](https://docs.snowflake.com/en/sql-reference/ddl-database) | オブジェクトの 2 階層の名前空間: `database.schema.object` | [Redshift database and schema](https://docs.aws.amazon.com/redshift/latest/dg/r_Schemas_and_tables.html)(部分的) | [Project and dataset](https://docs.cloud.google.com/bigquery/docs/datasets-intro)(部分的) |
| [Micro-partition](https://docs.snowflake.com/en/user-guide/tables-clustering-micropartitions) | 自動で作られる不変の列指向ストレージ単位。最小/最大値のメタデータで読み飛ばしができる | [Blocks and zone maps](https://docs.aws.amazon.com/redshift/latest/dg/c_columnar_storage_disk_mem_mgmnt.html)(部分的) | [Storage blocks](https://docs.cloud.google.com/bigquery/docs/storage_overview)(部分的) |
| [Clustering key / Automatic Clustering](https://docs.snowflake.com/en/user-guide/tables-clustering-keys) | 大きなテーブルのプルーニングを改善するための並び順の指定。バックグラウンドで維持される | [Sort keys](https://docs.aws.amazon.com/redshift/latest/dg/t_Sorting_data.html)(部分的) | [Clustered tables](https://docs.cloud.google.com/bigquery/docs/clustered-tables) |
| [Search optimization service](https://docs.snowflake.com/en/user-guide/search-optimization-service) | 絞り込みの強い検索のための追加アクセスパス | — | [Search indexes](https://docs.cloud.google.com/bigquery/docs/search-intro)(部分的) |
| [Permanent / transient / temporary table](https://docs.snowflake.com/en/user-guide/tables-temp-transient) | 寿命と復旧範囲が異なる。transient は Fail-safe がなく、temporary はセッション限り | [Temporary tables](https://docs.aws.amazon.com/redshift/latest/dg/r_CREATE_TABLE_NEW.html)(部分的) | [Tables](https://docs.cloud.google.com/bigquery/docs/tables-intro)(部分的) |
| [Time Travel](https://docs.snowflake.com/en/user-guide/data-time-travel) | 保持期間内の過去データを参照、クローン、復元する | [Snapshots](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-snapshots.html)(部分的) | [Time travel](https://docs.cloud.google.com/bigquery/docs/time-travel) |
| [Fail-safe](https://docs.snowflake.com/en/user-guide/data-failsafe) | Time Travel 終了後の 7 日間(permanent テーブル)。復旧できるのは Snowflake のみ | — | [Fail-safe](https://docs.cloud.google.com/bigquery/docs/time-travel) |
| [Backups](https://docs.snowflake.com/en/user-guide/backups) | 復旧用の特定時点のコピー。変更不可にもできる(リテンションロックは Business Critical) | [AWS Backup](https://docs.aws.amazon.com/aws-backup/latest/devguide/whatisbackup.html)(部分的) | [Table snapshots](https://docs.cloud.google.com/bigquery/docs/table-snapshots-intro)(部分的) |
| [Zero-copy clone](https://docs.snowflake.com/en/sql-reference/sql/create-clone) | どちらかが変更されるまでストレージを共有する書き込み可能なコピー | [Aurora cloning](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Managing.Clone.html)(部分的) | [Table clones](https://docs.cloud.google.com/bigquery/docs/table-clones-intro) |
| [View / secure view](https://docs.snowflake.com/en/user-guide/views-secure) | secure view は定義を隠し、隠した行が漏れる最適化を行わない。ビューを共有する際の形式 | [Views](https://docs.aws.amazon.com/redshift/latest/dg/r_CREATE_VIEW.html)(部分的) | [Authorized views](https://docs.cloud.google.com/bigquery/docs/authorized-views)(部分的) |
| [Materialized view](https://docs.snowflake.com/en/user-guide/views-materialized) | バックグラウンドで最新化される事前計算結果(Enterprise、単一テーブル) | [Materialized views](https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-overview.html) | [Materialized views](https://docs.cloud.google.com/bigquery/docs/materialized-views-intro) |
| [Dynamic table](https://docs.snowflake.com/en/user-guide/dynamic-tables/overview) | クエリで定義し、目標ラグに合わせて自動更新されるテーブル。宣言的パイプライン | [Auto-refresh materialized views](https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-refresh.html)(部分的) | [Materialized views](https://docs.cloud.google.com/bigquery/docs/materialized-views-intro)(部分的) |
| [External table](https://docs.snowflake.com/en/user-guide/tables-external-intro) | クラウドストレージ上のファイルを読み取り専用テーブルとして扱う。将来非推奨になると予告されており、Iceberg テーブルが代替候補 | [Redshift Spectrum](https://docs.aws.amazon.com/redshift/latest/dg/c-using-spectrum.html) | [External tables](https://docs.cloud.google.com/bigquery/docs/external-tables) |
| [Apache Iceberg table](https://docs.snowflake.com/en/user-guide/tables-iceberg) | オープンな Iceberg 形式のテーブル。他のエンジンから読める | [Amazon S3 Tables](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-tables.html) | [Apache Iceberg managed tables](https://docs.cloud.google.com/bigquery/docs/biglake-iceberg-tables-in-bigquery) |
| [External volume](https://docs.snowflake.com/en/user-guide/tables-iceberg-configure-external-volume) | 自分で管理する Iceberg ファイルの保存先と認証を定義するオブジェクト | — | — |
| [Catalog integration](https://docs.snowflake.com/en/user-guide/tables-iceberg-configure-catalog-integration) | 外部の Iceberg カタログに接続する設定 | [Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html)(部分的) | [Lakehouse runtime catalog](https://docs.cloud.google.com/lakehouse/docs/about-lakehouse-runtime-catalog)(部分的) |
| [Horizon Iceberg REST access](https://docs.snowflake.com/en/user-guide/tables-iceberg-access-using-external-query-engine-snowflake-horizon) | 外部エンジンが Horizon Catalog の Iceberg REST API 経由で Snowflake 管理の Iceberg テーブルを使う(`scripts/open-read` で利用) | [Glue Iceberg REST endpoint](https://docs.aws.amazon.com/glue/latest/dg/connect-glu-iceberg-rest.html)(部分的) | [Lakehouse runtime catalog](https://docs.cloud.google.com/lakehouse/docs/about-lakehouse-runtime-catalog)(部分的) |
| [Snowflake Open Catalog](https://docs.snowflake.com/en/user-guide/opencatalog/overview) | 独立した Apache Polaris のマネージドサービス。新規利用は受付終了で、Horizon Catalog を使う | [Glue Iceberg REST endpoint](https://docs.aws.amazon.com/glue/latest/dg/connect-glu-iceberg-rest.html)(部分的) | [Lakehouse runtime catalog](https://docs.cloud.google.com/lakehouse/docs/about-lakehouse-runtime-catalog)(部分的) |
| [Hybrid table](https://docs.snowflake.com/en/user-guide/tables-hybrid) | キー制約とインデックスを持つ行指向テーブル。トランザクション向け(Unistore) | [Amazon Aurora](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/CHAP_AuroraOverview.html)(部分的) | [Spanner](https://docs.cloud.google.com/spanner/docs)(部分的) |
| [Snowflake Postgres](https://docs.snowflake.com/en/user-guide/snowflake-postgres/about) | Snowflake が運用するマネージド PostgreSQL | [Aurora PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.AuroraPostgreSQL.html) | [Cloud SQL for PostgreSQL](https://docs.cloud.google.com/sql/docs/postgres/introduction) |
| [VARIANT (semi-structured data)](https://docs.snowflake.com/en/sql-reference/data-types-semistructured) | JSON 形式の値を持つ型。パス記法と `FLATTEN` で参照する | [SUPER type](https://docs.aws.amazon.com/redshift/latest/dg/r_SUPER_type.html) | [JSON type](https://docs.cloud.google.com/bigquery/docs/json-data) |
| [Sequence](https://docs.snowflake.com/en/user-guide/querying-sequences) | 一意な番号の生成器(欠番がないことは保証しない) | — | — |
| [User-defined function (UDF)](https://docs.snowflake.com/en/developer-guide/udf/udf-overview) | SQL、Python、Java、JavaScript、Scala で書き、クエリ内で使う関数 | [User-defined functions](https://docs.aws.amazon.com/redshift/latest/dg/user-defined-functions.html) | [User-defined functions](https://docs.cloud.google.com/bigquery/docs/user-defined-functions) |
| [Stored procedure](https://docs.snowflake.com/en/developer-guide/stored-procedure/stored-procedures-overview) | `CALL` で呼び出す手続き。所有者権限または呼び出し元権限で実行する | [Stored procedures](https://docs.aws.amazon.com/redshift/latest/dg/stored-procedure-overview.html) | [Stored procedures](https://docs.cloud.google.com/bigquery/docs/procedures) |
| [Snowflake Scripting](https://docs.snowflake.com/en/developer-guide/snowflake-scripting/index) | 変数、分岐、ループ、例外処理を書ける Snowflake SQL の手続き拡張 | [Redshift stored procedures](https://docs.aws.amazon.com/redshift/latest/dg/stored-procedure-overview.html)(部分的) | [Procedural language](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/procedural-language) |

## データ取り込みとパイプライン

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Stage](https://docs.snowflake.com/en/sql-reference/sql/create-stage) | ロード/アンロード用ファイルの置き場。内部(Snowflake 内)か外部(自分のバケット)。開発/本番の「ステージ」ではない | [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html)(部分的) | [Cloud Storage buckets](https://docs.cloud.google.com/storage/docs/buckets)(部分的) |
| [File format](https://docs.snowflake.com/en/sql-reference/sql/create-file-format) | ファイルの解析方法を定義して再利用する | — | — |
| [`PUT` / `GET`](https://docs.snowflake.com/en/sql-reference/sql/put) | 内部ステージへのアップロード/ダウンロードを行うクライアントコマンド | [`aws s3 cp`](https://docs.aws.amazon.com/cli/latest/userguide/cli-services-s3-commands.html)(部分的) | [`gcloud storage cp`](https://docs.cloud.google.com/sdk/gcloud/reference/storage/cp)(部分的) |
| [`COPY INTO`](https://docs.snowflake.com/en/sql-reference/sql/copy-into-table) | ステージからテーブルへの一括ロード(逆方向のアンロードも)。自分のウェアハウスで実行 | [`COPY`](https://docs.aws.amazon.com/redshift/latest/dg/r_COPY.html) | [`LOAD DATA`](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/load-statements) |
| [Snowpipe](https://docs.snowflake.com/en/user-guide/data-load-snowpipe-intro) | ステージに届いたファイルをすぐに読み込むサーバーレス機能 | [Auto-copy (COPY JOB)](https://docs.aws.amazon.com/redshift/latest/dg/loading-data-copy-job.html) | [Data Transfer Service](https://docs.cloud.google.com/bigquery/docs/dts-introduction)(部分的) |
| [Snowpipe Streaming](https://docs.snowflake.com/en/user-guide/snowpipe-streaming/data-load-snowpipe-streaming-overview) | ファイルを介さず行を直接テーブルに書き込む SDK/API | [Streaming ingestion](https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-streaming-ingestion.html)(部分的) | [Storage Write API](https://docs.cloud.google.com/bigquery/docs/write-api-grpc) |
| [Stream](https://docs.snowflake.com/en/user-guide/streams-intro) | テーブルの変更追跡カーソル。前回消費以降の変更行を返す。メッセージストリームではない | [AWS DMS change data capture](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Task.CDC.html)(部分的) | [Change history](https://docs.cloud.google.com/bigquery/docs/change-history)(部分的) |
| [Task](https://docs.snowflake.com/en/user-guide/tasks-intro) | スケジュールまたはトリガーで実行する SQL/プロシージャ。作成直後は停止状態 | [Scheduled queries](https://docs.aws.amazon.com/redshift/latest/mgmt/query-editor-v2-schedule-query.html)(部分的) | [Scheduled queries](https://docs.cloud.google.com/bigquery/docs/scheduling-queries) |
| [Task graph](https://docs.snowflake.com/en/user-guide/tasks-graphs) | タスクを DAG としてつなげたもの | [AWS Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html)(部分的) | [Managed Airflow](https://docs.cloud.google.com/composer/docs/composer-3/composer-overview)(部分的) |
| [Openflow](https://docs.snowflake.com/en/user-guide/data-integration/openflow/about) | Apache NiFi ベースのマネージドデータ統合サービス | [AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html)(部分的) | [Dataflow](https://docs.cloud.google.com/dataflow/docs/overview)(部分的) |
| [Kafka connector](https://docs.snowflake.com/en/user-guide/kafka-connector) | Kafka のトピックをテーブルに取り込む Kafka Connect プラグイン | [MSK Connect](https://docs.aws.amazon.com/msk/latest/developerguide/msk-connect.html)(部分的) | — |
| [Directory table](https://docs.snowflake.com/en/user-guide/data-load-dirtables) | ステージ内のファイル一覧を問い合わせる仕組み。非構造化データ向け | — | [Object tables](https://docs.cloud.google.com/bigquery/docs/object-table-introduction) |
| [Storage integration](https://docs.snowflake.com/en/sql-reference/sql/create-storage-integration) | 鍵を保存せず、クラウドの ID でバケットにアクセスする設定 | [IAM role (cross-account trust)](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)(部分的) | [Service account](https://docs.cloud.google.com/iam/docs/service-account-overview)(部分的) |
| [Snowpark](https://docs.snowflake.com/en/developer-guide/snowpark/index) | Snowflake 内で実行する DataFrame と関数のライブラリ(Python、Java、Scala) | [Spark on AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html)(部分的) | [BigQuery DataFrames](https://docs.cloud.google.com/bigquery/docs/bigquery-dataframes-introduction)(部分的) |
| [dbt Projects on Snowflake](https://docs.snowflake.com/en/user-guide/data-engineering/dbt-projects-on-snowflake) | dbt プロジェクトを Snowflake のオブジェクトとして配置・実行する | — | [Dataform](https://docs.cloud.google.com/dataform/docs/overview)(部分的) |

## ID、アクセス制御、ネットワーク

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Role (RBAC)](https://docs.snowflake.com/en/user-guide/security-access-control-overview) | 権限を持ちオブジェクトを所有する。ユーザーや他のロールに付与し、セッションはプライマリロールで動く。ユーザーへの直接付与も可能だが基本はロール。AWS のロール引き受けと違い、一時認証情報は発行されない | [Redshift RBAC roles](https://docs.aws.amazon.com/redshift/latest/dg/t_Roles.html)(部分的) | [IAM roles](https://docs.cloud.google.com/iam/docs/roles-overview)(部分的) |
| [System-defined roles](https://docs.snowflake.com/en/user-guide/security-access-control-considerations) | `ACCOUNTADMIN`、`SECURITYADMIN`、`SYSADMIN`、`USERADMIN`、`PUBLIC` などの組み込みロール | [Root user and admin policies](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_root-user.html)(部分的) | [Basic roles](https://docs.cloud.google.com/iam/docs/roles-overview)(部分的) |
| [Database role](https://docs.snowflake.com/en/sql-reference/sql/create-database-role) | 1 つのデータベースに閉じたロール。シェアに含められる | — | — |
| [Secondary roles](https://docs.snowflake.com/en/sql-reference/sql/use-secondary-roles) | プライマリロールに加えて権限が有効になる付与済みロール。既定ではすべて | — | — |
| [Ownership and future grants](https://docs.snowflake.com/en/sql-reference/sql/grant-privilege) | 各オブジェクトには所有ロールが 1 つある。future grants は後から作るオブジェクトにも権限を適用する | — | — |
| [Managed access schema](https://docs.snowflake.com/en/user-guide/security-access-control-configure) | オブジェクトへの権限付与を、スキーマ所有者か `MANAGE GRANTS` を持つロールに限るスキーマ | — | — |
| [Service user](https://docs.snowflake.com/en/user-guide/admin-user-management) | プログラム用の `SERVICE` タイプのユーザー。パスワードでサインインできない | [IAM role for workloads](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)(部分的) | [Service account](https://docs.cloud.google.com/iam/docs/service-account-overview) |
| [Key-pair authentication](https://docs.snowflake.com/en/user-guide/key-pair-auth) | RSA 鍵でサインイン。公開鍵をユーザーに登録する | [IAM access keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html)(部分的) | [Service account keys](https://docs.cloud.google.com/iam/docs/service-account-creds)(部分的) |
| [Programmatic access token (PAT)](https://docs.snowflake.com/en/user-guide/programmatic-access-tokens) | API やツール向けの有効期限付きトークン。ロールを限定できる | — | — |
| [Workload identity federation](https://docs.snowflake.com/en/user-guide/workload-identity-federation) | ワークロードがクラウドや OIDC の ID でサインインする。秘密情報を保存しない | [Identity providers and federation](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers.html) | [Workload Identity Federation](https://docs.cloud.google.com/iam/docs/workload-identity-federation) |
| [Multi-factor authentication (MFA)](https://docs.snowflake.com/en/user-guide/security-mfa) | 人のパスワードサインインに使う追加要素 | [IAM MFA](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_mfa.html) | [MFA requirement](https://docs.cloud.google.com/docs/authentication/mfa-requirement) |
| [Federated authentication (SSO)](https://docs.snowflake.com/en/user-guide/admin-security-fed-auth-overview) | 自社の ID プロバイダー経由でサインインする | [IAM Identity Center](https://docs.aws.amazon.com/singlesignon/latest/userguide/what-is.html) | [Workforce Identity Federation](https://docs.cloud.google.com/iam/docs/workforce-identity-federation) |
| [Network policy / network rule](https://docs.snowflake.com/en/user-guide/network-policies) | 接続を許可/拒否する一覧。アカウント、ユーザー、統合の単位で設定 | [Security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)(部分的) | [VPC Service Controls](https://docs.cloud.google.com/vpc-service-controls/docs/overview)(部分的) |
| [Authentication policy](https://docs.snowflake.com/en/user-guide/authentication-policies) | 許可するサインイン方式とクライアント、MFA 登録を定める | — | — |
| [Session policy](https://docs.snowflake.com/en/user-guide/session-policies) | アイドルタイムアウトなどのセッション制御 | — | — |
| [Secret](https://docs.snowflake.com/en/sql-reference/sql/create-secret) | コードや統合が使う認証情報を保管するオブジェクト | [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) | [Secret Manager](https://docs.cloud.google.com/secret-manager/docs/overview) |
| [External access integration](https://docs.snowflake.com/en/developer-guide/external-network-access/external-network-access-overview) | Snowflake 内のコードから指定した外部エンドポイントへの通信を許可する | — | — |
| [External function / API integration](https://docs.snowflake.com/en/sql-reference/external-functions-introduction) | クラウドの API ゲートウェイ経由で外部サービスを呼ぶ SQL 関数 | [Lambda UDFs](https://docs.aws.amazon.com/redshift/latest/dg/udf-creating-a-lambda-sql-udf.html) | [Remote functions](https://docs.cloud.google.com/bigquery/docs/remote-functions) |
| [Private connectivity (PrivateLink)](https://docs.snowflake.com/en/user-guide/admin-security-privatelink) | クラウドのプライベートネットワーク経由で接続する(Business Critical) | [AWS PrivateLink](https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html) | [Private Service Connect](https://docs.cloud.google.com/vpc/docs/private-service-connect) |
| [Tri-Secret Secure](https://docs.snowflake.com/en/user-guide/security-encryption-tss) | 自社の KMS 鍵と Snowflake の鍵を組み合わせる(Business Critical) | [KMS customer managed keys](https://docs.aws.amazon.com/kms/latest/developerguide/concepts.html)(部分的) | [CMEK](https://docs.cloud.google.com/kms/docs/cmek)(部分的) |

## ガバナンスと監査

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Snowflake Horizon Catalog](https://docs.snowflake.com/en/user-guide/snowflake-horizon) | 検索、ガバナンス、セキュリティ、共有の組み込み機能の総称 | [SageMaker Catalog](https://docs.aws.amazon.com/sagemaker-unified-studio/latest/userguide/working-with-business-catalog.html)(部分的) | [Knowledge Catalog](https://docs.cloud.google.com/knowledge-catalog/docs/introduction)(部分的) |
| [Object tag](https://docs.snowflake.com/en/user-guide/object-tagging/introduction) | オブジェクトや列に付けるキーと値。階層を下って継承される | [LF-Tags](https://docs.aws.amazon.com/lake-formation/latest/dg/tag-based-access-control.html)(部分的) | [Tags](https://docs.cloud.google.com/bigquery/docs/tags)(部分的) |
| [Masking policy](https://docs.snowflake.com/en/user-guide/security-column-ddm-intro) | 問い合わせる人に応じて、列の値を実行時に置き換える関数 | [Dynamic data masking](https://docs.aws.amazon.com/redshift/latest/dg/t_ddm.html) | [Data masking](https://docs.cloud.google.com/bigquery/docs/column-data-masking-intro) |
| [Tag-based masking](https://docs.snowflake.com/en/user-guide/tag-based-masking-policies) | タグにマスキングポリシーを付け、列にタグを付けるだけで保護する | [LF-Tag access control](https://docs.aws.amazon.com/lake-formation/latest/dg/tag-based-access-control.html)(部分的) | [Policy tags](https://docs.cloud.google.com/bigquery/docs/column-level-security-intro) |
| [Row access policy](https://docs.snowflake.com/en/user-guide/security-row-intro) | クエリに見える行を絞る真偽値の関数 | [Row-level security](https://docs.aws.amazon.com/redshift/latest/dg/t_rls.html) | [Row-level security](https://docs.cloud.google.com/bigquery/docs/row-level-security-intro) |
| [Projection policy](https://docs.snowflake.com/en/user-guide/projection-policies) | 列を結合や絞り込みには使えるが、SELECT はできないようにする | [Clean Rooms analysis rules](https://docs.aws.amazon.com/clean-rooms/latest/userguide/analysis-rules.html)(部分的) | [Analysis rules](https://docs.cloud.google.com/bigquery/docs/analysis-rules)(部分的) |
| [Aggregation policy](https://docs.snowflake.com/en/user-guide/aggregation-policies) | 最小件数以上に集約したクエリだけを許可する | [Clean Rooms analysis rules](https://docs.aws.amazon.com/clean-rooms/latest/userguide/analysis-rules.html)(部分的) | [Analysis rules](https://docs.cloud.google.com/bigquery/docs/analysis-rules) |
| [Join policy](https://docs.snowflake.com/en/user-guide/join-policies) | 許可した列で結合するクエリであることを必須にする | [Clean Rooms analysis rules](https://docs.aws.amazon.com/clean-rooms/latest/userguide/analysis-rules.html)(部分的) | [Analysis rules](https://docs.cloud.google.com/bigquery/docs/analysis-rules)(部分的) |
| [Sensitive data classification](https://docs.snowflake.com/en/user-guide/classify-intro) | 機密と思われる列を検出し、タグを提案・適用する | [Amazon Macie (scans S3)](https://docs.aws.amazon.com/macie/latest/user/what-is-macie.html)(部分的) | [Sensitive Data Protection](https://docs.cloud.google.com/sensitive-data-protection/docs/sensitive-data-protection-overview) |
| [Access History](https://docs.snowflake.com/en/user-guide/access-history) | 各クエリが読み書きしたオブジェクトと列の記録(Enterprise) | [AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html)(部分的) | [BigQuery audit logs](https://docs.cloud.google.com/bigquery/docs/reference/auditlogs)(部分的) |
| [Account Usage](https://docs.snowflake.com/en/sql-reference/account-usage) | `SNOWFLAKE` データベースのアカウント全体の履歴ビュー。遅延があり長期保持 | [System tables and views](https://docs.aws.amazon.com/redshift/latest/dg/cm_chap_system-tables.html)(部分的) | [INFORMATION_SCHEMA](https://docs.cloud.google.com/bigquery/docs/information-schema-intro)(部分的) |
| [Information Schema](https://docs.snowflake.com/en/sql-reference/info-schema) | データベースごとのメタデータビューとテーブル関数。最新だが履歴は短い | [System tables and views](https://docs.aws.amazon.com/redshift/latest/dg/cm_chap_system-tables.html)(部分的) | [INFORMATION_SCHEMA](https://docs.cloud.google.com/bigquery/docs/information-schema-intro) |
| [Lineage](https://docs.snowflake.com/en/user-guide/ui-snowsight-lineage) | データの由来と流れ先を示すグラフ | [DataZone data lineage](https://docs.aws.amazon.com/datazone/latest/userguide/datazone-data-lineage.html)(部分的) | [Data lineage](https://docs.cloud.google.com/knowledge-catalog/docs/about-data-lineage) |
| [Data metric function (DMF)](https://docs.snowflake.com/en/user-guide/data-quality-intro) | テーブルのデータ品質を定期的に測定する | [AWS Glue Data Quality](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html) | [Data quality scans](https://docs.cloud.google.com/knowledge-catalog/docs/auto-data-quality-overview) |
| [Trust Center](https://docs.snowflake.com/en/user-guide/trust-center/overview) | アカウントのセキュリティリスクを点検し、対処を提案する | [AWS Security Hub CSPM](https://docs.aws.amazon.com/securityhub/latest/userguide/what-is-securityhub.html)(部分的) | [Security Command Center](https://docs.cloud.google.com/security-command-center/docs/security-command-center-overview)(部分的) |

## データ共有と事業継続

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Secure Data Sharing](https://docs.snowflake.com/en/user-guide/data-sharing-intro) | 別のアカウントが、コピーなしで最新データを問い合わせる | [Redshift data sharing](https://docs.aws.amazon.com/redshift/latest/dg/datashare-overview.html) | [BigQuery sharing](https://docs.cloud.google.com/bigquery/docs/analytics-hub-introduction) |
| [Share (provider and consumer)](https://docs.snowflake.com/en/user-guide/data-sharing-provider) | 共有する対象と相手アカウントを持つオブジェクト。利用者はそこから読み取り専用データベースを作る | [Datashare](https://docs.aws.amazon.com/redshift/latest/dg/datashare-overview.html) | [Linked dataset](https://docs.cloud.google.com/bigquery/docs/analytics-hub-introduction)(部分的) |
| [Reader account](https://docs.snowflake.com/en/user-guide/data-sharing-reader-create) | Snowflake を持たない利用者向けに、提供者が作成し費用を負担するアカウント | — | — |
| [Listing](https://docs.snowflake.com/en/collaboration/collaboration-listings-about) | 説明や条件を付けて共有を公開する単位。非公開/公開、リージョン間も可 | [AWS Data Exchange](https://docs.aws.amazon.com/data-exchange/latest/userguide/what-is.html)(部分的) | [BigQuery sharing listings](https://docs.cloud.google.com/bigquery/docs/analytics-hub-introduction) |
| [Snowflake Marketplace](https://docs.snowflake.com/en/collaboration/collaboration-marketplace-about) | 公開リスティングのカタログ | [AWS Data Exchange](https://docs.aws.amazon.com/data-exchange/latest/userguide/what-is.html)(部分的) | [Google Cloud Marketplace](https://docs.cloud.google.com/marketplace/docs)(部分的) |
| [Data clean room](https://docs.snowflake.com/en/user-guide/cleanrooms/overview) | 互いの行を見せずに、ルールの下で突合分析する仕組み | [AWS Clean Rooms](https://docs.aws.amazon.com/clean-rooms/latest/userguide/what-is.html) | [Data clean rooms](https://docs.cloud.google.com/bigquery/docs/data-clean-rooms) |
| [Replication and failover groups](https://docs.snowflake.com/en/user-guide/account-replication-intro) | データベースやアカウントオブジェクトを別アカウント/リージョンに複製し、切り替える | [Cross-Region snapshot copy](https://docs.aws.amazon.com/redshift/latest/mgmt/cross-region-snapshot-copy.html)(部分的) | [Managed disaster recovery](https://docs.cloud.google.com/bigquery/docs/managed-disaster-recovery)(部分的) |
| [Native App](https://docs.snowflake.com/en/developer-guide/native-apps/native-apps-about) | データとコードをまとめ、利用者のアカウントにインストールするアプリ | — | — |

## AI、ML、アプリケーション

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Cortex AI Functions](https://docs.snowflake.com/en/user-guide/snowflake-cortex/aisql) | SQL から呼ぶ LLM 関数(分類、抽出、要約など) | [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html)(部分的) | [BigQuery generative AI](https://docs.cloud.google.com/bigquery/docs/generative-ai-overview) |
| [Cortex Search](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search/cortex-search-overview) | テキストに対するマネージドのハイブリッド(キーワード+ベクトル)検索。RAG 向け | [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)(部分的) | [Agent Search](https://docs.cloud.google.com/generative-ai-app-builder/docs)(部分的) |
| [Cortex Analyst](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst) | セマンティックモデルを手がかりに、自然言語の質問を SQL にする | [Redshift generative SQL](https://docs.aws.amazon.com/redshift/latest/mgmt/query-editor-v2-generative-ai.html)(部分的) | [Conversational Analytics](https://docs.cloud.google.com/gemini/data-agents/conversational-analytics-api/overview)(部分的) |
| [Cortex Agents](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents) | Analyst や Search などのツールを計画的に呼び出すエージェント | [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)(部分的) | [Agent Runtime](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/runtime)(部分的) |
| [Semantic view](https://docs.snowflake.com/en/user-guide/views-semantic/overview) | テーブルに業務上の名称、指標、関係を定義する | — | [LookML](https://docs.cloud.google.com/looker/docs/what-is-lookml)(部分的) |
| [CoCo](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code) | Snowflake のコーディングエージェント。旧 Cortex Code | [Kiro](https://kiro.dev/docs/)(部分的) | [Antigravity](https://antigravity.google/docs/getting-started)(部分的) |
| [CoWork](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-cowork) | 業務ユーザーがエージェントにデータを質問するチャットアプリ。旧 Snowflake Intelligence | [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)(部分的) | [Gemini Enterprise](https://docs.cloud.google.com/gemini/enterprise/docs)(部分的) |
| [Snowflake ML](https://docs.snowflake.com/en/developer-guide/snowflake-ml/overview) | データの近くでモデルを学習、登録、提供する | [Amazon SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html) | [Agent Platform ML](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning) |
| [Model registry](https://docs.snowflake.com/en/developer-guide/snowflake-ml/model-registry/overview) | バージョン管理したモデルをスキーマオブジェクトとして保存する | [SageMaker Model Registry](https://docs.aws.amazon.com/sagemaker/latest/dg/model-registry.html) | [Model Registry](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/model-registry/introduction) |
| [Feature store](https://docs.snowflake.com/en/developer-guide/snowflake-ml/feature-store/overview) | 再利用する ML 特徴量の管理 | [SageMaker Feature Store](https://docs.aws.amazon.com/sagemaker/latest/dg/feature-store.html) | [Feature Store](https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/featurestore/latest/overview) |
| [Notebooks in Workspaces](https://docs.snowflake.com/en/user-guide/ui-snowsight/notebooks-in-workspaces/notebooks-in-workspaces-overview) | Snowsight の SQL/Python ノートブック。Legacy Notebooks の後継 | [SageMaker notebooks](https://docs.aws.amazon.com/sagemaker/latest/dg/nbi.html)(部分的) | [BigQuery notebooks](https://docs.cloud.google.com/bigquery/docs/create-notebooks)(部分的) |
| [Streamlit in Snowflake](https://docs.snowflake.com/en/developer-guide/streamlit/about-streamlit) | Snowflake のアクセス制御の下で動く Python の Web アプリ | — | [Cloud Run](https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run)(部分的) |
| [Snowpark Container Services](https://docs.snowflake.com/en/developer-guide/snowpark-container-services/overview) | 自分のコンテナを Snowflake 内で実行する | [Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html)(部分的) | [Cloud Run](https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run)(部分的) |
| [Compute pool](https://docs.snowflake.com/en/developer-guide/snowpark-container-services/working-with-compute-pool) | コンテナサービスや一部の ML が動くノード群 | [ECS clusters and capacity providers](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/clusters.html)(部分的) | [GKE node pools](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/node-pools)(部分的) |
| [Git repository integration](https://docs.snowflake.com/en/developer-guide/git/git-overview) | リモート Git リポジトリを Snowflake から参照する | — | — |

## 監視とコスト

| 用語 | 意味 | AWS | Google Cloud |
|---|---|---|---|
| [Query History](https://docs.snowflake.com/en/user-guide/ui-snowsight-activity) | 実行クエリの記録(時間、スキャン量など) | [System tables and views](https://docs.aws.amazon.com/redshift/latest/dg/cm_chap_system-tables.html)(部分的) | [INFORMATION_SCHEMA jobs](https://docs.cloud.google.com/bigquery/docs/information-schema-jobs)(部分的) |
| [Query Profile](https://docs.snowflake.com/en/user-guide/ui-snowsight-activity) | 1 つのクエリの実行内容を演算子単位で表示する | [Query plan](https://docs.aws.amazon.com/redshift/latest/dg/c-the-query-plan.html) | [Query plan and timeline](https://docs.cloud.google.com/bigquery/docs/query-plan-explanation) |
| [Event table](https://docs.snowflake.com/en/developer-guide/logging-tracing/event-table-setting-up) | コードのログ、トレース、メトリクスを集めるテーブル | [CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/WhatIsCloudWatchLogs.html)(部分的) | [Cloud Logging](https://docs.cloud.google.com/logging/docs/overview)(部分的) |
| [Alert](https://docs.snowflake.com/en/user-guide/alerts) | 条件を定期的に確認し、真ならアクションを実行する | [CloudWatch alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Alarms.html)(部分的) | [Alerting policies](https://docs.cloud.google.com/monitoring/alerts)(部分的) |
| [Notification integration](https://docs.snowflake.com/en/user-guide/notifications/about-notifications) | メール、Webhook、クラウドのキューに通知する | [Amazon SNS](https://docs.aws.amazon.com/sns/latest/dg/welcome.html)(部分的) | [Pub/Sub](https://docs.cloud.google.com/pubsub/docs/overview)(部分的) |
| [Query tag and cost attribution](https://docs.snowflake.com/en/user-guide/cost-attributing) | セッションのラベルやオブジェクトのタグでコストを配分する | [Cost allocation tags](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html)(部分的) | [Labels](https://docs.cloud.google.com/bigquery/docs/labels-intro)(部分的) |

## 最近の名称変更

検索結果や古い記事には旧名称が残っています。

| 名称 | 変更内容 | 出典 |
|---|---|---|
| Cortex Code → CoCo | Snowflake のコーディングエージェントの改称 | [ドキュメント](https://docs.snowflake.com/en/user-guide/cortex-code/cortex-code) |
| Snowflake Intelligence → CoWork | Snowflake のチャットアプリの改称 | [ドキュメント](https://docs.snowflake.com/en/user-guide/snowflake-cortex/snowflake-cowork) |
| Snowflake Notebooks → Legacy Notebooks | Notebooks in Workspaces に置き換え | [ドキュメント](https://docs.snowflake.com/en/user-guide/ui-snowsight/notebooks) |
| Snowflake Open Catalog | 新規受付終了。Horizon Catalog を利用 | [ドキュメント](https://docs.snowflake.com/en/user-guide/opencatalog/overview) |
| Amazon SageMaker → SageMaker AI | ML サービスが改称。「Amazon SageMaker」はより広い基盤の名称に | [ドキュメント](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html) |
| Amazon QuickSight → AWS Quick / Quick Sight | ドキュメントは AWS Quick 配下に移行。BI 機能は Quick Sight | [ドキュメント](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) |
| Amazon Q Developer → Kiro | IDE プラグインは 2027 年 4 月 30 日にサポート終了 | [ドキュメント](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/what-is.html) |
| Dataplex Universal Catalog → Knowledge Catalog | 2026 年 4 月 10 日 | [ドキュメント](https://docs.cloud.google.com/knowledge-catalog/docs/introduction) |
| BigLake → Lakehouse | 2026 年 4 月 20 日。BigLake metastore は Lakehouse runtime catalog に | [ドキュメント](https://docs.cloud.google.com/lakehouse/docs/about-lakehouse-runtime-catalog) |
| Analytics Hub → BigQuery sharing | 改称 | [ドキュメント](https://docs.cloud.google.com/bigquery/docs/analytics-hub-introduction) |
| Vertex AI → Gemini Enterprise Agent Platform | Vertex AI の発展形と説明されている | [ドキュメント](https://docs.cloud.google.com/gemini-enterprise-agent-platform/overview) |
| Vertex AI Search → Agent Search | 改称作業中 | [ドキュメント](https://docs.cloud.google.com/generative-ai-app-builder/docs) |
| Cloud Composer → Managed Service for Apache Airflow | 改称 | [ドキュメント](https://docs.cloud.google.com/composer/docs/composer-3/composer-overview) |
| Gemini Code Assist → Antigravity | 2026 年 10 月 9 日以降、新規サブスクリプションは購入不可 | [ドキュメント](https://docs.cloud.google.com/gemini/docs/codeassist/release-notes) |
