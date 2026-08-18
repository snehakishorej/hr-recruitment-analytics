/* ============================================================================
   HR RECRUITMENT ANALYTICS — DATA WAREHOUSE SCHEMA
   Star schema: 2 dimension tables + 4 fact tables
   Compatible with: PostgreSQL / MySQL / SQL Server (minor type tweaks noted)
   ============================================================================ */

DROP TABLE IF EXISTS fact_offers;
DROP TABLE IF EXISTS fact_interviews;
DROP TABLE IF EXISTS fact_candidates;
DROP TABLE IF EXISTS fact_requisitions;
DROP TABLE IF EXISTS dim_recruiters;
DROP TABLE IF EXISTS dim_departments;

-- ---------------------------------------------------------------------------
-- DIMENSION: Departments
-- ---------------------------------------------------------------------------
CREATE TABLE dim_departments (
    dept_id      VARCHAR(10) PRIMARY KEY,
    dept_name    VARCHAR(100) NOT NULL,
    division     VARCHAR(100) NOT NULL
);

-- ---------------------------------------------------------------------------
-- DIMENSION: Recruiters
-- ---------------------------------------------------------------------------
CREATE TABLE dim_recruiters (
    recruiter_id     VARCHAR(10) PRIMARY KEY,
    recruiter_name   VARCHAR(150) NOT NULL,
    recruiter_team   VARCHAR(50),
    region           VARCHAR(50),
    join_date        DATE
);

-- ---------------------------------------------------------------------------
-- FACT: Job Requisitions (one row per open position)
-- ---------------------------------------------------------------------------
CREATE TABLE fact_requisitions (
    req_id              VARCHAR(10) PRIMARY KEY,
    dept_id             VARCHAR(10) REFERENCES dim_departments(dept_id),
    job_title           VARCHAR(150),
    level               VARCHAR(20),
    location            VARCHAR(50),
    recruiter_id        VARCHAR(10) REFERENCES dim_recruiters(recruiter_id),
    priority            VARCHAR(10),
    open_date           DATE NOT NULL,
    target_tat_days     INT,
    status              VARCHAR(30),                 -- Open / On Hold / Closed - Filled / Closed - Cancelled
    close_date          DATE,
    budgeted_ctc_lpa     NUMERIC(6,1),
    headcount_requested  INT,
    time_to_fill_days   INT                            -- derived: close_date - open_date
);

-- ---------------------------------------------------------------------------
-- FACT: Candidates (one row per application against a requisition)
-- ---------------------------------------------------------------------------
CREATE TABLE fact_candidates (
    candidate_id        VARCHAR(10) PRIMARY KEY,
    req_id              VARCHAR(10) REFERENCES fact_requisitions(req_id),
    candidate_name      VARCHAR(150),
    email               VARCHAR(150),
    gender              VARCHAR(15),
    source              VARCHAR(30),                  -- LinkedIn / Referral / Naukri / Career Site / ...
    applied_date        DATE,
    experience_years    NUMERIC(4,1),
    education           VARCHAR(20),
    current_ctc_lpa     NUMERIC(6,1),
    expected_ctc_lpa    NUMERIC(6,1),
    location            VARCHAR(50),
    current_stage       VARCHAR(20)                   -- Applied/Screening/Interviewing/Offer/Hired/Rejected/Withdrawn
);

-- ---------------------------------------------------------------------------
-- FACT: Interviews (one row per interview round per candidate)
-- ---------------------------------------------------------------------------
CREATE TABLE fact_interviews (
    interview_id            VARCHAR(12) PRIMARY KEY,
    candidate_id            VARCHAR(10) REFERENCES fact_candidates(candidate_id),
    round_name               VARCHAR(30),
    round_number             INT,
    scheduled_date           DATE,
    interviewer_recruiter_id VARCHAR(10) REFERENCES dim_recruiters(recruiter_id),
    outcome                  VARCHAR(15),               -- Pass / Fail / No Show / Pending
    score_out_of_10          NUMERIC(3,1),
    is_no_show               INT                        -- 0/1 flag
);

-- ---------------------------------------------------------------------------
-- FACT: Offers (one row per offer extended)
-- ---------------------------------------------------------------------------
CREATE TABLE fact_offers (
    offer_id             VARCHAR(10) PRIMARY KEY,
    candidate_id         VARCHAR(10) REFERENCES fact_candidates(candidate_id),
    req_id               VARCHAR(10) REFERENCES fact_requisitions(req_id),
    offer_date           DATE,
    offered_ctc_lpa      NUMERIC(6,1),
    offer_status         VARCHAR(15),                   -- Accepted / Declined / Pending
    joining_date         DATE,
    decline_reason       VARCHAR(60),
    offer_to_join_days   INT
);

-- ---------------------------------------------------------------------------
-- Helpful indexes for BI-query performance
-- ---------------------------------------------------------------------------
CREATE INDEX idx_cand_req        ON fact_candidates(req_id);
CREATE INDEX idx_cand_stage      ON fact_candidates(current_stage);
CREATE INDEX idx_cand_source     ON fact_candidates(source);
CREATE INDEX idx_intv_candidate  ON fact_interviews(candidate_id);
CREATE INDEX idx_offer_candidate ON fact_offers(candidate_id);
CREATE INDEX idx_req_dept        ON fact_requisitions(dept_id);
CREATE INDEX idx_req_recruiter   ON fact_requisitions(recruiter_id);

/* NOTE ON LOADING:
   Load dim_departments.csv, dim_recruiters.csv, and the *cleaned* fact
   CSVs (../data/cleaned/*.csv) using COPY (Postgres), LOAD DATA INFILE
   (MySQL), or BULK INSERT (SQL Server). Example (Postgres):

     \COPY dim_departments FROM 'data/cleaned/dim_departments.csv' CSV HEADER;
     \COPY dim_recruiters  FROM 'data/cleaned/dim_recruiters.csv'  CSV HEADER;
     \COPY fact_requisitions FROM 'data/cleaned/fact_requisitions.csv' CSV HEADER;
     \COPY fact_candidates   FROM 'data/cleaned/fact_candidates.csv'   CSV HEADER;
     \COPY fact_interviews   FROM 'data/cleaned/fact_interviews.csv'   CSV HEADER;
     \COPY fact_offers       FROM 'data/cleaned/fact_offers.csv'       CSV HEADER;
*/
