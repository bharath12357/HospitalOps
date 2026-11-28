# HospitalOps – Project Report

**Title:** HospitalOps – Hospital Operations & Patient Analytics Platform
**Domain:** Healthcare Analytics · Business Intelligence · Full-Stack Analytics Application
**Data:** 100 % synthetic, generated for this project. No real hospital or patient is represented.

---

## 1. Abstract
HospitalOps is a web-based analytics platform that helps hospital administrators monitor admissions, emergency activity, bed occupancy, appointments, waiting times, length of stay, staffing, readmissions and patient satisfaction. A reproducible Python pipeline generates and cleans ten operational datasets (8,000 patients, ~8,600 admissions, 186 beds, 4,200 appointments, 1,800 feedback responses), which are loaded into a constrained SQLite database. A Flask REST API with secure session authentication, CSRF protection and role-based access serves 12 live KPIs, configurable alerts and analytics to a React dashboard. The same data feeds 30 SQL queries, an Excel workbook with live formulas, Matplotlib charts, and Power BI / Tableau dashboards. Automated tests (32 pytest cases) confirm that SQL, Python, Excel and API calculations agree.

## 2. Introduction
Hospitals generate large volumes of operational data but often analyse it in disconnected spreadsheets, delaying decisions about beds, staff and patient flow. Business-intelligence tools and lightweight web applications can turn this data into timely indicators. This project demonstrates the end-to-end work of a data/BI analyst: data generation and cleaning, relational modelling, SQL, Python analysis, dashboard development, and reporting.

## 3. Problem statement
Administrators need a single, trustworthy view of hospital operations that answers: *Where are beds running out? Which departments keep patients waiting? How many patients return within 30 days? How reliable is outpatient scheduling? How satisfied are patients?* — with filters by date and department and without manual spreadsheet consolidation.

## 4. Objectives
1. Generate realistic, reproducible synthetic operational data with valid relationships.
2. Clean and validate data and document data quality.
3. Design a normalised SQLite schema with constraints, indexes and analytical views.
4. Write 30 SQL queries from basic aggregation to window functions.
5. Build a secure Flask API (auth, roles, CSRF, pagination, filters).
6. Build a responsive React dashboard with 12 KPIs, 8 charts, alerts and auto-refresh.
7. Produce Excel, Power BI and Tableau reporting.
8. Validate every metric with automated tests.

## 5. Existing system
Typical small-hospital practice: department-level Excel sheets and paper registers, monthly manual reports, no common KPI definitions (e.g. readmission counted differently by each department), no real-time view of beds, no access control on shared files.

## 6. Proposed system
A centralised database with one definition per KPI, a web dashboard refreshed every 60 seconds (simulated), self-service filters, exports for further analysis, and BI dashboards for management reporting — with authentication and separate Admin and Analyst portals.

## 7. System architecture
Three tiers: **data layer** (CSV pipeline → SQLite), **application layer** (Flask Blueprints: auth, dashboard, patients, admissions, appointments, departments, analytics, reports; `analytics_service.py` holds all KPI SQL), **presentation layer** (React SPA via Vite; Axios client; Recharts). BI tools read the cleaned CSVs / Excel workbook. See the Mermaid diagram in README.md.

## 8. Functional requirements
- FR1 Register analyst accounts; admins cannot self-register.
- FR2 Separate Admin and User login pages; reject accounts on the wrong portal.
- FR3 Logout; session expiry after 8 hours.
- FR4 Dashboard with 12 KPIs, 8 charts, date/department filters, refresh, auto-refresh, timestamp, alerts.
- FR5 Patient list with search, filters, pagination, add, edit, summary; admin delete.
- FR6 Admission list with filters; admin create (auto bed assignment) and discharge.
- FR7 Appointment list with filters; create and update.
- FR8 Department scorecards; analytics page; CSV/Excel report downloads.
- FR9 Admin-only user list and activity simulation.

## 9. Non-functional requirements
- **Security:** hashed passwords (Werkzeug PBKDF2/scrypt), HttpOnly SameSite cookies, Secure flag configurable for HTTPS, CSRF tokens, parameterised SQL, minimal patient fields, no secrets in code (`.env`).
- **Performance:** all dashboard endpoints respond in < 100 ms on ~25k rows thanks to indexes.
- **Usability:** responsive layout (phone to desktop), clear validation and error messages.
- **Reliability:** database CHECK constraints prevent impossible data; consistent JSON errors.
- **Maintainability:** modular Blueprints, service layer, tests; reproducible data (seed 42).
- **Cost:** only free and open-source tools.

## 10. Modules
1. Data generation (`generate_data.py`) – capacity-aware admission simulation.
2. Data cleaning (`clean_data.py`).
3. Database & SQL (`schema.sql`, `views.sql`, query files, `import_data.py`).
4. Authentication & authorisation (`routes/auth.py`, `helpers.py`).
5. Operational management (patients, admissions, appointments, departments).
6. Analytics & alerts (`analytics_service.py`, dashboard/analytics routes).
7. Reporting (reports route, `export_excel.py`, `create_charts.py`).
8. Frontend UI (React pages & components).
9. BI dashboards (Power BI, Tableau guides).
10. Testing (pytest suite).

## 11. Database design
11 tables: `users`, `departments`, `patients`, `beds`, `admissions`, `appointments`, `staff`, `staff_shifts`, `discharges`, `patient_feedback`, `daily_operations`.
- `departments` is the hub dimension (1-to-many to beds, admissions, appointments, staff, feedback, daily_operations, discharges).
- `patients` 1-to-many admissions, appointments, feedback, discharges.
- `admissions` 1-to-0..1 `discharges`; `staff` 1-to-many `staff_shifts`.
- Constraints: e.g. `discharge_date >= admission_date`; status/discharge consistency; `occupied_beds <= total_beds`; `occupied + available = total`; `satisfaction_score BETWEEN 1 AND 5`; unique case-insensitive email.
- 12 indexes on foreign keys and date columns, including `(patient_id, admission_date)` for the readmission self-lookup.
- Dates are ISO-8601 text so SQLite `date()`, `strftime()` and `julianday()` work.

## 12. Data cleaning methodology
Load → profile missing values (expected nulls such as discharge date for current inpatients are documented) → fill missing city with "Unknown" → remove exact and primary-key duplicates (15 patients, 12 appointments, 8 feedback rows injected for practice) → standardise gender text → parse dates → check business rules → drop orphan foreign keys (none found) → flag IQR outliers without deleting plausible extremes → add calculated columns → export. Every step is logged to `reports/data_quality_report.md`.

## 13. SQL methodology
Basic aggregations (COUNT, AVG, GROUP BY, CASE age bands) → intermediate joins and conditional aggregation (`SUM(condition)`), date functions (`strftime`, `date(..., '-29 days')`) → advanced CTEs, window functions (`RANK`, `DENSE_RANK`, `NTILE`, `LAG`, running `SUM() OVER`), correlated `EXISTS` for readmissions, comparison against hospital averages with `CROSS JOIN`. Views encapsulate reusable KPI logic.

## 14. Python analytics methodology
Pandas for profiling and group-bys, NumPy for vectorised checks and correlation, Matplotlib for eight static charts. `operations_analysis.py` re-computes KPIs in Pandas and compares them with SQL — a reconciliation step analysts use to build trust in numbers.

## 15. Power BI report
Star schema with `admissions` as the main fact table, `departments`, `patients` and a DAX `DateTable` as dimensions; 16 DAX measures; four pages (Executive Overview, Hospital Operations, Appointment Analytics, Patient Experience) with date, department, admission-type and appointment-status slicers. Steps in `powerbi/PowerBI_Instructions.md`. (The PBIX is built by the student; not auto-generated.)

## 16. Tableau report
Relationship model on the cleaned CSVs; calculated fields for Bed Occupancy %, Average Waiting Time, Average LOS, Appointment Completion Rate, Readmission Rate; three dashboards (Hospital Performance, Bed & Resource Utilization, Patient Experience) with cross-filtering; publishable to Tableau Public because data is synthetic.

## 17. Excel report
`HospitalOps_Analytics_Report.xlsx`: 10 sheets, Excel Tables for filtering/PivotTables, formulas (COUNTIF, AVERAGEIF, SUM, IFERROR, running totals), conditional formatting (threshold fills, data bars, colour scales) and native bar/line/pie charts. Formula results were verified to equal the API values.

## 18. Testing
32 automated pytest tests (authentication, APIs, data quality, analytics accuracy), SQL execution checks, Excel recalculation check and a 16-step scripted browser run. Details in `docs/Testing_Report.md`.

## 19. Results
Default dataset (180 days ending 27 Nov 2026): 8,000 patients, 8,631 admissions, 8,482 discharges, 186 beds at 80.1 % occupancy, average admission wait 47.8 min, average LOS 3.41 days, appointment completion 78.2 %, satisfaction 3.78/5, 30-day readmission 18.19 %. The dashboard raised 8 alerts, highlighting Emergency (occupancy, waiting time, satisfaction) and Orthopedics (25.6 % cancellations). SQL, Python, Excel and API figures matched exactly.

## 20. Conclusion
HospitalOps shows how a consistent data model and shared KPI definitions let the same numbers flow from SQL to a web dashboard, Excel, Power BI and Tableau. The project covers the full analyst workflow — data preparation, modelling, analysis, visualisation, security-aware application development and validation — using only free tools.

## 21. Future scope
Demand forecasting, staffing optimisation, notification channels for alerts, admin user management, Docker deployment, PostgreSQL support, frontend unit tests with CI, and integration of Synthea clinical encounters for condition-level analysis.
