"""Report downloads: CSV and Excel (.xlsx) generated from the database on demand."""
import csv
import io
from datetime import date

from flask import Blueprint, Response, request
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from database import query_all
from helpers import ApiError, common_filters, login_required, ok
from services import analytics_service as svc

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


def _kpi_rows(f):
    k = svc.summary(f)
    labels = {
        "total_patients": "Total Patients", "total_admissions": "Total Admissions",
        "todays_admissions": "Today's Admissions", "reference_date": "Reference Date",
        "total_discharges": "Total Discharges", "total_beds": "Total Beds", "occupied_beds": "Occupied Beds",
        "available_beds": "Available Beds", "bed_occupancy_pct": "Bed Occupancy %",
        "avg_waiting_time_min": "Average Waiting Time (min)", "avg_length_of_stay": "Average Length of Stay (days)",
        "appointment_completion_pct": "Appointment Completion %", "patient_satisfaction": "Patient Satisfaction (1-5)",
        "readmission_rate_30d": "30-Day Readmission %",
    }
    return [{"kpi": labels[key], "value": k[key]} for key in labels]


def _where(f, date_col, dept_col):
    return svc._where(f, date_col, dept_col)


REPORTS = {
    "kpi_summary": ("Hospital KPI summary (all 12 dashboard KPIs)", _kpi_rows),
    "department_performance": ("Department scorecard with efficiency ranking",
                               lambda f: sorted(svc.department_metrics(f), key=lambda d: d["efficiency_rank"])),
    "monthly_summary": ("Monthly admissions by type", lambda f: svc.admissions_trend(f)["monthly"]),
    "bed_occupancy": ("Current bed occupancy by department", lambda f: svc.bed_occupancy(f)["by_department"]),
    "admissions": ("Admission records (filtered)", lambda f: query_all(
        """SELECT a.admission_id, a.patient_id, d.department_name, a.admission_date, a.discharge_date,
           a.admission_type, a.admission_status, a.length_of_stay, a.waiting_time_minutes, a.discharge_type
           FROM admissions a JOIN departments d ON d.department_id = a.department_id"""
        + _where(f, "a.admission_date", "a.department_id")[0] + " ORDER BY a.admission_id",
        _where(f, "a.admission_date", "a.department_id")[1])),
    "appointments": ("Appointment records (filtered)", lambda f: query_all(
        """SELECT a.appointment_id, a.patient_id, d.department_name, a.appointment_date, a.appointment_status,
           a.waiting_time_minutes FROM appointments a JOIN departments d ON d.department_id = a.department_id"""
        + _where(f, "a.appointment_date", "a.department_id")[0] + " ORDER BY a.appointment_id",
        _where(f, "a.appointment_date", "a.department_id")[1])),
    "patients": ("Patient list (synthetic, non-identifying fields)", lambda f: query_all(
        "SELECT patient_id, age, age_group, gender, city, registration_date FROM patients ORDER BY patient_id")),
    "readmissions": ("30-day readmissions by department", lambda f: svc.readmissions(f)["by_department"]),
    "patient_satisfaction": ("Patient satisfaction by department",
                             lambda f: svc.patient_satisfaction(f)["by_department"]),
}


@bp.get("")
@login_required
def list_reports():
    f = common_filters()
    k = svc.summary(f)
    return ok({
        "reports": [{"key": key, "description": desc} for key, (desc, _fn) in REPORTS.items()],
        "summary": {
            "total_admissions": k["total_admissions"], "total_discharges": k["total_discharges"],
            "bed_occupancy_pct": k["bed_occupancy_pct"], "avg_length_of_stay": k["avg_length_of_stay"],
            "appointment_completion_pct": k["appointment_completion_pct"],
            "patient_satisfaction": k["patient_satisfaction"], "readmission_rate_30d": k["readmission_rate_30d"],
        },
    })


@bp.get("/<report_key>")
@login_required
def download(report_key):
    if report_key not in REPORTS:
        raise ApiError("Unknown report.", 404)
    fmt = request.args.get("format", "csv").lower()
    if fmt not in ("csv", "xlsx"):
        raise ApiError("format must be csv or xlsx.")
    f = common_filters()
    desc, fn = REPORTS[report_key]
    rows = fn(f)
    headers = list(rows[0].keys()) if rows else ["no_data"]
    filename = f"hospitalops_{report_key}_{date.today().isoformat()}.{fmt}"
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        data = "﻿" + buf.getvalue()  # BOM so Excel opens UTF-8 correctly
        return Response(data, mimetype="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    wb = Workbook()
    ws = wb.active
    ws.title = report_key[:31]
    ws.append([f"HospitalOps - {desc} (SYNTHETIC DATA)"])
    ws["A1"].font = Font(bold=True, size=13, color="0B2545")
    ws.append([])
    ws.append(headers)
    for cell in ws[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0B2545")
    for r in rows:
        ws.append([r.get(h) for h in headers])
    for i, h in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(12, min(40, len(h) + 4))
    ws.auto_filter.ref = f"A3:{get_column_letter(len(headers))}{ws.max_row}"
    ws.freeze_panes = "A4"
    out = io.BytesIO()
    wb.save(out)
    return Response(out.getvalue(),
                    mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})
