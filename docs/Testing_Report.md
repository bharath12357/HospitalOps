# HospitalOps – Testing Report

All results below were produced by actually running the tests in the build environment (Linux, Python 3.13, Node 22) on 27 Nov 2026. Re-run them on your machine — your output is what counts.

## 1. Automated backend tests (pytest)
Command: `cd backend && python -m pytest -v`
Result: **32 passed** (≈3 s). Tests run against a temporary copy of the database.

| Group | Tests | What is verified |
|---|---|---|
| Authentication | 11 | registration success (no password/hash in response), duplicate email incl. different case → 409, admin self-registration → 403, input validation → 400, user login + `/me`, wrong password → 401, **admin account blocked on User Login & analyst blocked on Admin Login → 403**, HttpOnly + SameSite cookie, logout requires CSRF token and clears session, 7 protected endpoints return 401 without login, analyst gets 403 on admin-only actions |
| Backend APIs | 11 | health, all 12 KPIs present, department/date filters and invalid-date errors, 3 chart endpoints, patient create/update/view/delete + validation, search, admission creates bed occupancy & discharge releases it (KPIs change by exactly 1), appointment status rules, departments capacity, CSV and XLSX downloads |
| Data quality | 7 | no missing required values, no duplicate keys, valid foreign keys, no negative waiting times, discharge ≥ admission, occupied ≤ total beds and occupied + available = total, minimum record volumes, scores 1–5 |
| Analytics accuracy | 4 | SQL row counts = Pandas counts; API KPIs = Pandas calculations (occupancy formula, avg wait, avg LOS, completion %, satisfaction); **readmission rate in SQL view = Python flag (18.19 % = 18.19 %)**; analytics endpoint internal consistency |

## 2. SQL validation
- All 30 queries in `sql/basic|intermediate|advanced_queries.sql` executed without errors via `scripts/run_sql.py`.
- All 5 views return rows (`department_performance` 10, `monthly_admission_summary` 7, `bed_occupancy_summary` 10, `appointment_performance` 8, `hospital_kpi_summary` 1).
- `scripts/operations_analysis.py`: 6/6 SQL-vs-Python checks matched.

## 3. Excel workbook validation
The workbook was recalculated with LibreOffice and the KPI Dashboard formulas compared with the web API: Total admissions 8,631, occupancy 80.1 %, avg wait 47.8 min, avg LOS 3.41, completion 78.2 %, satisfaction 3.78, readmission 18.19 % — all identical.

## 4. Browser end-to-end run (Playwright, Chromium)
Both servers running (Flask :5000, Vite :5173). Steps and observed results:

| # | Check | Result |
|---|---|---|
| 1 | Open `/dashboard` while logged out | Redirected to `/login` ✓ |
| 2 | Admin credentials on User Login | "Administrator accounts must sign in from the Admin Login page." ✓ |
| 3 | Admin Login | Admin Dashboard, 12 KPI cards, charts rendered ✓ |
| 4 | Simulate new activity | Today's Admissions 45 → 48 ✓ |
| 5 | Department filter = Emergency | Total admissions changed to 3,218 ✓ |
| 6 | Patients / Admissions / Appointments | 15 rows per page with pagination ✓ |
| 7 | Departments, Analytics, Reports, Users, Profile | All load ✓ |
| 8 | Add patient with empty form | 3 validation messages ✓; valid form → "Patient created" ✓ |
| 9 | View patient summary | Modal with summary ✓ |
| 10 | Download Excel report | `hospitalops_kpi_summary_<date>.xlsx` downloaded ✓ |
| 11 | Logout (admin) | Back to `/admin/login` ✓ |
| 12 | Register new user → User Login | Redirect + login → Analyst Dashboard, no Users menu ✓ |
| 13 | Analyst opens `/users` | "Access denied" ✓ |
| 14 | Unknown URL | 404 page ✓ |
| 15 | Mobile width 390 px | No horizontal scroll ✓ |
| 16 | Console | No JavaScript errors (only the expected 401/403 network responses from steps 1–2) ✓ |

`npm run build` completes successfully (one informational chunk-size warning from Recharts, not an error).

## 5. Manual frontend checklist (do this on your PC)
- [ ] User Login: empty fields show errors; Show/Hide password toggles
- [ ] Register: mismatched passwords error; success message then redirect
- [ ] Admin Login with analyst account shows the portal error
- [ ] Dashboard: date filter, department filter, Reset, Refresh, auto-refresh toggle, updated time changes
- [ ] Alerts list shows departments above thresholds
- [ ] Patients: search "Mumbai", gender filter, next/prev page, add, edit, view
- [ ] Admissions (admin): New admission → bed count drops on Departments page; Discharge → bed returns
- [ ] Appointments: mark Completed without waiting time → error; with time → saved
- [ ] Reports: CSV opens in Excel; Excel file opens
- [ ] Stop Flask and click Refresh → "Cannot reach the server" message (error handling)
- [ ] Logout returns to the correct login page

## 6. Known limitations (honest)
- No automated frontend unit tests (Vitest) yet — covered by the scripted browser run and manual checklist.
- `daily_operations` holds generated daily snapshots; new admissions made in the app update live KPIs and bed status, but not past daily snapshots.
- Login has no rate limiting (acceptable for a local demo; add Flask-Limiter for production).
