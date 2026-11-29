-- Guide 03: what happens when a file is broken. Run from the repo root, after `scripts/gen-data --execute --bad`.
-- The target is a TEMPORARY table, gone when this session ends, so nothing reaches the pipeline.
USE ROLE TF_ADMIN;
USE WAREHOUSE LOAD_WH;
USE SCHEMA HANBIT_RAW.CLAIMS;
CREATE OR REPLACE TEMPORARY TABLE CLAIMS_BAD_LAB LIKE HANBIT_RAW.CLAIMS.CLAIMS;
PUT file://data/bad/claims.bad.csv.gz @~/hanbit_bad AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- 1. Dry run: report every error, load nothing.
COPY INTO CLAIMS_BAD_LAB FROM @~/hanbit_bad/ FILE_FORMAT = (FORMAT_NAME = HANBIT_RAW.CLAIMS.CSV_GZ)
  VALIDATION_MODE = RETURN_ERRORS;

-- 2. Load what can be loaded and skip the rest. The default, ABORT_STATEMENT, would load nothing at all.
COPY INTO CLAIMS_BAD_LAB FROM @~/hanbit_bad/ FILE_FORMAT = (FORMAT_NAME = HANBIT_RAW.CLAIMS.CSV_GZ)
  ON_ERROR = CONTINUE;

-- 3. Which rows were rejected by the last load of this session, and why?
SELECT LINE, COLUMN_NAME, ERROR, REJECTED_RECORD FROM TABLE(VALIDATE(CLAIMS_BAD_LAB, JOB_ID => '_last'));
SELECT COUNT(*) AS LOADED_ROWS FROM CLAIMS_BAD_LAB;

REMOVE @~/hanbit_bad/;
