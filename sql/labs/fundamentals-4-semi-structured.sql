-- Guide 03b, lab 4: query JSON without defining its columns first.
USE ROLE TF_ADMIN;
USE WAREHOUSE TRANSFORM_WH;
CREATE DATABASE IF NOT EXISTS HANBIT_LAB;
CREATE SCHEMA IF NOT EXISTS HANBIT_LAB.DEMO;
USE SCHEMA HANBIT_LAB.DEMO;
CREATE OR REPLACE TABLE CLAIM_EVENTS (EVENT VARIANT);
INSERT INTO CLAIM_EVENTS
SELECT PARSE_JSON(COLUMN1) FROM VALUES
  ('{"claim_id": "CL1", "history": [{"status": "filed", "at": "2026-01-02"}, {"status": "paid", "at": "2026-01-09"}]}'),
  ('{"claim_id": "CL2", "channel": "mobile", "history": [{"status": "filed", "at": "2026-01-03"}]}');

-- Path with ':', cast with '::'. A missing key is NULL, not an error. Keys are case-sensitive.
SELECT EVENT:claim_id::STRING AS CLAIM_ID, EVENT:channel::STRING AS CHANNEL, EVENT:Channel::STRING AS WRONG_CASE
FROM CLAIM_EVENTS ORDER BY CLAIM_ID;

-- FLATTEN: one row per element of the array.
SELECT EVENT:claim_id::STRING AS CLAIM_ID, H.VALUE:status::STRING AS STATUS, H.VALUE:at::DATE AS CHANGED_ON
FROM CLAIM_EVENTS, LATERAL FLATTEN(INPUT => EVENT:history) AS H
ORDER BY CLAIM_ID, CHANGED_ON;
