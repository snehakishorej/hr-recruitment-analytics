"""
HR Recruitment Analytics - Synthetic Data Generator
=====================================================
Generates a realistic, business-grade recruitment dataset spanning 5 linked
tables that mirror what a real Applicant Tracking System (ATS) + HRIS export
would look like at a mid-large enterprise (~3,000 employees, 24 months of
hiring activity).

Tables produced (saved to ../data/):
    1. dim_departments.csv
    2. dim_recruiters.csv
    3. fact_requisitions.csv
    4. fact_candidates.csv
    5. fact_interviews.csv
    6. fact_offers.csv

Deliberate data-quality issues are injected (nulls, duplicate candidates,
inconsistent casing/date formats, stray whitespace, mixed currency-like
strings) so the project can legitimately showcase a Data Cleaning phase in
SQL/Python rather than starting from a spotless dataset.

Run:
    python generate_data.py
"""

import random
import string
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)
np.random.seed(42)

OUT_DIR = "../data"
import os
os.makedirs(OUT_DIR, exist_ok=True)

START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2025, 12, 31)


def random_date(start, end):
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


# ---------------------------------------------------------------------------
# 1. DIM_DEPARTMENTS
# ---------------------------------------------------------------------------
departments = [
    ("D01", "Technology", "Product & Engineering"),
    ("D02", "Data & Analytics", "Product & Engineering"),
    ("D03", "Sales", "Revenue"),
    ("D04", "Marketing", "Revenue"),
    ("D05", "Customer Success", "Revenue"),
    ("D06", "Finance", "Corporate"),
    ("D07", "Human Resources", "Corporate"),
    ("D08", "Legal & Compliance", "Corporate"),
    ("D09", "Operations", "Corporate"),
    ("D10", "Consulting", "Advisory"),
]
df_dept = pd.DataFrame(departments, columns=["dept_id", "dept_name", "division"])
df_dept.to_csv(f"{OUT_DIR}/dim_departments.csv", index=False)


# ---------------------------------------------------------------------------
# 2. DIM_RECRUITERS
# ---------------------------------------------------------------------------
n_recruiters = 14
recruiters = []
for i in range(1, n_recruiters + 1):
    recruiters.append({
        "recruiter_id": f"R{i:03d}",
        "recruiter_name": fake.name(),
        "recruiter_team": random.choice(["Tech Hiring", "Business Hiring", "Campus Hiring", "Leadership Hiring"]),
        "region": random.choice(["North", "South", "East", "West", "Remote"]),
        "join_date": random_date(datetime(2019, 1, 1), datetime(2023, 12, 31)).strftime("%Y-%m-%d"),
    })
df_rec = pd.DataFrame(recruiters)
df_rec.to_csv(f"{OUT_DIR}/dim_recruiters.csv", index=False)


# ---------------------------------------------------------------------------
# 3. FACT_REQUISITIONS (job openings)
# ---------------------------------------------------------------------------
job_titles_by_dept = {
    "D01": ["Software Engineer", "Senior Software Engineer", "DevOps Engineer", "QA Engineer", "Engineering Manager", "Cloud Architect"],
    "D02": ["Data Analyst", "Data Scientist", "BI Developer", "Data Engineer", "Analytics Manager"],
    "D03": ["Sales Executive", "Account Manager", "Sales Director", "Business Development Rep"],
    "D04": ["Marketing Executive", "Content Strategist", "SEO Specialist", "Brand Manager"],
    "D05": ["Customer Success Manager", "Support Associate", "Onboarding Specialist"],
    "D06": ["Financial Analyst", "Accounts Executive", "FP&A Manager"],
    "D07": ["HR Business Partner", "Talent Acquisition Specialist", "HR Generalist", "Comp & Benefits Analyst"],
    "D08": ["Legal Counsel", "Compliance Officer"],
    "D09": ["Operations Analyst", "Process Excellence Manager"],
    "D10": ["Consultant", "Senior Consultant", "Engagement Manager"],
}
levels = ["Entry", "Mid", "Senior", "Lead", "Manager"]
locations = ["Bengaluru", "Mumbai", "Pune", "Hyderabad", "Delhi NCR", "Chennai", "Remote"]
priorities = ["High", "Medium", "Low"]

n_reqs = 260
req_rows = []
for i in range(1, n_reqs + 1):
    dept_id = random.choice(df_dept["dept_id"].tolist())
    title = random.choice(job_titles_by_dept[dept_id])
    open_date = random_date(START_DATE, END_DATE - timedelta(days=30))
    tat_target = random.choice([30, 45, 60, 75])
    status = random.choices(
        ["Closed - Filled", "Closed - Cancelled", "Open", "On Hold"],
        weights=[0.62, 0.08, 0.22, 0.08]
    )[0]
    close_date = None
    if status in ("Closed - Filled", "Closed - Cancelled"):
        close_date = open_date + timedelta(days=int(np.random.gamma(shape=2.2, scale=tat_target / 2.2)))
        if close_date > END_DATE:
            close_date = END_DATE
    req_rows.append({
        "req_id": f"REQ{i:04d}",
        "dept_id": dept_id,
        "job_title": title,
        "level": random.choice(levels),
        "location": random.choice(locations),
        "recruiter_id": random.choice(df_rec["recruiter_id"].tolist()),
        "priority": random.choices(priorities, weights=[0.3, 0.5, 0.2])[0],
        "open_date": open_date.strftime("%Y-%m-%d"),
        "target_tat_days": tat_target,
        "status": status,
        "close_date": close_date.strftime("%Y-%m-%d") if close_date else "",
        "budgeted_ctc_lpa": round(np.random.uniform(4, 45), 1),
        "headcount_requested": random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1])[0],
    })
df_req = pd.DataFrame(req_rows)

# inject a few messy status strings (real ATS exports are inconsistent)
messy_idx = df_req.sample(frac=0.04, random_state=1).index
df_req.loc[messy_idx, "status"] = df_req.loc[messy_idx, "status"].str.lower()
df_req.to_csv(f"{OUT_DIR}/fact_requisitions.csv", index=False)


# ---------------------------------------------------------------------------
# 4. FACT_CANDIDATES (applicants against requisitions)
# ---------------------------------------------------------------------------
sources = ["LinkedIn", "Naukri", "Referral", "Career Site", "Campus Drive", "Job Fair", "Agency", "Indeed"]
education = ["B.Tech", "B.Sc", "B.Com", "MBA", "M.Tech", "MCA", "PhD", "BBA"]
genders = ["Male", "Female", "Other"]
stages = ["Applied", "Screening", "Interviewing", "Offer", "Hired", "Rejected", "Withdrawn"]

candidate_rows = []
cid = 1
for _, req in df_req.iterrows():
    n_candidates = random.randint(4, 22)
    for _ in range(n_candidates):
        applied_date = pd.to_datetime(req["open_date"]) + timedelta(days=random.randint(0, 40))
        exp_years = round(max(0, np.random.normal(5, 3.5)), 1)
        current_ctc = round(max(3, np.random.normal(10 + exp_years * 1.4, 4)), 1)
        expected_ctc = round(current_ctc * np.random.uniform(1.05, 1.45), 1)

        # funnel outcome logic (weighted random walk)
        stage = random.choices(
            stages,
            weights=[0.10, 0.25, 0.28, 0.10, 0.12, 0.13, 0.02]
        )[0]

        name = fake.name()
        email_raw = name.lower().replace(" ", ".") + str(random.randint(1, 999)) + "@" + random.choice(["gmail.com", "yahoo.com", "outlook.com"])

        candidate_rows.append({
            "candidate_id": f"C{cid:05d}",
            "req_id": req["req_id"],
            "candidate_name": name if random.random() > 0.03 else f"  {name}  ",  # stray whitespace
            "email": email_raw if random.random() > 0.05 else email_raw.upper(),  # inconsistent casing
            "gender": random.choice(genders),
            "source": random.choice(sources) if random.random() > 0.05 else random.choice(sources).lower(),
            "applied_date": applied_date.strftime("%Y-%m-%d") if random.random() > 0.06 else applied_date.strftime("%d/%m/%Y"),
            "experience_years": exp_years if random.random() > 0.02 else None,
            "education": random.choice(education),
            "current_ctc_lpa": current_ctc,
            "expected_ctc_lpa": expected_ctc,
            "location": random.choice(locations),
            "current_stage": stage,
        })
        cid += 1

df_cand = pd.DataFrame(candidate_rows)

# inject duplicate candidate rows (common real-world ATS issue: re-applications)
dupes = df_cand.sample(frac=0.015, random_state=2).copy()
df_cand = pd.concat([df_cand, dupes], ignore_index=True)

df_cand.to_csv(f"{OUT_DIR}/fact_candidates.csv", index=False)


# ---------------------------------------------------------------------------
# 5. FACT_INTERVIEWS
# ---------------------------------------------------------------------------
round_names = ["HR Screening", "Technical Round 1", "Technical Round 2", "Managerial Round", "Final / HR Round"]
interview_rows = []
iid = 1
interview_eligible = df_cand[df_cand["current_stage"].isin(["Interviewing", "Offer", "Hired", "Rejected"])]
for _, cand in interview_eligible.iterrows():
    n_rounds = random.randint(1, len(round_names))
    applied = pd.to_datetime(cand["applied_date"], dayfirst=False, errors="coerce")
    if pd.isna(applied):
        applied = pd.to_datetime(cand["applied_date"], dayfirst=True, errors="coerce")
    for r in range(n_rounds):
        sched_date = applied + timedelta(days=7 * (r + 1) + random.randint(-2, 4))
        outcome = random.choices(["Pass", "Fail", "No Show", "Pending"], weights=[0.62, 0.22, 0.06, 0.10])[0]
        interview_rows.append({
            "interview_id": f"INT{iid:06d}",
            "candidate_id": cand["candidate_id"],
            "round_name": round_names[r],
            "round_number": r + 1,
            "scheduled_date": sched_date.strftime("%Y-%m-%d"),
            "interviewer_recruiter_id": random.choice(df_rec["recruiter_id"].tolist()),
            "outcome": outcome,
            "score_out_of_10": round(np.random.uniform(3, 10), 1) if outcome in ("Pass", "Fail") else None,
        })
        iid += 1
        if outcome in ("Fail", "No Show"):
            break

df_int = pd.DataFrame(interview_rows)
df_int.to_csv(f"{OUT_DIR}/fact_interviews.csv", index=False)


# ---------------------------------------------------------------------------
# 6. FACT_OFFERS
# ---------------------------------------------------------------------------
offer_eligible = df_cand[df_cand["current_stage"].isin(["Offer", "Hired"])]
offer_rows = []
oid = 1
decline_reasons = ["Better Offer Elsewhere", "Counter-offer from Current Employer", "Compensation Mismatch",
                    "Location / Relocation Issue", "Personal Reasons", "Slow Process / Lost Interest"]
for _, cand in offer_eligible.iterrows():
    applied = pd.to_datetime(cand["applied_date"], errors="coerce")
    if pd.isna(applied):
        applied = pd.to_datetime(cand["applied_date"], dayfirst=True, errors="coerce")
    offer_date = applied + timedelta(days=random.randint(20, 55))
    offered_ctc = round(cand["expected_ctc_lpa"] * np.random.uniform(0.9, 1.05), 1) if pd.notnull(cand["expected_ctc_lpa"]) else None
    is_hired = cand["current_stage"] == "Hired"
    offer_status = "Accepted" if is_hired else random.choices(["Accepted", "Declined", "Pending"], weights=[0.2, 0.55, 0.25])[0]
    joining_date = ""
    decline_reason = ""
    if offer_status == "Accepted":
        joining_date = (offer_date + timedelta(days=random.randint(15, 45))).strftime("%Y-%m-%d")
    elif offer_status == "Declined":
        decline_reason = random.choice(decline_reasons)

    offer_rows.append({
        "offer_id": f"OFF{oid:05d}",
        "candidate_id": cand["candidate_id"],
        "req_id": cand["req_id"],
        "offer_date": offer_date.strftime("%Y-%m-%d"),
        "offered_ctc_lpa": offered_ctc,
        "offer_status": offer_status,
        "joining_date": joining_date,
        "decline_reason": decline_reason,
    })
    oid += 1

df_off = pd.DataFrame(offer_rows)
df_off.to_csv(f"{OUT_DIR}/fact_offers.csv", index=False)


# ---------------------------------------------------------------------------
print("Data generation complete:")
for f in ["dim_departments", "dim_recruiters", "fact_requisitions", "fact_candidates", "fact_interviews", "fact_offers"]:
    n = len(pd.read_csv(f"{OUT_DIR}/{f}.csv"))
    print(f"  {f}.csv -> {n:,} rows")
