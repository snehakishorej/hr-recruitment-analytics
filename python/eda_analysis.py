"""
HR Recruitment Analytics - Exploratory Analysis & KPI Engine
===============================================================
Reads the cleaned tables and computes the core recruitment KPIs a Fortune
500 TA (Talent Acquisition) leadership team tracks. Outputs a set of
analysis-ready CSVs into ../data/analysis/ that map 1:1 to the Power BI
report pages (Overview, Funnel, Source Effectiveness, Recruiter
Performance, Offer & Diversity).

Run:
    python eda_analysis.py
"""

import pandas as pd
import numpy as np
import os

CLEAN = "../data/cleaned"
OUT = "../data/analysis"
os.makedirs(OUT, exist_ok=True)

dept = pd.read_csv(f"{CLEAN}/dim_departments.csv")
rec = pd.read_csv(f"{CLEAN}/dim_recruiters.csv")
req = pd.read_csv(f"{CLEAN}/fact_requisitions.csv", parse_dates=["open_date", "close_date"])
cand = pd.read_csv(f"{CLEAN}/fact_candidates.csv", parse_dates=["applied_date"])
intv = pd.read_csv(f"{CLEAN}/fact_interviews.csv", parse_dates=["scheduled_date"])
off = pd.read_csv(f"{CLEAN}/fact_offers.csv", parse_dates=["offer_date", "joining_date"])

# ============================================================
# 1. OVERALL RECRUITMENT FUNNEL
# ============================================================
funnel_order = ["Applied", "Screening", "Interviewing", "Offer", "Hired", "Rejected", "Withdrawn"]
funnel_counts = cand["current_stage"].value_counts().reindex(funnel_order).fillna(0).astype(int)
total_applied = len(cand)
funnel_df = pd.DataFrame({
    "stage": funnel_order,
    "candidate_count": funnel_counts.values,
    "pct_of_total_applied": (funnel_counts.values / total_applied * 100).round(1),
})
funnel_df.to_csv(f"{OUT}/funnel_overview.csv", index=False)

# ============================================================
# 2. TIME-TO-FILL (TAT) BY DEPARTMENT & LEVEL
# ============================================================
req_dept = req.merge(dept, on="dept_id", how="left")
tat = (req_dept[req_dept["status"] == "Closed - Filled"]
       .groupby(["dept_name", "level"])
       .agg(avg_tat_days=("time_to_fill_days", "mean"),
            reqs_filled=("req_id", "count"),
            avg_target_tat=("target_tat_days", "mean"))
       .reset_index())
tat["tat_vs_target_days"] = (tat["avg_tat_days"] - tat["avg_target_tat"]).round(1)
tat["avg_tat_days"] = tat["avg_tat_days"].round(1)
tat.to_csv(f"{OUT}/time_to_fill_by_dept_level.csv", index=False)

# ============================================================
# 3. SOURCE EFFECTIVENESS (ROI of each channel)
# ============================================================
hired_ids = cand.loc[cand["current_stage"] == "Hired", "candidate_id"]
source_perf = (cand.groupby("source")
               .agg(applications=("candidate_id", "count"),
                    hires=("current_stage", lambda s: (s == "Hired").sum()))
               .reset_index())
source_perf["conversion_rate_pct"] = (source_perf["hires"] / source_perf["applications"] * 100).round(2)
source_perf = source_perf.sort_values("conversion_rate_pct", ascending=False)
source_perf.to_csv(f"{OUT}/source_effectiveness.csv", index=False)

# ============================================================
# 4. RECRUITER PERFORMANCE SCORECARD
# ============================================================
req_rec = req.merge(rec, on="recruiter_id", how="left")
recruiter_perf = (req_rec.groupby(["recruiter_id", "recruiter_name", "recruiter_team"])
                  .agg(reqs_assigned=("req_id", "count"),
                       reqs_filled=("status", lambda s: (s == "Closed - Filled").sum()),
                       avg_tat_days=("time_to_fill_days", "mean"))
                  .reset_index())
recruiter_perf["fill_rate_pct"] = (recruiter_perf["reqs_filled"] / recruiter_perf["reqs_assigned"] * 100).round(1)
recruiter_perf["avg_tat_days"] = recruiter_perf["avg_tat_days"].round(1)
recruiter_perf = recruiter_perf.sort_values("fill_rate_pct", ascending=False)
recruiter_perf.to_csv(f"{OUT}/recruiter_scorecard.csv", index=False)

# ============================================================
# 5. OFFER ANALYSIS: acceptance rate & decline reasons
# ============================================================
offer_summary = off["offer_status"].value_counts().reset_index()
offer_summary.columns = ["offer_status", "count"]
offer_summary["pct"] = (offer_summary["count"] / offer_summary["count"].sum() * 100).round(1)
offer_summary.to_csv(f"{OUT}/offer_status_summary.csv", index=False)

decline_reasons = (off[off["offer_status"] == "Declined"]["decline_reason"]
                   .value_counts().reset_index())
decline_reasons.columns = ["decline_reason", "count"]
decline_reasons.to_csv(f"{OUT}/decline_reasons.csv", index=False)

avg_offer_to_join = off.loc[off["offer_status"] == "Accepted", "offer_to_join_days"].mean()

# ============================================================
# 6. INTERVIEW FUNNEL DROP-OFF & NO-SHOW RATE
# ============================================================
round_stats = (intv.groupby("round_name")
               .agg(scheduled=("interview_id", "count"),
                    passed=("outcome", lambda s: (s == "Pass").sum()),
                    no_shows=("is_no_show", "sum"))
               .reset_index())
round_stats["pass_rate_pct"] = (round_stats["passed"] / round_stats["scheduled"] * 100).round(1)
round_stats["no_show_rate_pct"] = (round_stats["no_shows"] / round_stats["scheduled"] * 100).round(1)
round_order = ["HR Screening", "Technical Round 1", "Technical Round 2", "Managerial Round", "Final / HR Round"]
round_stats["round_name"] = pd.Categorical(round_stats["round_name"], categories=round_order, ordered=True)
round_stats = round_stats.sort_values("round_name")
round_stats.to_csv(f"{OUT}/interview_round_stats.csv", index=False)

# ============================================================
# 7. MONTHLY HIRING TREND (for time-series visuals)
# ============================================================
req["open_month"] = req["open_date"].dt.to_period("M").astype(str)
monthly = (req.groupby("open_month")
           .agg(reqs_opened=("req_id", "count"),
                reqs_filled=("status", lambda s: (s == "Closed - Filled").sum()))
           .reset_index())
monthly.to_csv(f"{OUT}/monthly_hiring_trend.csv", index=False)

# ============================================================
# 8. COST & DIVERSITY SNAPSHOT
# ============================================================
gender_by_stage = cand.groupby(["current_stage", "gender"]).size().unstack(fill_value=0)
gender_by_stage.to_csv(f"{OUT}/diversity_by_stage.csv")

# ============================================================
# EXECUTIVE SUMMARY (printed + saved)
# ============================================================
total_reqs = len(req)
filled = (req["status"] == "Closed - Filled").sum()
avg_tat_overall = req.loc[req["status"] == "Closed - Filled", "time_to_fill_days"].mean()
offer_accept_rate = (off["offer_status"] == "Accepted").mean() * 100

summary = f"""
EXECUTIVE SUMMARY - RECRUITMENT ANALYTICS
==========================================
Total requisitions opened      : {total_reqs}
Requisitions filled            : {filled} ({filled/total_reqs*100:.1f}%)
Average Time-to-Fill (days)    : {avg_tat_overall:.1f}
Total candidate applications   : {total_applied:,}
Overall Applied -> Hire rate   : {funnel_counts['Hired']/total_applied*100:.2f}%
Offer acceptance rate          : {offer_accept_rate:.1f}%
Avg. offer-to-joining (days)   : {avg_offer_to_join:.1f}
Top sourcing channel (by conv.): {source_perf.iloc[0]['source']} ({source_perf.iloc[0]['conversion_rate_pct']}%)
Top decline reason             : {decline_reasons.iloc[0]['decline_reason'] if len(decline_reasons) else 'N/A'}
"""
with open(f"{OUT}/executive_summary.txt", "w") as f:
    f.write(summary)
print(summary)
print(f"All analysis CSVs written to {OUT}/")
