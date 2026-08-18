/* ============================================================================
   HR RECRUITMENT ANALYTICS — SQL DATA CLEANING & STAGING
   Demonstrates SQL-side data quality checks and standardization
   (complements the Python cleaning pipeline; either can run standalone)
   ============================================================================ */

-- ---------------------------------------------------------------------------
-- 1. Standardize requisition status casing/spacing
-- ---------------------------------------------------------------------------
UPDATE fact_requisitions
SET status = INITCAP(TRIM(status));   -- Postgres INITCAP; use UPPER(LEFT(...)) style for MySQL/SQL Server

-- ---------------------------------------------------------------------------
-- 2. Recompute time_to_fill_days for closed requisitions
-- ---------------------------------------------------------------------------
UPDATE fact_requisitions
SET time_to_fill_days = (close_date - open_date)
WHERE close_date IS NOT NULL;

-- ---------------------------------------------------------------------------
-- 3. Standardize candidate text fields (trim, casing)
-- ---------------------------------------------------------------------------
UPDATE fact_candidates
SET candidate_name = TRIM(candidate_name),
    email          = LOWER(TRIM(email)),
    source         = INITCAP(TRIM(source));

-- ---------------------------------------------------------------------------
-- 4. Identify duplicate candidate applications (same email + same req)
--    -> keep the latest applied_date, flag the rest for removal
-- ---------------------------------------------------------------------------
WITH ranked_candidates AS (
    SELECT
        candidate_id,
        email,
        req_id,
        applied_date,
        ROW_NUMBER() OVER (
            PARTITION BY email, req_id
            ORDER BY applied_date DESC
        ) AS rn
    FROM fact_candidates
)
DELETE FROM fact_candidates
WHERE candidate_id IN (
    SELECT candidate_id FROM ranked_candidates WHERE rn > 1
);

-- ---------------------------------------------------------------------------
-- 5. Impute missing experience_years with the overall median
--    (Postgres: PERCENTILE_CONT; adapt for other engines)
-- ---------------------------------------------------------------------------
UPDATE fact_candidates
SET experience_years = (
    SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY experience_years)
    FROM fact_candidates WHERE experience_years IS NOT NULL
)
WHERE experience_years IS NULL;

-- ---------------------------------------------------------------------------
-- 6. Referential integrity checks (should return 0 rows if clean)
-- ---------------------------------------------------------------------------
-- Orphan candidates (no matching requisition)
SELECT c.candidate_id, c.req_id
FROM fact_candidates c
LEFT JOIN fact_requisitions r ON c.req_id = r.req_id
WHERE r.req_id IS NULL;

-- Orphan interviews (no matching candidate)
SELECT i.interview_id, i.candidate_id
FROM fact_interviews i
LEFT JOIN fact_candidates c ON i.candidate_id = c.candidate_id
WHERE c.candidate_id IS NULL;

-- Orphan offers (no matching candidate)
SELECT o.offer_id, o.candidate_id
FROM fact_offers o
LEFT JOIN fact_candidates c ON o.candidate_id = c.candidate_id
WHERE c.candidate_id IS NULL;

-- ---------------------------------------------------------------------------
-- 7. Data quality summary view (row counts, null counts) — quick health check
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_data_quality_summary AS
SELECT
    'fact_requisitions' AS table_name,
    COUNT(*)                                        AS total_rows,
    SUM(CASE WHEN close_date IS NULL AND status LIKE 'Closed%' THEN 1 ELSE 0 END) AS missing_close_date_flag
FROM fact_requisitions
UNION ALL
SELECT
    'fact_candidates',
    COUNT(*),
    SUM(CASE WHEN experience_years IS NULL THEN 1 ELSE 0 END)
FROM fact_candidates
UNION ALL
SELECT
    'fact_offers',
    COUNT(*),
    SUM(CASE WHEN offered_ctc_lpa IS NULL THEN 1 ELSE 0 END)
FROM fact_offers;
