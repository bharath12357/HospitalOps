"""
HospitalOps - Excel analytics workbook (openpyxl)
=================================================
Creates data/exports/HospitalOps_Analytics_Report.xlsx with 10 worksheets,
Excel tables (filter-ready, pivot-ready), live formulas, conditional
formatting and native Excel charts. Data comes from data/hospitalops.db.

Run:  python scripts\\export_excel.py
"""
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "hospitalops.db"
OUT = ROOT / "data" / "exports" / "HospitalOps_Analytics_Report.xlsx"
NAVY = "0B2545"
HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
TITLE_FONT = Font(bold=True, size=16, color=NAVY)


def write_table(ws, df, name, start_row=1, style="TableStyleMedium2"):
    """Write a DataFrame as a formatted Excel Table (supports filters & PivotTables)."""
    for j, col in enumerate(df.columns, start=1):
        ws.cell(row=start_row, column=j, value=col)
    for i, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for j, val in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=None if pd.isna(val) else val)
    end = f"{get_column_letter(len(df.columns))}{start_row + len(df)}"
    tab = Table(displayName=name, ref=f"A{start_row}:{end}")
    tab.tableStyleInfo = TableStyleInfo(name=style, showRowStripes=True)
    ws.add_table(tab)
    for j, col in enumerate(df.columns, start=1):
        width = max(len(str(col)), *(len(str(v)) for v in df.iloc[:200, j - 1])) if len(df) else len(col)
        ws.column_dimensions[get_column_letter(j)].width = min(max(width + 2, 10), 32)
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)
    return start_row + len(df)


def col_of(df, name):
    return get_column_letter(list(df.columns).index(name) + 1)


def main():
    conn = sqlite3.connect(DB)
    q = lambda sql: pd.read_sql_query(sql, conn)
    patients = q("SELECT patient_id, age, age_group, gender, city, registration_date FROM patients")
    admissions = q(f"""SELECT a.admission_id, a.patient_id, d.department_name, a.admission_date, a.discharge_date,
        strftime('%Y-%m', a.admission_date) AS admission_month, a.admission_type, a.admission_status,
        a.length_of_stay, a.waiting_time_minutes, a.discharge_type,
        CASE WHEN a.admission_status = 'Discharged' AND EXISTS (SELECT 1 FROM admissions r
             WHERE r.patient_id = a.patient_id
             AND julianday(r.admission_date) - julianday(a.discharge_date) BETWEEN 1 AND 30) THEN 1
             WHEN a.admission_status = 'Discharged' THEN 0 END AS readmitted_30d
        FROM admissions a JOIN departments d USING (department_id) ORDER BY a.admission_id""")
    appointments = q("""SELECT a.appointment_id, a.patient_id, d.department_name, a.appointment_date,
        strftime('%Y-%m', a.appointment_date) AS appointment_month, a.appointment_status, a.waiting_time_minutes
        FROM appointments a JOIN departments d USING (department_id) ORDER BY a.appointment_id""")
    beds = q("""SELECT d.department_name, COUNT(*) AS total_beds, SUM(b.bed_status='Occupied') AS occupied_beds
        FROM beds b JOIN departments d USING (department_id) GROUP BY d.department_id ORDER BY d.department_id""")
    depts = q("SELECT * FROM department_performance ORDER BY department_id")
    staff = q("""SELECT s.staff_id, d.department_name, s.staff_role, s.employment_status,
        COALESCE(SUM(sh.hours_worked), 0) AS hours_last_28_days, COUNT(sh.shift_id) AS shifts_last_28_days
        FROM staff s JOIN departments d USING (department_id) LEFT JOIN staff_shifts sh USING (staff_id)
        GROUP BY s.staff_id ORDER BY s.staff_id""")
    feedback = q("""SELECT f.feedback_id, f.patient_id, d.department_name, f.feedback_date,
        strftime('%Y-%m', f.feedback_date) AS feedback_month, f.satisfaction_score
        FROM patient_feedback f JOIN departments d USING (department_id) ORDER BY f.feedback_id""")
    monthly = q("""SELECT m.month, m.admissions, m.emergency_admissions, m.scheduled_admissions, m.avg_wait_min,
        (SELECT COUNT(*) FROM discharges WHERE strftime('%Y-%m', discharge_date) = m.month) AS discharges,
        (SELECT ROUND(AVG(satisfaction_score), 2) FROM patient_feedback WHERE strftime('%Y-%m', feedback_date) = m.month) AS avg_satisfaction
        FROM monthly_admission_summary m ORDER BY m.month""")
    conn.close()

    wb = Workbook()
    # ---------------- 1. Overview ----------------
    ws = wb.active
    ws.title = "Overview"
    ws["A1"] = "HospitalOps - Hospital Operations & Patient Analytics Report"
    ws["A1"].font = TITLE_FONT
    rows = [
        ("Generated", datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Data", "100% SYNTHETIC / FICTITIOUS data generated by scripts/generate_data.py. Not a real hospital."),
        ("Purpose", "Educational & portfolio demonstration. No medical advice."),
        ("Readmission rule", "Discharged admission followed by another admission of the same patient within 1-30 days."),
        ("", ""),
        ("Sheet", "Contents"),
        ("Patients", "Patient table (filter/pivot ready)"),
        ("Admissions", "Admission table incl. readmitted_30d flag"),
        ("Appointments", "Appointment table"),
        ("Bed Occupancy", "Current beds per department with occupancy formulas + chart"),
        ("Departments", "Department scorecard with conditional formatting"),
        ("Staff", "Staff list with hours worked (last 28 days)"),
        ("Patient Satisfaction", "Feedback records + score distribution formulas + chart"),
        ("Monthly Summary", "Monthly admissions/discharges + trend chart"),
        ("KPI Dashboard", "All headline KPIs as live Excel formulas"),
    ]
    for i, (k, v) in enumerate(rows, start=3):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=v)
    for c in ("A8", "B8"):
        ws[c].font, ws[c].fill = HEAD_FONT, HEAD_FILL
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 95

    # ---------------- 2-4. data sheets ----------------
    write_table(wb.create_sheet("Patients"), patients, "tblPatients")
    ws_a = wb.create_sheet("Admissions")
    write_table(ws_a, admissions, "tblAdmissions")
    ws_ap = wb.create_sheet("Appointments")
    write_table(ws_ap, appointments, "tblAppointments")

    # ---------------- 5. Bed Occupancy ----------------
    ws = wb.create_sheet("Bed Occupancy")
    last = write_table(ws, beds, "tblBeds")
    ws["D1"], ws["E1"] = "available_beds", "occupancy_pct"
    for r in range(2, last + 1):
        ws[f"D{r}"] = f"=B{r}-C{r}"
        ws[f"E{r}"] = f"=IFERROR(C{r}/B{r},0)"
        ws[f"E{r}"].number_format = "0.0%"
    for c in ("D1", "E1"):
        ws[c].font, ws[c].fill = HEAD_FONT, HEAD_FILL
    ws.column_dimensions["D"].width = ws.column_dimensions["E"].width = 16
    tr = last + 1
    ws[f"A{tr}"] = "TOTAL"
    ws[f"A{tr}"].font = Font(bold=True)
    ws[f"B{tr}"], ws[f"C{tr}"], ws[f"D{tr}"] = f"=SUM(B2:B{last})", f"=SUM(C2:C{last})", f"=SUM(D2:D{last})"
    ws[f"E{tr}"] = f"=C{tr}/B{tr}"
    ws[f"E{tr}"].number_format = "0.0%"
    ws.conditional_formatting.add(f"E2:E{last}", CellIsRule(operator="greaterThan", formula=["0.85"],
                                  fill=PatternFill("solid", fgColor="F8C9CC"), font=Font(color="9C0006", bold=True)))
    ws.conditional_formatting.add(f"C2:C{last}", DataBarRule(start_type="min", end_type="max", color="2A6F97"))
    ch = BarChart()
    ch.type, ch.title, ch.y_axis.title = "bar", "Occupied vs available beds", "Beds"
    ch.grouping, ch.overlap = "stacked", 100
    ch.add_data(Reference(ws, min_col=3, min_row=1, max_row=last), titles_from_data=True)
    ch.add_data(Reference(ws, min_col=4, min_row=1, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=last))
    ch.height, ch.width = 9, 18
    ws.add_chart(ch, "G2")

    # ---------------- 6. Departments ----------------
    ws = wb.create_sheet("Departments")
    last = write_table(ws, depts, "tblDepartments")
    occ_c, sat_c, wait_c = col_of(depts, "occupancy_pct"), col_of(depts, "avg_satisfaction"), col_of(depts, "avg_wait_min")
    ws.conditional_formatting.add(f"{occ_c}2:{occ_c}{last}", ColorScaleRule(
        start_type="num", start_value=60, start_color="E3F4F1", mid_type="num", mid_value=85, mid_color="FFF2CC",
        end_type="num", end_value=100, end_color="F8C9CC"))
    ws.conditional_formatting.add(f"{sat_c}2:{sat_c}{last}", CellIsRule(operator="lessThan", formula=["3.5"],
                                  fill=PatternFill("solid", fgColor="F8C9CC")))
    ws.conditional_formatting.add(f"{wait_c}2:{wait_c}{last}", CellIsRule(operator="greaterThan", formula=["60"],
                                  fill=PatternFill("solid", fgColor="FCE4D6")))
    ch = BarChart()
    ch.title, ch.y_axis.title = "Admissions by department", "Admissions"
    ch.add_data(Reference(ws, min_col=list(depts.columns).index("admissions") + 1, min_row=1, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=2, max_row=last))
    ch.height, ch.width = 9, 20
    ws.add_chart(ch, f"A{last + 3}")

    # ---------------- 7. Staff ----------------
    ws = wb.create_sheet("Staff")
    last = write_table(ws, staff, "tblStaff")
    ws["I1"], ws["J1"] = "Role", "Staff count"
    for c in ("I1", "J1"):
        ws[c].font, ws[c].fill = HEAD_FONT, HEAD_FILL
    for i, role in enumerate(["Doctor", "Nurse", "Technician", "Administrative"], start=2):
        ws[f"I{i}"] = role
        ws[f"J{i}"] = f'=COUNTIF(C2:C{last},I{i})'
    ws["I7"], ws["J7"] = "Total hours", f"=SUM(E2:E{last})"
    ws["I8"], ws["J8"] = "Avg hours / staff", f"=AVERAGE(E2:E{last})"
    ws["J8"].number_format = "0.0"
    ws.column_dimensions["I"].width = 18

    # ---------------- 8. Patient Satisfaction ----------------
    ws = wb.create_sheet("Patient Satisfaction")
    last = write_table(ws, feedback, "tblFeedback")
    ws["H1"], ws["I1"] = "Score", "Responses"
    for c in ("H1", "I1"):
        ws[c].font, ws[c].fill = HEAD_FONT, HEAD_FILL
    for i, s in enumerate(range(1, 6), start=2):
        ws[f"H{i}"] = s
        ws[f"I{i}"] = f"=COUNTIF(F2:F{last},H{i})"
    ws["H8"], ws["I8"] = "Average", f"=ROUND(AVERAGE(F2:F{last}),2)"
    pie = PieChart()
    pie.title = "Satisfaction score distribution"
    pie.add_data(Reference(ws, min_col=9, min_row=1, max_row=6), titles_from_data=True)
    pie.set_categories(Reference(ws, min_col=8, min_row=2, max_row=6))
    ws.add_chart(pie, "K2")

    # ---------------- 9. Monthly Summary ----------------
    ws = wb.create_sheet("Monthly Summary")
    last = write_table(ws, monthly, "tblMonthly")
    ws["H1"] = "running_total_admissions"
    ws["H1"].font, ws["H1"].fill = HEAD_FONT, HEAD_FILL
    for r in range(2, last + 1):
        ws[f"H{r}"] = f"=SUM($B$2:B{r})"
    ws.column_dimensions["H"].width = 24
    line = LineChart()
    line.title, line.y_axis.title = "Monthly admissions vs discharges", "Count"
    line.add_data(Reference(ws, min_col=2, min_row=1, max_row=last), titles_from_data=True)
    line.add_data(Reference(ws, min_col=6, min_row=1, max_row=last), titles_from_data=True)
    line.set_categories(Reference(ws, min_col=1, min_row=2, max_row=last))
    line.height, line.width = 9, 20
    ws.add_chart(line, f"A{last + 3}")

    # ---------------- 10. KPI Dashboard (formulas only) ----------------
    ws = wb.create_sheet("KPI Dashboard")
    ws["A1"] = "KPI Dashboard - live Excel formulas over the data sheets (synthetic data)"
    ws["A1"].font = TITLE_FONT
    a, ap = admissions, appointments
    A = lambda name: f"Admissions!{col_of(a, name)}:{col_of(a, name)}"
    AP = lambda name: f"Appointments!{col_of(ap, name)}:{col_of(ap, name)}"
    kpis = [
        ("Total Patients", "=COUNTA(Patients!A:A)-1", "0"),
        ("Total Admissions", "=COUNTA(Admissions!A:A)-1", "#,##0"),
        ("Total Discharges", f'=COUNTIF({A("admission_status")},"Discharged")', "#,##0"),
        ("Total Appointments", "=COUNTA(Appointments!A:A)-1", "#,##0"),
        ("Total Beds", "='Bed Occupancy'!B12", "0"),
        ("Occupied Beds", "='Bed Occupancy'!C12", "0"),
        ("Available Beds", "='Bed Occupancy'!D12", "0"),
        ("Bed Occupancy %", "=B9/B8", "0.0%"),
        ("Average Waiting Time (min)", f'=AVERAGE({A("waiting_time_minutes")})', "0.0"),
        ("Average Length of Stay (days)", f'=AVERAGEIF({A("admission_status")},"Discharged",{A("length_of_stay")})', "0.00"),
        ("Appointment Completion %", f'=COUNTIF({AP("appointment_status")},"Completed")/(COUNTIF({AP("appointment_status")},"Completed")+COUNTIF({AP("appointment_status")},"Cancelled")+COUNTIF({AP("appointment_status")},"No-Show"))', "0.0%"),
        ("Appointment Cancellation %", f'=COUNTIF({AP("appointment_status")},"Cancelled")/(COUNTA({AP("appointment_status")})-1-COUNTIF({AP("appointment_status")},"Scheduled"))', "0.0%"),
        ("Patient Satisfaction (1-5)", "=AVERAGE('Patient Satisfaction'!F:F)", "0.00"),
        ("30-Day Readmission %", f'=SUM({A("readmitted_30d")})/B6', "0.0%"),
    ]
    ws["A3"], ws["B3"] = "KPI", "Value"
    for c in ("A3", "B3"):
        ws[c].font, ws[c].fill = HEAD_FONT, HEAD_FILL
    for i, (label, formula, fmt) in enumerate(kpis, start=4):
        ws[f"A{i}"] = label
        ws[f"B{i}"] = formula
        ws[f"B{i}"].number_format = fmt
        ws[f"B{i}"].font = Font(bold=True, size=12, color=NAVY)
        ws[f"B{i}"].alignment = Alignment(horizontal="right")
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 18
    # bed total row is row 12 on the Bed Occupancy sheet (10 departments + header + 1)
    assert len(beds) == 10, "KPI formulas assume 10 departments"
    ws.conditional_formatting.add("B11", CellIsRule(operator="greaterThan", formula=["0.85"],
                                  fill=PatternFill("solid", fgColor="F8C9CC")))
    ws["D3"] = "Manual PivotTable steps: see the 'Excel report' section of README.md"
    ws["D3"].font = Font(italic=True, color="5B6676")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"Saved {OUT.relative_to(ROOT)} with sheets: {', '.join(wb.sheetnames)}")


if __name__ == "__main__":
    main()
