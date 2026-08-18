/* ============================================================================
   HR RECRUITMENT ANALYTICS — BUSINESS ANALYSIS QUERY LIBRARY
   20 production-style queries, grouped by business question.
   Written for PostgreSQL syntax (CTEs, window functions); notes given
   where MySQL/SQL Server would differ.
   ============================================================================ */

-- ============================================================================
-- SECTION A: RECRUITMENT FUNNEL & CONVERSION
-- ============================================================================

-- A1. Overall candidate funnel with stage-to-stage conversion %
WITH funnel AS (
    SELECT current_stage, COUNT(*) AS candidates
    FROM fact_candidates
    GROUP BY current_stage
)
SELECT
    current_stage,
    candidates,
    ROUND(100.0 * candidates / SUM(candidates) OVER (), 2) AS pct_of_total
FROM funnel
ORDER BY candidates DESC;

-- A2. Applied -> Hired conversion rate by department
SELECT
    d.dept_name,
    COUNT(*) AS total_applied,
    SUM(CASE WHEN c.current_stage = 'Hired' THEN 1 ELSE 0 END) AS total_hired,
    ROUND(100.0 * SUM(CASE WHEN c.current_stage = 'Hired' THEN 1 ELSE 0 END) / COUNT(*), 2) AS hire_rate_pct
FROM fact_candidates c
JOIN fact_requisitions r ON c.req_id = r.req_id
JOIN dim_departments d   ON r.dept_id = d.dept_id
GROUP BY d.dept_name
ORDER BY hire_rate_pct DESC;

-- A3. Interview round drop-off funnel (pass rate & no-show rate per round)
SELECT
    round_name,
    COUNT(*)                                              AS scheduled,
    SUM(CASE WHEN outcome = 'Pass' THEN 1 ELSE 0 END)     AS passed,
    SUM(is_no_show)                                       AS no_shows,
    ROUND(100.0 * SUM(CASE WHEN outcome='Pass' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pass_rate_pct,
    ROUND(100.0 * SUM(is_no_show) / COUNT(*), 1)          AS no_show_rate_pct
FROM fact_interviews
GROUP BY round_name
ORDER BY
    CASE round_name
        WHEN 'HR Screening' THEN 1
        WHEN 'Technical Round 1' THEN 2
        WHEN 'Technical Round 2' THEN 3
        WHEN 'Managerial Round' THEN 4
        WHEN 'Final / HR Round' THEN 5
    END;

-- ============================================================================
-- SECTION B: TIME-TO-FILL (TAT) ANALYSIS
-- ============================================================================

-- B1. Average time-to-fill by department and level, vs. target TAT
SELECT
    d.dept_name,
    r.level,
    COUNT(*)                                   AS reqs_filled,
    ROUND(AVG(r.time_to_fill_days), 1)         AS avg_tat_days,
    ROUND(AVG(r.target_tat_days), 1)           AS target_tat_days,
    ROUND(AVG(r.time_to_fill_days) - AVG(r.target_tat_days), 1) AS tat_variance_days
FROM fact_requisitions r
JOIN dim_departments d ON r.dept_id = d.dept_id
WHERE r.status = 'Closed - Filled'
GROUP BY d.dept_name, r.level
ORDER BY tat_variance_days DESC;

-- B2. Requisitions that breached their target TAT ("aging" report)
SELECT
    req_id, job_title, level, open_date, target_tat_days,
    CURRENT_DATE - open_date AS days_open
FROM fact_requisitions
WHERE status = 'Open'
  AND (CURRENT_DATE - open_date) > target_tat_days
ORDER BY days_open DESC;

-- B3. Monthly hiring trend: requisitions opened vs. filled
SELECT
    TO_CHAR(open_date, 'YYYY-MM')                                  AS month,
    COUNT(*)                                                       AS reqs_opened,
    SUM(CASE WHEN status = 'Closed - Filled' THEN 1 ELSE 0 END)    AS reqs_filled
FROM fact_requisitions
GROUP BY TO_CHAR(open_date, 'YYYY-MM')
ORDER BY month;

-- ============================================================================
-- SECTION C: SOURCE / CHANNEL EFFECTIVENESS (Recruitment Marketing ROI)
-- ============================================================================

-- C1. Conversion rate & hire volume by sourcing channel
SELECT
    source,
    COUNT(*) AS applications,
    SUM(CASE WHEN current_stage = 'Hired' THEN 1 ELSE 0 END) AS hires,
    ROUND(100.0 * SUM(CASE WHEN current_stage='Hired' THEN 1 ELSE 0 END) / COUNT(*), 2) AS conversion_rate_pct
FROM fact_candidates
GROUP BY source
ORDER BY conversion_rate_pct DESC;

-- C2. Median experience & expected CTC by source (quality-of-hire proxy)
SELECT
    source,
    ROUND(AVG(experience_years), 1)      AS avg_experience_yrs,
    ROUND(AVG(expected_ctc_lpa), 1)      AS avg_expected_ctc_lpa
FROM fact_candidates
GROUP BY source
ORDER BY avg_expected_ctc_lpa DESC;

-- ============================================================================
-- SECTION D: RECRUITER PERFORMANCE SCORECARD
-- ============================================================================

-- D1. Recruiter fill rate, avg TAT, and requisition load
SELECT
    rec.recruiter_name,
    rec.recruiter_team,
    COUNT(req.req_id)                                                    AS reqs_assigned,
    SUM(CASE WHEN req.status = 'Closed - Filled' THEN 1 ELSE 0 END)      AS reqs_filled,
    ROUND(100.0 * SUM(CASE WHEN req.status='Closed - Filled' THEN 1 ELSE 0 END)
          / NULLIF(COUNT(req.req_id), 0), 1)                             AS fill_rate_pct,
    ROUND(AVG(req.time_to_fill_days), 1)                                 AS avg_tat_days
FROM dim_recruiters rec
LEFT JOIN fact_requisitions req ON rec.recruiter_id = req.recruiter_id
GROUP BY rec.recruiter_name, rec.recruiter_team
ORDER BY fill_rate_pct DESC;

-- D2. Recruiter ranking within their own team (window function)
SELECT
    recruiter_name,
    recruiter_team,
    fill_rate_pct,
    RANK() OVER (PARTITION BY recruiter_team ORDER BY fill_rate_pct DESC) AS rank_in_team
FROM (
    SELECT
        rec.recruiter_name,
        rec.recruiter_team,
        ROUND(100.0 * SUM(CASE WHEN req.status='Closed - Filled' THEN 1 ELSE 0 END)
              / NULLIF(COUNT(req.req_id),0), 1) AS fill_rate_pct
    FROM dim_recruiters rec
    LEFT JOIN fact_requisitions req ON rec.recruiter_id = req.recruiter_id
    GROUP BY rec.recruiter_name, rec.recruiter_team
) t;

-- ============================================================================
-- SECTION E: OFFER & COMPENSATION ANALYSIS
-- ============================================================================

-- E1. Offer acceptance rate overall and by department
SELECT
    d.dept_name,
    COUNT(*)                                                        AS total_offers,
    SUM(CASE WHEN o.offer_status = 'Accepted' THEN 1 ELSE 0 END)    AS accepted,
    ROUND(100.0 * SUM(CASE WHEN o.offer_status='Accepted' THEN 1 ELSE 0 END) / COUNT(*), 1) AS acceptance_rate_pct
FROM fact_offers o
JOIN fact_requisitions r ON o.req_id = r.req_id
JOIN dim_departments d   ON r.dept_id = d.dept_id
GROUP BY d.dept_name
ORDER BY acceptance_rate_pct ASC;   -- surfaces problem departments first

-- E2. Top reasons for offer decline (ranked)
SELECT decline_reason, COUNT(*) AS declines,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_declines
FROM fact_offers
WHERE offer_status = 'Declined'
GROUP BY decline_reason
ORDER BY declines DESC;

-- E3. Average negotiation gap: offered CTC vs candidate's expected CTC
SELECT
    ROUND(AVG(o.offered_ctc_lpa - c.expected_ctc_lpa), 2) AS avg_gap_lpa,
    ROUND(AVG(o.offered_ctc_lpa), 2)  AS avg_offered_ctc,
    ROUND(AVG(c.expected_ctc_lpa), 2) AS avg_expected_ctc
FROM fact_offers o
JOIN fact_candidates c ON o.candidate_id = c.candidate_id;

-- E4. Average offer-to-joining TAT by department
SELECT
    d.dept_name,
    ROUND(AVG(o.offer_to_join_days), 1) AS avg_offer_to_join_days
FROM fact_offers o
JOIN fact_requisitions r ON o.req_id = r.req_id
JOIN dim_departments d   ON r.dept_id = d.dept_id
WHERE o.offer_status = 'Accepted'
GROUP BY d.dept_name
ORDER BY avg_offer_to_join_days DESC;

-- ============================================================================
-- SECTION F: COHORT & TREND ANALYSIS (Advanced Window Functions)
-- ============================================================================

-- F1. Running (cumulative) hires per month — YTD hiring trend
SELECT
    month,
    hires,
    SUM(hires) OVER (ORDER BY month) AS cumulative_hires
FROM (
    SELECT TO_CHAR(o.joining_date, 'YYYY-MM') AS month, COUNT(*) AS hires
    FROM fact_offers o
    WHERE o.offer_status = 'Accepted'
    GROUP BY TO_CHAR(o.joining_date, 'YYYY-MM')
) monthly_hires
ORDER BY month;

-- F2. Month-over-month change in requisitions opened (LAG window function)
SELECT
    month,
    reqs_opened,
    LAG(reqs_opened) OVER (ORDER BY month)                         AS prev_month_reqs,
    reqs_opened - LAG(reqs_opened) OVER (ORDER BY month)            AS mom_change
FROM (
    SELECT TO_CHAR(open_date, 'YYYY-MM') AS month, COUNT(*) AS reqs_opened
    FROM fact_requisitions
    GROUP BY TO_CHAR(open_date, 'YYYY-MM')
) m
ORDER BY month;

-- F3. Candidate experience percentile ranking (for salary benchmarking)
SELECT
    candidate_id,
    experience_years,
    expected_ctc_lpa,
    NTILE(4) OVER (ORDER BY expected_ctc_lpa) AS ctc_quartile
FROM fact_candidates
WHERE current_stage = 'Hired';

-- ============================================================================
-- SECTION G: DIVERSITY & INCLUSION SNAPSHOT
-- ============================================================================

-- G1. Gender distribution across funnel stages
SELECT
    current_stage,
    gender,
    COUNT(*) AS candidates,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY current_stage), 1) AS pct_within_stage
FROM fact_candidates
GROUP BY current_stage, gender
ORDER BY current_stage, gender;
