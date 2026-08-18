# Power BI — DAX Measures Library

Data model: star schema loaded from `data/cleaned/*.csv`
(`dim_departments`, `dim_recruiters` ↔ `fact_requisitions` ↔ `fact_candidates` ↔ `fact_interviews` / `fact_offers`).

Relationships (all 1-to-many, single direction):
- `dim_departments[dept_id]` → `fact_requisitions[dept_id]`
- `dim_recruiters[recruiter_id]` → `fact_requisitions[recruiter_id]`
- `fact_requisitions[req_id]` → `fact_candidates[req_id]`
- `fact_candidates[candidate_id]` → `fact_interviews[candidate_id]`
- `fact_candidates[candidate_id]` → `fact_offers[candidate_id]`

Create a `dim_date` calendar table (marked as Date Table) spanning 2024-01-01 to 2025-12-31, and relate it to `open_date`, `applied_date`, `offer_date` via **inactive** relationships activated with `USERELATIONSHIP()` where a KPI is date-context specific.

---

## 1. Core Volume Measures

```dax
Total Applications = COUNTROWS(fact_candidates)

Total Requisitions = DISTINCTCOUNT(fact_requisitions[req_id])

Total Hires =
CALCULATE(
    COUNTROWS(fact_candidates),
    fact_candidates[current_stage] = "Hired"
)

Total Offers Extended = COUNTROWS(fact_offers)

Offers Accepted =
CALCULATE(COUNTROWS(fact_offers), fact_offers[offer_status] = "Accepted")
```

## 2. Funnel & Conversion Rates

```dax
Applied to Hire Rate % =
DIVIDE([Total Hires], [Total Applications])

Offer Acceptance Rate % =
DIVIDE([Offers Accepted], [Total Offers Extended])

Interview Pass Rate % =
DIVIDE(
    CALCULATE(COUNTROWS(fact_interviews), fact_interviews[outcome] = "Pass"),
    COUNTROWS(fact_interviews)
)

No-Show Rate % =
DIVIDE(
    CALCULATE(SUM(fact_interviews[is_no_show])),
    COUNTROWS(fact_interviews)
)
```

## 3. Time-to-Fill (TAT)

```dax
Avg Time to Fill (Days) =
AVERAGEX(
    FILTER(fact_requisitions, fact_requisitions[status] = "Closed - Filled"),
    fact_requisitions[time_to_fill_days]
)

TAT vs Target (Days) =
[Avg Time to Fill (Days)] -
AVERAGEX(
    FILTER(fact_requisitions, fact_requisitions[status] = "Closed - Filled"),
    fact_requisitions[target_tat_days]
)

Requisitions Breaching TAT =
CALCULATE(
    COUNTROWS(fact_requisitions),
    fact_requisitions[status] = "Open",
    DATEDIFF(fact_requisitions[open_date], TODAY(), DAY) > fact_requisitions[target_tat_days]
)
```

## 4. Fill Rate & Requisition Health

```dax
Requisitions Filled = 
CALCULATE(COUNTROWS(fact_requisitions), fact_requisitions[status] = "Closed - Filled")

Fill Rate % = DIVIDE([Requisitions Filled], [Total Requisitions])

Open Requisitions =
CALCULATE(COUNTROWS(fact_requisitions), fact_requisitions[status] = "Open")
```

## 5. Recruiter Scorecard

```dax
Recruiter Fill Rate % =
DIVIDE(
    CALCULATE(COUNTROWS(fact_requisitions), fact_requisitions[status]="Closed - Filled"),
    COUNTROWS(fact_requisitions)
)

Recruiter Rank (Fill Rate) =
RANKX(
    ALL(dim_recruiters[recruiter_name]),
    [Recruiter Fill Rate %],, DESC
)
```

## 6. Compensation / Offer Economics

```dax
Avg Offered CTC = AVERAGE(fact_offers[offered_ctc_lpa])

Avg Negotiation Gap (LPA) =
AVERAGEX(
    fact_offers,
    fact_offers[offered_ctc_lpa] - RELATED(fact_candidates[expected_ctc_lpa])
)

Avg Offer-to-Join (Days) =
CALCULATE(
    AVERAGE(fact_offers[offer_to_join_days]),
    fact_offers[offer_status] = "Accepted"
)
```

## 7. Time-Intelligence (requires dim_date active relationship on open_date)

```dax
Hires MTD = TOTALMTD([Total Hires], dim_date[Date])

Hires MoM % Change =
VAR CurrentM = [Total Requisitions]
VAR PrevM = CALCULATE([Total Requisitions], DATEADD(dim_date[Date], -1, MONTH))
RETURN DIVIDE(CurrentM - PrevM, PrevM)

YTD Requisitions Opened = TOTALYTD([Total Requisitions], dim_date[Date])
```

## 8. Conditional Formatting Helper Measures (for KPI cards / traffic lights)

```dax
TAT Status Color =
SWITCH(
    TRUE(),
    [TAT vs Target (Days)] <= 0, "#2E7D32",   -- Green: on/ahead of target
    [TAT vs Target (Days)] <= 7, "#F9A825",   -- Amber: minor slippage
    "#C62828"                                  -- Red: significant slippage
)

Fill Rate Status Icon =
SWITCH(
    TRUE(),
    [Fill Rate %] >= 0.7, "🟢",
    [Fill Rate %] >= 0.5, "🟡",
    "🔴"
)
```

---

### Tips for the Power BI build
1. Import the **cleaned** CSVs from `data/cleaned/` (not raw) — Power Query load, set correct data types (dates, decimals).
2. Build a proper `dim_date` table via DAX (`CALENDAR(DATE(2024,1,1), DATE(2025,12,31))`) — mark as date table.
3. Use **Power Query** (M) to add a `derived_month` column if you prefer not to rely on DAX time intelligence.
4. All measures above assume a clean star schema — verify no bidirectional cross-filtering is left on by accident (a very common Power BI portfolio red flag reviewers check for).
