# Power BI Dashboard — Design Guide

**Report name:** `HR_Recruitment_Analytics.pbix`
**Theme:** Corporate navy/teal palette (`#0B2545` primary, `#13315C` secondary, `#00B4A6` accent, `#F4A300` warning/amber, `#E63946` alert red, `#F7F9FB` background). Font: Segoe UI / Calibri, consistent 11–13pt body, 18–24pt titles.

Build a **5-page report** with a persistent left-nav bookmark bar (icons + labels), a top KPI strip on every page, and page-level slicers (Date range, Department, Recruiter, Location).

---

## Page 1 — Executive Overview
**Audience:** CHRO / VP Talent Acquisition — 10-second read.

- **KPI Card Row (5 cards):** Total Requisitions · Fill Rate % · Avg Time-to-Fill · Total Hires · Offer Acceptance %
- **Combo chart:** Monthly Requisitions Opened (bars) vs. Filled (line) — `monthly_hiring_trend.csv`
- **Donut:** Requisition status breakdown (Open / Filled / On Hold / Cancelled)
- **Funnel visual:** Applied → Screening → Interviewing → Offer → Hired (`funnel_overview.csv`)
- **Map or bar:** Requisitions by Location
- Right-side **narrative callout box** auto-populated with the top 2–3 insights (use a Power BI "Insights" text box, or a measure-driven dynamic string).

## Page 2 — Recruitment Funnel & Interview Performance
- Full funnel visual with conversion % labels at each stage
- Interview round pass-rate & no-show-rate bar chart (`interview_round_stats.csv`)
- Matrix: Department × Stage candidate counts (conditional-formatted heatmap)
- Drop-off waterfall chart between stages

## Page 3 — Source Effectiveness (Recruitment Marketing ROI)
- Bar chart: Applications vs Hires by Source, sorted by conversion rate
- Scatter plot: Source (x = avg cost/effort proxy or volume, y = conversion rate, bubble size = hires) — "which channel gives best ROI"
- Table: Source × Avg Experience × Avg Expected CTC (candidate quality proxy)
- KPI card: Best-performing channel this quarter

## Page 4 — Recruiter Performance Scorecard
- Table/matrix: Recruiter Name, Team, Reqs Assigned, Reqs Filled, Fill Rate %, Avg TAT — conditionally formatted (green/amber/red per `TAT Status Color` measure)
- Bar chart: Fill Rate % by Recruiter, ranked
- Small multiples: Avg TAT trend per recruiting team over time
- Slicer: Region / Team

## Page 5 — Offers, Compensation & Diversity
- KPI cards: Offer Acceptance Rate, Avg Negotiation Gap, Avg Offer-to-Join Days
- Bar chart: Top Decline Reasons (`decline_reasons.csv`)
- Column chart: Offer Acceptance Rate by Department (surfacing weak spots)
- Stacked bar: Gender distribution across funnel stages (`diversity_by_stage.csv`)
- Box/violin-style visual (or scatter): Offered CTC vs Expected CTC distribution by level

---

## Interactivity & UX Polish
- Cross-filtering enabled between all visuals on a page; edit interactions to disable irrelevant cross-highlighting (e.g., KPI cards shouldn't be filterable targets).
- Bookmarks + a "Reset Filters" button (top-right, ghost icon).
- Tooltips: build custom tooltip pages showing requisition-level detail on hover over department/recruiter bars.
- Mobile layout configured for Page 1 (Executive Overview) at minimum.
- Consistent 8px-grid spacing; align every visual to the grid; no more than 5–6 visuals per page.
- Use bold, sparse color: reserve red/amber only for genuine alerts (TAT breach, low acceptance), everything else in navy/teal/grey.

## File Naming & Delivery
- `HR_Recruitment_Analytics.pbix` — the working Power BI file (import cleaned CSVs from `data/cleaned/`)
- Publish to Power BI Service as `HR Recruitment Analytics — FY24-25`, set up a scheduled refresh (if connected to a live DB) and row-level security by `region` if extending for multi-country use.
