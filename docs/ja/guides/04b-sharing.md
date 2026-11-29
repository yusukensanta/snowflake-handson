# 04b · データ共有: アカウントとユーザーを切り替えてポリシーを検証する(任意)

<!-- nav:top -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [04 ガバナンス](04-governance.md) · [06 BI と AI](06-bi-and-ai.md) →
<!-- /nav:top -->

**English:** [../../guides/04b-sharing.md](../../guides/04b-sharing.md)

**前提:** ガイド 02(ペルソナロールと `TF_ADMIN`)、`handson_admin` と `handson_tf` の接続、`PRIVATE_KEY_PASSPHRASE` の export。ガイド 04 のマトリクスをユーザー別に実行するには、ガイド 04 も必要です。

> **状態:** スクリプトと SQL は、偽の接続を使うテストで確認し、公式ドキュメントに基づいて書いています。このラボは実アカウントでの通し実行は**していません**。手順と挙動が違う場合はアカウント側の挙動を正とし、報告してください。

## 作るもの
| 場所 | オブジェクト | 目的 |
|---|---|---|
| 自分のアカウント | `HANBIT_SHARE` データベース(合成の保険金請求 9 行) | 独立したデータベース。共有がパイプラインに影響しない |
| 自分のアカウント | データベースロール `SEOUL_READER`、`BUSAN_READER`、`PII_READER` | 共有と一緒に相手側へ渡る識別子 |
| 自分のアカウント | `RAP_SHARE` + 対応表 `REGION_ACCESS`、`MASK_NAME`、`MASK_AMOUNT_OPEN` | 行と列の制御。1 つは意図的に誤って書いている |
| 自分のアカウント | シェア `HANBIT_CLAIMS_SHARE` | 読み取り専用で常に最新の参照。データはコピーされない |
| 自分のアカウント | ペルソナごとのサービスユーザー `HANBIT_<ROLE>` | `USE ROLE` ではなく、ペルソナ*として*サインインする |
| リーダーアカウント `HANBIT_READER` | データベース `HANBIT_SHARED`、`READER_WH`、上限 1 クレジットのリソースモニター | 利用者側 |
| リーダーアカウント | ユーザー `HANBIT_R_SEOUL`、`HANBIT_R_BUSAN`、`HANBIT_R_PII` | 権限の異なる 3 人の利用者 |

[リーダーアカウント](https://docs.snowflake.com/en/user-guide/data-sharing-reader-create)は、Snowflake アカウントを持たない利用者のために提供者が作るアカウントです。同じ組織・リージョンに作られ、提供者が管理し、**コンピュート費用は提供者が支払います**。トライアルアカウントは[特定の利用者への共有はできますが、Marketplace には公開できません](https://docs.snowflake.com/en/collaboration/provider-becoming)。ダイレクトシェアは同じリージョンのアカウントにのみ届きます。

## 手順
```bash
read -rs PRIVATE_KEY_PASSPHRASE && export PRIVATE_KEY_PASSPHRASE   # パスフレーズを入力して Enter
scripts/sharing-lab setup                   # プレビュー
scripts/sharing-lab setup --execute         # 新しいリーダーアカウントは使えるまで数分かかることがあり、スクリプトが待つ
```
待機中に停止した場合は、同じコマンドをもう一度実行すると再開します。処理の順序:

1. `ACCOUNTADMIN`(権限が必要な唯一の部分)で、`CREATE SHARE` と `MANAGE SHARE TARGET` を `TF_ADMIN` に付与します。
2. [sql/sharing/provider.sql](../../../sql/sharing/provider.sql) を `TF_ADMIN` で実行します。これがラボの本体なので読んでください。
3. このアカウントに、鍵を 1 本ずつ持つペルソナユーザーを作ります。
4. リーダーアカウントを作ります(`ACCOUNTADMIN`)。生成した管理者パスワードは鍵の登録に一度だけ使い、表示しません。登録が終わるまでは、再開できるように `connections.toml` と同じ場所の本人だけが読めるファイルに保持します。
5. シェアにリーダーアカウントを追加し、相手側でマウントして [sql/sharing/reader.sql](../../../sql/sharing/reader.sql) を実行し、利用者ユーザーを 3 人作ります。

機密情報はリポジトリに入りません。アカウント識別子は実行時に取得し、鍵と接続設定は `~/.snowflake` の下に書き込みます。

## アカウントとユーザーを切り替える
各ユーザーには、名前を小文字にした同名の接続があります。切り替えは `-c` の指定だけです。
```bash
snow connection list                                      # handson_*(普段の接続)と hanbit_*(ラボ)
snow sql -c hanbit_r_seoul -q "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()"
snow sql -c hanbit_r_seoul -q "SELECT * FROM HANBIT_SHARED.CLAIMS.CLAIMS ORDER BY CLAIM_ID"
snow sql -c hanbit_r_busan -q "SELECT * FROM HANBIT_SHARED.CLAIMS.CLAIMS ORDER BY CLAIM_ID"
snow sql -c hanbit_r_pii -q "SELECT * FROM HANBIT_SHARED.CLAIMS.CLAIMS ORDER BY CLAIM_ID"
snow sql -c hanbit_marketing_analyst -q "SELECT * FROM HANBIT_SHARE.CLAIMS.CLAIMS ORDER BY CLAIM_ID"   # 自分のアカウント
snow sql -c handson_admin -q "SHOW MANAGED ACCOUNTS"      # リーダーアカウントは SHOW ACCOUNTS には表示されない
```
先に結果を予想してから比べてください:

| 接続 | アカウント | 行 | `CUSTOMER_NAME` | `PAID_AMOUNT` |
|---|---|---|---|---|
| `hanbit_marketing_analyst` | 自分 | Seoul 4 行 | マスク | `NULL` |
| `hanbit_r_seoul` | リーダー | Seoul 4 行 | マスク | **見える** |
| `hanbit_r_busan` | リーダー | Busan 3 行 | マスク | **見える** |
| `hanbit_r_pii` | リーダー | Seoul 4 行 | 見える | 見える |

Incheon の 2 行は誰にも見えません。対応するデータベースロールがないためです。これらのサービスユーザーは鍵でのみサインインするため、Snowsight は使えません。

## まとめて確認する
```bash
scripts/access-matrix --matrix sql/matrix/share-matrix.yaml   # 両アカウント。ユーザーごとに 1 回サインイン
scripts/access-matrix --per-user                              # ガイド 04 のマトリクスを、各ペルソナのユーザーで実行
```
2 つ目のコマンドはガイド 04 の実行方法と異なります。ガイド 04 では自分のユーザーが `USE ROLE` で切り替えますが、ここではペルソナごとに、そのロールしか持たないユーザーがあります。

## 要点: フェイルオープンになるポリシー
金額の列を見てください。`MASK_AMOUNT_OPEN` は「ロールが `MARKETING_ANALYST` なら隠し、それ以外は見せる」と書かれています。自分のアカウントでは期待どおり動きます。利用者側のアカウントでは、[共有オブジェクトに対して `IS_ROLE_IN_SESSION` と `CURRENT_ROLE` は `NULL` を返す](https://docs.snowflake.com/en/user-guide/data-sharing-policy-protected-data)ため条件が真にならず、すべての利用者に金額が見えます。

`MASK_NAME` と `RAP_SHARE` は逆の問い(「信頼するデータベースロールか」)をするため、フェイルクローズになります。不明な呼び出し元にはマスクが返り、行も返りません。共有データのポリシーは [`IS_DATABASE_ROLE_IN_SESSION`](https://docs.snowflake.com/en/sql-reference/functions/is_database_role_in_session) を使ってこの形で書いてください。

CURATED を共有する場合は、ガイド 04 のポリシーにも同じ落とし穴があります。マスキングと行アクセスポリシーはフェイルクローズになりますが、`AGG_MIN_GROUP_5` と `PROJ_ID_JOINABLE` は特定のロールだけを制限するため、フェイルオープンになります(上記のドキュメント上の挙動からの推論で、未検証です)。

漏れをふさいでから、共有マトリクスをもう一度実行します。Seoul と Busan の利用者の金額チェック 2 件は、漏れを期待しているため**失敗**するようになります:
```bash
snow sql -c handson_tf -q "ALTER MASKING POLICY HANBIT_SHARE.POLICIES.MASK_AMOUNT_OPEN SET BODY -> CASE WHEN IS_DATABASE_ROLE_IN_SESSION('PII_READER') THEN VAL ELSE NULL END"
scripts/access-matrix --matrix sql/matrix/share-matrix.yaml
```
学習の開始状態に戻すには:
```bash
snow sql -c handson_tf -q "ALTER MASKING POLICY HANBIT_SHARE.POLICIES.MASK_AMOUNT_OPEN SET BODY -> CASE WHEN IS_ROLE_IN_SESSION('MARKETING_ANALYST') THEN NULL ELSE VAL END"
```

## 両側からアクセスを取り消す
**提供者側、権限 1 件。** 対応表の行を削除します。利用者側は何も変更しません:
```bash
snow sql -c handson_tf -q "DELETE FROM HANBIT_SHARE.POLICIES.REGION_ACCESS WHERE DB_ROLE = 'BUSAN_READER'"
snow sql -c hanbit_r_busan -q "SELECT COUNT(*) FROM HANBIT_SHARED.CLAIMS.CLAIMS"   # 期待: 0
```
**利用者側、ロール 1 つ。** 利用者側の管理者がデータベースロールを取り消します:
```bash
snow sql -c hanbit_reader_admin -q "REVOKE DATABASE ROLE HANBIT_SHARED.SEOUL_READER FROM ROLE READER_SEOUL"
snow sql -c hanbit_r_seoul -q "SELECT COUNT(*) FROM HANBIT_SHARED.CLAIMS.CLAIMS"   # 期待: 存在しないか、権限がないというエラー
```
両方を元に戻します(行、対応表、権限付与が再適用されます):
```bash
scripts/sharing-lab setup --execute
```
**提供者側、アカウント全体。** `ALTER SHARE HANBIT_CLAIMS_SHARE REMOVE ACCOUNTS = <アカウントロケーター>` で利用者はすぐに切り離されます(ロケーターは `SHOW MANAGED ACCOUNTS` で確認できます)。アカウントを再追加した後は、利用者側でデータベースを作り直す必要があります。`snow sql -c hanbit_reader_admin -q "DROP DATABASE HANBIT_SHARED"` を実行してから、セットアップのコマンドを実行してください。

## 知っておきたい制限
- リーダーアカウントでは[一部のコマンドを実行できません](https://docs.snowflake.com/en/user-guide/data-sharing-reader-create)。`INSERT`、テーブルへの `COPY INTO`、`CREATE SHARE`、マスキングポリシーや行アクセスポリシーの作成などです。保護は提供者の責任です。
- シェアには将来の権限付与(future grants)を設定できず、1 つのシェアで USAGE を付与できるデータベースは 1 つです。
- 共有テーブルは完全修飾名で参照してください。`IS_DATABASE_ROLE_IN_SESSION` は保護対象テーブルのデータベースでロールを解決し、クエリの形によっては失敗します。該当する形は関数のページに記載されています。
- 提供者は `SNOWFLAKE.READER_ACCOUNT_USAGE` でリーダーアカウントの利用状況を追えます(反映には遅れがあります)。

## 後片付け
```bash
scripts/sharing-lab cleanup               # プレビュー
scripts/sharing-lab cleanup --execute     # リーダーアカウント、シェア、HANBIT_SHARE、ペルソナユーザー、ローカルの鍵と接続設定
```
`scripts/teardown`(ガイド 09)もこれを実行します。手作業で作ったマネージドアカウントは対象外です。`SHOW MANAGED ACCOUNTS` で一覧し、[`DROP MANAGED ACCOUNT`](https://docs.snowflake.com/en/sql-reference/sql/drop-managed-account) で削除してください(元に戻せません)。

## このステップのコスト
`BI_WH` と `READER_WH` の短いクエリで 1 クレジット未満(見積もりで、実測していません)。リーダーアカウントのコンピュートは**自分の**トライアルに請求されます。ガイド 01 のアカウントリソースモニターが対象にするのは自分のウェアハウスで、リーダー側は対象外です。リーダー側の上限は専用の `READER_MONITOR`(月 1 クレジットで停止)です。理由なく引き上げず、終わったら後片付けをしてください。

## 確認

```bash
snow sql -c handson_admin -q "SHOW MANAGED ACCOUNTS"                          # HANBIT_READER
snow sql -c handson_tf -q "SHOW GRANTS TO SHARE HANBIT_CLAIMS_SHARE"          # データベースとデータベースロール 3 つ
snow sql -c hanbit_reader_admin -q "SHOW RESOURCE MONITORS"                   # READER_MONITOR、クォータ 1
scripts/access-matrix --matrix sql/matrix/share-matrix.yaml                   # FAIL の行がない(元のポリシーの場合)
```
この任意ガイドは `scripts/verify-step` の対象外です。

---
<!-- nav:bottom -->
[🏠 7日間の流れ](../../../README.ja.md#7日間の流れ) · ← [04 ガバナンス](04-governance.md) · [06 BI と AI](06-bi-and-ai.md) →
<!-- /nav:bottom -->
