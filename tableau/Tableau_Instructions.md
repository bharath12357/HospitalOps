# HospitalOps – Tableau Public Dashboard Guide

> **Honest note:** this repository does **not** include a `.twbx` workbook — Tableau files must be built in the Tableau application. Follow these steps in the free **Tableau Public** desktop app and save the workbook as `tableau\HospitalOps_Dashboards.twbx`. Data is 100 % synthetic.

Time needed: about 60 minutes for all three dashboards (build at least Dashboard 1 if short on time).

---

## 1. Install
Download **Tableau Public** (free) from https://public.tableau.com/ → *Create* → *Download the app*. Create a free Tableau Public account (needed to save).

## 2. Import data
1. Open Tableau Public → **Connect → To a File → Text file** → choose `D:\HospitalOps\data\processed\admissions.csv`.
2. Drag more files from the left panel onto the canvas to create **relationships** (the "noodle" model – not joins):

| Left table | Right table | Field pair |
|---|---|---|
| admissions | departments | department_id = department_id |
| admissions | patients | patient_id = patient_id |
| departments | beds | department_id = department_id |
| departments | appointments | department_id = department_id |
| departments | patient_feedback | department_id = department_id |
| departments | staff | department_id = department_id |
| departments | daily_operations | department_id = department_id |

3. Check data types in the data grid: click the icon above each date column → **Date**.
4. Alternative: **Microsoft Excel** connector → `data\exports\HospitalOps_Analytics_Report.xlsx` (sheets already include department names).

## 3. Calculated fields
**Analysis → Create Calculated Field**:

```
// Bed Occupancy %
SUM(IF [Bed Status] = "Occupied" THEN 1 ELSE 0 END) / COUNT([Bed Id])

// Avg Daily Occupancy %   (from daily_operations)
SUM([Occupied Beds]) / SUM([Total Beds (Daily Operations)])

// Average Waiting Time
AVG([Waiting Time Minutes])

// Average Length of Stay
AVG(IF [Admission Status] = "Discharged" THEN [Length Of Stay] END)

// Appointment Completion Rate
SUM(IF [Appointment Status] = "Completed" THEN 1 ELSE 0 END)
/ SUM(IF [Appointment Status] = "Completed" OR [Appointment Status] = "Cancelled"
         OR [Appointment Status] = "No-Show" THEN 1 ELSE 0 END)

// Readmission Rate   (readmitted_30d = 1 when re-admitted 1-30 days after discharge)
SUM(IF [Admission Status] = "Discharged" THEN [Readmitted 30D] END)
/ SUM(IF [Admission Status] = "Discharged" THEN 1 END)
```
Right-click each % field → **Default Properties → Number Format → Percentage, 1 decimal**. (Field names show with Tableau's capitalization; pick them from the autocomplete list.)

## 4. Worksheets (one chart per sheet)
| Sheet | Build |
|---|---|
| KPI Admissions | Drag `admissions (Count)` to **Text** → format large font |
| Dept Admissions | Rows `Department Name`, Columns `admissions (Count)`, sort descending, Color = count |
| Monthly Trend | Columns `MONTH(Admission Date)` (continuous), Rows `admissions (Count)`, Color `Admission Type` |
| Demographics | Columns `Age Group`, Rows `patients (Count)`, Color `Gender` |
| Dept Ranking | Rows `Department Name`, Text `RANK(AVG([Satisfaction Score]))` + `Average Length of Stay` |
| Occupancy % | Rows `Department Name`, Columns `Bed Occupancy %`, add **Reference Line** constant 0.85 |
| Available Beds | Text `SUM(IF [Bed Status]="Available" THEN 1 END)` |
| Daily Occupancy | Columns `Snapshot Date` (exact date, continuous), Rows `Avg Daily Occupancy %` |
| Staff | Rows `Department Name`, Columns `staff (Count)`, Color `Staff Role` (stacked bar) |
| LOS | Columns `Department Name`, Rows `Average Length of Stay` |
| Waiting Time | Columns `Department Name`, Rows `Average Waiting Time`, reference line 60 |
| Appointment Status | Marks = **Pie**, Color `Appointment Status`, Angle `appointments (Count)` |
| Satisfaction | Rows `Department Name`, Columns `AVG(Satisfaction Score)` |
| Feedback Dist | Columns `Satisfaction Score` (dimension), Rows `patient_feedback (Count)` |
| Readmission Trend | Columns `MONTH(Discharge Date)`, Rows `Readmission Rate` |

## 5. Dashboards
**Dashboard → New Dashboard**, size **Automatic** or 1366×768. Drag sheets from the left panel. Add a **Text** object title: *"HospitalOps – … (synthetic data)"*.

- **Dashboard 1 – Hospital Performance:** KPI Admissions, Dept Admissions, Monthly Trend, Demographics, Dept Ranking.
- **Dashboard 2 – Bed & Resource Utilization:** Occupancy %, Available Beds, Daily Occupancy, Staff, LOS.
- **Dashboard 3 – Patient Experience:** Waiting Time, Appointment Status, Satisfaction, Feedback Dist, Readmission Trend.

## 6. Filters
On a chart: right-click `Department Name` in the Filters shelf → **Show Filter** → in the filter menu (▼) → **Apply to Worksheets → All Using Related Data Sources**. Do the same for `Admission Date` (Range of dates) and `Admission Type`. On a dashboard select a chart → click the funnel icon **Use as Filter** for click-to-filter.

## 7. Tooltips
Click **Tooltip** on the Marks card → write e.g. `<Department Name>: <AGG(Bed Occupancy %)> occupied`. Drag extra fields onto Tooltip to include them.

## 8. Formatting
**Format → Workbook**: font Segoe UI / Tableau Book; navy `#13315C` as primary color; remove gridlines (**Format → Lines → Grid lines: None**); show labels on bar charts.

## 9. Save locally
Tableau Public saves to the cloud by default. To keep a local copy: **File → Save to Tableau Public As…** (required), then **File → Export Packaged Workbook** (if available in your version) → `D:\HospitalOps\tableau\HospitalOps_Dashboards.twbx`. Screenshots → `screenshots\tableau_dashboard1.png`.

## 10. Publish to Tableau Public
1. **File → Save to Tableau Public As…** → sign in → name *HospitalOps – Synthetic Hospital Operations Analytics*.
2. In the browser that opens, add a description that clearly says **"All data is synthetic; not a real hospital."**
3. Copy the link into `README.md` (Tableau section).

> Everything you publish on Tableau Public is visible to anyone. This project contains only generated fictitious data, so it is safe to publish — never publish real patient data.
