# HospitalOps – Resume & Interview Preparation

> Always describe this as a **portfolio project on synthetic data**. Never claim real hospital deployment, real patient data, or production real-time integration.

## A. Resume project title
**HospitalOps – Hospital Operations & Patient Analytics Platform** | Python, SQL, Flask, React, Power BI, Tableau, Excel

## B. Resume bullet points
- Built a full-stack healthcare operations analytics platform (Flask REST API + React/Recharts) delivering 12 live KPIs, 8 interactive charts and threshold-based alerts over ~25,000 synthetic records, with separate admin/analyst portals and role-based access.
- Designed a constrained SQLite schema (11 tables, 12 indexes, 5 views) and wrote 30 SQL queries using CTEs and window functions (RANK, LAG, NTILE, running totals) to analyse bed occupancy, length of stay, waiting times and 30-day readmissions.
- Developed a reproducible Python (Pandas/NumPy) pipeline that generates, cleans and validates 10 operational datasets; reconciled KPIs across SQL, Python, Excel formulas and the API with 32 automated pytest tests.
- Produced management reporting in Power BI (star schema, 16 DAX measures, 4 pages), Tableau Public (3 dashboards) and a 10-sheet Excel workbook with formulas, conditional formatting and charts.

## C. LinkedIn project description
I built **HospitalOps**, a hospital operations analytics platform, to practise the complete data-analyst workflow. A Python pipeline generates and cleans synthetic hospital data (patients, admissions, beds, appointments, staff, feedback), which flows into a SQLite database, 30 SQL analyses, a secure Flask + React dashboard with live-style KPIs and alerts, an Excel report, and Power BI/Tableau dashboards. Highlights: capacity-aware data simulation, a consistent 30-day readmission definition, CSRF-protected session auth with separate admin and user logins, and automated tests proving SQL, Python and Excel numbers match. All data is synthetic. #DataAnalytics #HealthcareAnalytics #SQL #Python #PowerBI #Tableau #React #Flask

## D. GitHub repository description
Hospital operations & patient analytics platform (synthetic data): Python data pipeline, SQLite + 30 SQL queries, Flask API with admin/user auth, React dashboard, Excel, Power BI & Tableau guides, pytest.

## E. Technical skills demonstrated
Python (Pandas, NumPy, Matplotlib, openpyxl) · SQL (joins, CTEs, window functions, views, constraints, indexing) · data cleaning & validation · KPI design · Flask REST APIs, sessions, CSRF, RBAC, password hashing · React (hooks, context, routing, Axios, Recharts), responsive CSS · Excel (tables, formulas, conditional formatting, PivotTables) · Power BI (star schema, DAX) · Tableau (relationships, calculated fields, dashboards) · pytest · Git/GitHub.

## F. Two-minute explanation
"HospitalOps is a portfolio project that answers a hospital administrator's daily questions: how full are our beds, where are patients waiting, how many come back within 30 days, and how satisfied they are. Because real patient data is confidential, I wrote a Python generator with a fixed seed that simulates six months of operations — admissions are only accepted when a bed is free, so occupancy never exceeds capacity. A cleaning script validates the data, removes duplicates, checks foreign keys and adds calculated columns like a 30-day readmission flag. The data is loaded into SQLite with constraints and views, and I wrote 30 SQL queries, including window functions. On top, a Flask API with hashed passwords, session cookies, CSRF protection and separate admin and analyst logins serves a React dashboard with 12 KPIs, charts, filters, alerts and a 60-second refresh. I also built an Excel workbook, Power BI and Tableau dashboards, and 32 pytest tests that confirm SQL, Python and the API give identical numbers. For example, the data showed Emergency at about 95 % occupancy with the longest waits and lowest satisfaction."

## G. Five-minute explanation (structure)
1. **Problem (30 s):** fragmented operational data; need common KPI definitions.
2. **Data (60 s):** why synthetic; Synthea lacks operations metrics; generator design (seed, 180-day window, capacity simulation, department-specific patient pools, deliberate dirty rows); cleaning steps and data-quality report.
3. **Database & SQL (60 s):** 11 tables, constraints that make impossible data impossible, indexes; examples — readmission EXISTS query, MoM growth with LAG, efficiency ranking with DENSE_RANK.
4. **Application (75 s):** Flask Blueprints + service layer; security (hashing, HttpOnly/SameSite cookies, CSRF header, session fixation protection, RBAC, separate portals); React dashboard (filters, auto-refresh, alerts with configurable thresholds, simulate button doing real inserts); CRUD pages with validation; CSV/Excel exports.
5. **BI & Excel (45 s):** star schema + DAX in Power BI; Tableau calculated fields; Excel formulas verified against API.
6. **Validation & insights (30 s):** 32 tests; insights (ED bottleneck, Orthopedics cancellations, wait-satisfaction correlation −0.33); next steps (forecasting, CI, deployment).

## H. 30 technical interview questions

**SQL**
1. *How do you calculate 30-day readmission in SQL?* — For each discharged admission, `EXISTS` another admission of the same patient where `julianday(r.admission_date) - julianday(a.discharge_date) BETWEEN 1 AND 30`; rate = SUM(flag)/COUNT(discharged). Indexed on `(patient_id, admission_date)`.
2. *WHERE vs HAVING?* — WHERE filters rows before grouping; HAVING filters groups after aggregation.
3. *RANK vs DENSE_RANK vs ROW_NUMBER?* — RANK leaves gaps after ties, DENSE_RANK doesn't, ROW_NUMBER gives unique numbers regardless of ties.
4. *How did you compute month-over-month growth?* — CTE of monthly counts, then `LAG(admissions) OVER (ORDER BY month)` and `(curr - prev)/prev`.
5. *Why use a CTE?* — Readability and reuse of intermediate results; e.g. separate admissions and feedback aggregates before joining to avoid row multiplication.
6. *Why LEFT JOIN departments to admissions in Q5?* — So departments with zero admissions still appear with 0.
7. *What indexes did you add and why?* — On foreign keys and date columns used in filters/joins; composite `(patient_id, admission_date)` for readmission lookups.
8. *How do you avoid SQL injection in Flask?* — Parameterised queries with `?` placeholders; column names come only from internal constants, never user input.

**Python / data cleaning**
9. *Which cleaning steps did you perform?* — Missing-value profiling, duplicate removal by full row and primary key, text standardisation, date parsing, business-rule checks, FK validation, IQR outlier flags, calculated columns.
10. *Why flag outliers instead of deleting them?* — Long waits/LOS are plausible and operationally important; deleting would bias averages downward.
11. *How did you make the data reproducible?* — `numpy.random.default_rng(42)` and a configurable end date; same inputs → identical files.
12. *How did you guarantee occupied beds ≤ capacity?* — Simulation keeps an occupancy matrix per department-day and rejects an admission if any day of its stay is full.
13. *Difference between `merge` and `concat` in Pandas?* — merge joins on keys (like SQL JOIN); concat stacks frames along an axis.
14. *How did you validate your numbers?* — Recomputed KPIs in Pandas and compared with SQL views and API outputs in tests; Excel formulas recalculated and compared.

**Healthcare KPIs**
15. *How is bed occupancy calculated?* — Occupied beds ÷ total beds × 100; current snapshot from bed status, trend from daily snapshots.
16. *Average length of stay?* — Mean of (discharge date − admission date) for discharged patients only; current inpatients are excluded because their stay is incomplete.
17. *Appointment completion rate?* — Completed ÷ (Completed + Cancelled + No-Show); future scheduled appointments are excluded.
18. *Why does a high readmission rate matter?* — It can signal premature discharge or poor follow-up and increases cost; hospitals track it as a quality metric.

**Database design**
19. *Why is there a separate discharges table?* — Gives a clean fact table of completed stays for discharge trends and BI; one-to-zero-or-one with admissions (UNIQUE admission_id).
20. *What CHECK constraints did you use?* — Date order, status/discharge consistency, score range, non-negative waits, occupied ≤ total, occupied + available = total.
21. *Why store dates as TEXT in SQLite?* — SQLite has no native date type; ISO-8601 text sorts correctly and works with date functions.

**Flask**
22. *How does authentication work?* — Login verifies a Werkzeug hash, clears and re-creates the session (prevents fixation), stores user id/role in a signed HttpOnly cookie, and returns a CSRF token.
23. *How is CSRF prevented?* — A random token per session must be sent in the `X-CSRF-Token` header for every POST/PUT/DELETE; compared with `hmac.compare_digest`. SameSite=Lax adds defence.
24. *How did you implement roles and separate logins?* — Decorators `login_required` / `role_required('admin')`; login takes a `portal` value and rejects admins on the user portal and analysts on the admin portal.
25. *How are errors kept consistent?* — Custom `ApiError` plus handlers for 404/405/500 all return `{"success": false, "error": ...}`.

**React**
26. *How does the frontend know who is logged in?* — `AuthContext` calls `/api/auth/me` on load, stores user + CSRF token; `ProtectedRoute` redirects to login if absent.
27. *How does auto-refresh work?* — `setInterval` in `useEffect` every 60 s calling the loader with the latest filters via a ref; cleared on unmount or when toggled off.
28. *Why use a Vite proxy?* — Browser sees one origin, so cookies work with SameSite and no CORS complexity in development.

**Power BI / Tableau / Excel**
29. *Explain your star schema and a DAX measure.* — Admissions fact linked to departments, patients and DateTable dimensions; `Bed Occupancy % = DIVIDE([Occupied Beds], COUNTROWS(beds))` — DIVIDE avoids divide-by-zero.
30. *Tableau relationships vs joins; Excel PivotTable steps?* — Relationships keep tables separate and aggregate at the right level, avoiding duplication; joins flatten tables first. Pivot: Insert → PivotTable from `tblAdmissions`, rows department, values count of admission_id, filter by month.

## I. 10 business-analyst questions (hospital operations)
1. *Which department is the biggest bottleneck?* — Emergency: ~95 % average occupancy, longest wait (~68 min), lowest satisfaction (3.28). Recommend fast-track for low-acuity patients and earlier bed requests to wards.
2. *What would you recommend for high cancellations in Orthopedics (~26 %)?* — Reminder calls/SMS 48 h before, easy online rescheduling, overbooking slots based on historical cancellation rate.
3. *Why track occupancy above 85 %?* — Above ~85 % hospitals lose surge capacity, causing ED boarding and longer waits; it's a common operational warning level.
4. *How would you reduce readmissions?* — Analyse readmissions by department and discharge type, follow-up calls within 72 h, discharge education, early outpatient appointments.
5. *Is lower length of stay always better?* — No; must be balanced against readmission rate and outcomes. Look at LOS and readmission together.
6. *How do waiting times relate to satisfaction?* — Negative correlation (≈ −0.33 here); reducing waits is a lever for experience scores.
7. *How would you staff for weekday peaks?* — Admissions are higher on weekdays; align nurse rosters and discharge planning to weekday demand, monitor with daily operations data.
8. *Which KPIs would you show a CEO?* — Occupancy, ED wait, LOS, readmission rate, satisfaction, appointment completion — each with trend and target.
9. *How do you make sure everyone uses the same KPI definition?* — Define once (SQL view / DAX measure / service function), document it, and test reconciliation across tools.
10. *What extra data would improve the analysis?* — Acuity/triage level, discharge time of day, cost data, staff-to-patient ratios per shift, diagnosis groups.

## J. Demo script (≈ 6 minutes)
1. **Intro (20 s):** "HospitalOps, a hospital operations analytics platform on synthetic data."
2. **User Login (40 s):** show User and Admin tabs; try admin email on User Login → portal error; register a new analyst; log in → Analyst Dashboard (no Users menu).
3. **Admin Login (20 s):** log out, sign in on Admin Login.
4. **Dashboard (90 s):** KPIs, alerts (Emergency occupancy & waits, Orthopedics cancellations); filter Emergency + last month; Reset; click **Simulate new activity** → Today's Admissions increases; mention 60-s auto-refresh.
5. **Operations (60 s):** Patients search "Pune", view summary; Admissions → new admission (beds drop) → discharge; Appointment update with validation.
6. **Analytics & Reports (40 s):** efficiency ranking table, occupancy trend; download an Excel report.
7. **Behind the scenes (60 s):** VS Code — schema constraints, one advanced SQL query, `analytics_service.py`; run `pytest` (32 passed).
8. **BI (40 s):** Power BI Executive Overview and a Tableau dashboard.
9. **Close (10 s):** insights + next steps (forecasting, deployment).
