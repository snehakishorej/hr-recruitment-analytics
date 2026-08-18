# HR Recruitment Analytics — End-to-End Project

**A portfolio-grade, enterprise-style Talent Acquisition analytics solution** built with SQL, Python, and Power BI — covering data engineering, data cleaning, KPI analysis, and executive dashboard design.

Designed to mirror the kind of TA/People Analytics deliverable built inside a Fortune 500 or Big-4 consulting engagement (Deloitte/EY/KPMG-style TA transformation project, or an internal Amazon/Microsoft/Mastercard people-analytics team build).

---

## 1. Business Problem

A 3,000+ employee organization runs recruitment across 10 departments and 14 recruiters, but TA leadership has no unified view of:
- How long it *really* takes to fill a role vs. target TAT
- Which sourcing channels deliver quality hires vs. just volume
- Where candidates drop out of the funnel and why
- Which recruiters are over/under-performing
- Why nearly 1 in 4 signed offers get declined

**Goal:** Build a single source of truth — a cleaned data warehouse + KPI layer + interactive dashboard — that lets TA leadership make faster, evidence-based decisions on recruiter capacity, sourcing spend, and process bottlenecks.

---

## 2. Architecture

```
Raw ATS-style CSV exports (messy, realistic)
        │
        ▼
 Python: data_cleaning.py        SQL: 02_data_cleaning.sql
 (dedup, standardize, impute,     (equivalent SQL-side cleaning
  referential-integrity checks)    + data quality view)
        │
        ▼
 Cleaned star-schema tables (data/cleaned/)
        │
        ├──▶ SQL: 01_schema.sql + 03_analysis_queries.sql
        │     (warehouse schema + 20+ business queries:
        │      funnel, TAT, source ROI, recruiter scorecards,
        │      cohort/window-function trend analysis)
        │
        └──▶ Python: eda_analysis.py
              (KPI engine → data/analysis/*.csv, feeds BI layer)
                    │
                    ▼
            Power BI: DAX_measures.md + dashboard_design_guide.md
            (5-page executive report; also see the working HTML
             preview: powerbi/dashboard_preview.html)
```

## 3. Project Structure

```
hr-recruitment-analytics/
├── README.md                          <- you are here
├── data/
│   ├── *.csv                          <- raw, intentionally messy source data (6 tables)
│   ├── cleaned/                       <- analytics-ready tables after cleaning
│   │   └── data_quality_report.txt
│   └── analysis/                      <- KPI-ready aggregate tables (funnel, TAT, source, etc.)
│       └── executive_summary.txt
├── python/
│   ├── generate_data.py               <- synthetic data generator (Faker-based)
│   ├── data_cleaning.py                <- cleaning/standardization/dedup pipeline
│   └── eda_analysis.py                 <- KPI computation engine
├── sql/
│   ├── 01_schema.sql                   <- star-schema DDL
│   ├── 02_data_cleaning.sql            <- SQL-side cleaning + data quality view
│   └── 03_analysis_queries.sql         <- 20+ business queries (funnel, TAT, ROI, cohort)
└── powerbi/
    ├── DAX_measures.md                 <- full DAX measures library
    ├── dashboard_design_guide.md       <- page-by-page Power BI report spec
    ├── dashboard_data.json             <- KPI data feeding the HTML preview
    └── dashboard_preview.html          <- interactive working preview of the dashboard
```

## 4. Data Model (Star Schema)

- **Dimensions:** `dim_departments`, `dim_recruiters`
- **Facts:** `fact_requisitions` (1 row/job opening) → `fact_candidates` (1 row/application) → `fact_interviews` (1 row/interview round) & `fact_offers` (1 row/offer extended)

## 5. How to Reproduce

```bash
cd python
pip install faker pandas numpy
python generate_data.py      # -> ../data/*.csv (raw)
python data_cleaning.py      # -> ../data/cleaned/*.csv
python eda_analysis.py       # -> ../data/analysis/*.csv + executive_summary.txt
```

Load `data/cleaned/*.csv` into your database of choice and run `sql/01_schema.sql` → `sql/02_data_cleaning.sql` → `sql/03_analysis_queries.sql`.

For Power BI: open Power BI Desktop → Get Data → import the six CSVs in `data/cleaned/` → build relationships per `powerbi/DAX_measures.md` → paste in the measures → build pages per `powerbi/dashboard_design_guide.md`. Open `powerbi/dashboard_preview.html` in any browser for an immediate interactive preview of the intended look/feel and KPIs before building the .pbix.

## 6. Headline Results (from this synthetic dataset)

| Metric | Value |
|---|---|
| Requisitions opened | 260 |
| Fill rate | 61.9% |
| Avg. time-to-fill | 55.9 days |
| Applied → Hire rate | 12.3% |
| Offer acceptance rate | 65.8% |
| Top sourcing channel (conversion) | Referral — 14.8% |
| Top offer-decline reason | Personal reasons |

## 7. Skills Demonstrated

- **Data Engineering:** synthetic ATS data generation, star-schema design, referential integrity
- **Data Cleaning:** deduplication, standardization, missing-value imputation (Python + SQL, dual implementation)
- **SQL:** CTEs, window functions (`RANK`, `LAG`, `NTILE`), conditional aggregation, data-quality views
- **Python:** pandas-based ETL, KPI engineering, executive summary generation
- **BI/Dashboard Design:** DAX measures, UX-considered 5-page report architecture, conditional formatting, interactive HTML proof-of-concept
- **Business Insight:** funnel diagnostics, source ROI, recruiter performance management, offer-decline root cause

## 8. Suggested Resume / Portfolio Framing

> "Built an end-to-end HR recruitment analytics platform (SQL + Python + Power BI) simulating a Fortune 500 TA function — designed a star-schema warehouse, engineered a dual SQL/Python data-cleaning pipeline, wrote 20+ analytical SQL queries using window functions, and designed a 5-page executive Power BI report with DAX-driven KPIs, surfacing a $-impacting 24% offer-decline rate and identifying under-target time-to-fill in 3 business units."
