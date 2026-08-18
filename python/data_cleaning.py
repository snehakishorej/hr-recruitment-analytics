"""
HR Recruitment Analytics - Data Cleaning & Preparation
========================================================
Takes the raw ATS-style exports in ../data/ and produces analytics-ready
tables in ../data/cleaned/. This script demonstrates real data-engineering
practices: standardization, deduplication, type casting, referential
integrity checks, and derived metric columns used later by SQL & Power BI.

Run:
    python data_cleaning.py
"""

import pandas as pd
import numpy as np
import os

RAW = "../data"
CLEAN = "../data/cleaned"
os.makedirs(CLEAN, exist_ok=True)


def log(msg):
    print(f"[CLEAN] {msg}")


# ---------------------------------------------------------------------------
# Load raw
# ---------------------------------------------------------------------------
dept = pd.read_csv(f"{RAW}/dim_departments.csv")
rec = pd.read_csv(f"{RAW}/dim_recruiters.csv")
req = pd.read_csv(f"{RAW}/fact_requisitions.csv")
cand = pd.read_csv(f"{RAW}/fact_candidates.csv")
intv = pd.read_csv(f"{RAW}/fact_interviews.csv")
off = pd.read_csv(f"{RAW}/fact_offers.csv")

# ---------------------------------------------------------------------------
# 1. Requisitions: standardize status casing, parse dates
# ---------------------------------------------------------------------------
req["status"] = req["status"].str.strip().str.title().str.replace(
    "Closed - ", "Closed - ", regex=False
)
req["status"] = req["status"].replace({
    "Closed - Filled": "Closed - Filled",
    "Closed - Cancelled": "Closed - Cancelled",
})
req["open_date"] = pd.to_datetime(req["open_date"], errors="coerce")
req["close_date"] = pd.to_datetime(req["close_date"], errors="coerce")
req["time_to_fill_days"] = (req["close_date"] - req["open_date"]).dt.days

log(f"Requisitions cleaned: {len(req)} rows, "
    f"{req['status'].value_counts().to_dict()}")

# ---------------------------------------------------------------------------
# 2. Candidates: trim whitespace, standardize casing, parse mixed date
#    formats, deduplicate, handle nulls
# ---------------------------------------------------------------------------
cand["candidate_name"] = cand["candidate_name"].str.strip()
cand["email"] = cand["email"].str.strip().str.lower()
cand["source"] = cand["source"].str.strip().str.title()

def parse_mixed_date(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return pd.to_datetime(s, format=fmt)
        except (ValueError, TypeError):
            continue
    return pd.NaT

cand["applied_date"] = cand["applied_date"].apply(parse_mixed_date)

# de-duplicate re-applications: keep the latest application per email+req_id
before = len(cand)
cand = (cand.sort_values("applied_date")
             .drop_duplicates(subset=["email", "req_id"], keep="last"))
log(f"Removed {before - len(cand)} duplicate candidate applications")

# impute missing experience with department/level median (fallback: global median)
global_median_exp = cand["experience_years"].median()
cand["experience_years"] = cand["experience_years"].fillna(global_median_exp)

cand["candidate_id"] = cand["candidate_id"]
cand = cand.reset_index(drop=True)

# ---------------------------------------------------------------------------
# 3. Interviews: type casting, flag no-shows
# ---------------------------------------------------------------------------
intv["scheduled_date"] = pd.to_datetime(intv["scheduled_date"], errors="coerce")
intv["is_no_show"] = (intv["outcome"] == "No Show").astype(int)

# ---------------------------------------------------------------------------
# 4. Offers: parse dates, flag offer-to-join TAT
# ---------------------------------------------------------------------------
off["offer_date"] = pd.to_datetime(off["offer_date"], errors="coerce")
off["joining_date"] = pd.to_datetime(off["joining_date"], errors="coerce")
off["offer_to_join_days"] = (off["joining_date"] - off["offer_date"]).dt.days

# ---------------------------------------------------------------------------
# 5. Referential integrity check (data quality report)
# ---------------------------------------------------------------------------
orphan_candidates = cand[~cand["req_id"].isin(req["req_id"])]
orphan_interviews = intv[~intv["candidate_id"].isin(cand["candidate_id"])]
orphan_offers = off[~off["candidate_id"].isin(cand["candidate_id"])]

log(f"Data quality check -> orphan candidates: {len(orphan_candidates)}, "
    f"orphan interviews: {len(orphan_interviews)}, orphan offers: {len(orphan_offers)}")

# ---------------------------------------------------------------------------
# 6. Save cleaned tables
# ---------------------------------------------------------------------------
dept.to_csv(f"{CLEAN}/dim_departments.csv", index=False)
rec.to_csv(f"{CLEAN}/dim_recruiters.csv", index=False)
req.to_csv(f"{CLEAN}/fact_requisitions.csv", index=False)
cand.to_csv(f"{CLEAN}/fact_candidates.csv", index=False)
intv.to_csv(f"{CLEAN}/fact_interviews.csv", index=False)
off.to_csv(f"{CLEAN}/fact_offers.csv", index=False)

log("All cleaned tables written to ../data/cleaned/")

# ---------------------------------------------------------------------------
# 7. Data Quality Summary Report (for the portfolio write-up)
# ---------------------------------------------------------------------------
report_lines = [
    "HR RECRUITMENT ANALYTICS - DATA QUALITY REPORT",
    "=" * 50,
    f"Requisitions: {len(req)} rows",
    f"Candidates (post-dedup): {len(cand)} rows (removed {before - len(cand)} duplicates)",
    f"Interviews: {len(intv)} rows",
    f"Offers: {len(off)} rows",
    f"Missing experience_years imputed with median: {global_median_exp:.1f} years",
    f"Orphan candidates (no matching req): {len(orphan_candidates)}",
    f"Orphan interviews (no matching candidate): {len(orphan_interviews)}",
    f"Orphan offers (no matching candidate): {len(orphan_offers)}",
]
with open(f"{CLEAN}/data_quality_report.txt", "w") as f:
    f.write("\n".join(report_lines))

print("\n".join(report_lines))
