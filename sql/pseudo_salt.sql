-- Secret salt for CUSTOMER_PSEUDO_ID. Run by scripts/apply-curated --execute before the Dynamic Tables, as TF_ADMIN.
-- The value is generated inside Snowflake, so it never appears in this repo, in your shell or in a query text.
-- Only TF_ADMIN (the owner) can read it: no access role covers this schema. Safe to re-run: an existing salt is kept,
-- because replacing it would change every pseudonym.
USE ROLE TF_ADMIN;
USE WAREHOUSE TRANSFORM_WH;
CREATE SCHEMA IF NOT EXISTS HANBIT_GOV.SECRETS WITH MANAGED ACCESS;
CREATE TABLE IF NOT EXISTS HANBIT_GOV.SECRETS.PSEUDO_SALT (SALT VARCHAR NOT NULL);
INSERT INTO HANBIT_GOV.SECRETS.PSEUDO_SALT (SALT)
SELECT UUID_STRING() || UUID_STRING()
FROM (SELECT COUNT(*) AS N FROM HANBIT_GOV.SECRETS.PSEUDO_SALT)
WHERE N = 0;
