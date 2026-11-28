"""Appointment management routes (admins and analysts)."""
from datetime import date

from flask import Blueprint, request

from database import execute, query_all, query_one, scalar
from helpers import (ApiError, fail, json_body, login_required, ok, paged, pagination, parse_choice,
                     parse_date, parse_int)

bp = Blueprint("appointments", __name__, url_prefix="/api/appointments")
STATUSES = ["Scheduled", "Completed", "Cancelled", "No-Show"]
SELECT = """SELECT a.appointment_id, a.patient_id, a.department_id, d.department_name, a.appointment_date,
            a.appointment_status, a.waiting_time_minutes
            FROM appointments a JOIN departments d ON d.department_id = a.department_id"""


def _get(appointment_id):
    return query_one(f"{SELECT} WHERE a.appointment_id = ?", (appointment_id,))


def _check_status_rules(status, appt_date, wait):
    today = date.today().isoformat()
    if status in ("Completed", "No-Show") and appt_date > today:
        raise ApiError(f"A future appointment cannot be marked {status}.")
    if status == "Completed" and wait is None:
        raise ApiError("waiting_time_minutes is required when status is Completed.")
    if status != "Completed" and wait is not None:
        raise ApiError("waiting_time_minutes is only recorded for Completed appointments.")


@bp.get("")
@login_required
def list_appointments():
    page, size, offset = pagination()
    clauses, params = [], []
    search = request.args.get("search", "").strip()
    if search:
        if not search.isdigit():
            raise ApiError("search must be an appointment ID or patient ID (numbers only).")
        clauses.append("(a.appointment_id = ? OR a.patient_id = ?)")
        params += [int(search), int(search)]
    dept = parse_int(request.args.get("department_id"), "department_id", 1)
    if dept:
        clauses.append("a.department_id = ?")
        params.append(dept)
    status = parse_choice(request.args.get("status"), "status", STATUSES)
    if status:
        clauses.append("a.appointment_status = ?")
        params.append(status)
    start = parse_date(request.args.get("start_date"), "start_date")
    end = parse_date(request.args.get("end_date"), "end_date")
    if start:
        clauses.append("a.appointment_date >= ?")
        params.append(start)
    if end:
        clauses.append("a.appointment_date <= ?")
        params.append(end)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    total = scalar(f"SELECT COUNT(*) FROM appointments a{where}", params)
    items = query_all(f"{SELECT}{where} ORDER BY a.appointment_date DESC, a.appointment_id DESC LIMIT ? OFFSET ?",
                      params + [size, offset])
    return ok(paged(items, total, page, size))


@bp.post("")
@login_required
def create_appointment():
    data = json_body()
    patient_id = parse_int(data.get("patient_id"), "patient_id", 1, required=True)
    dept = parse_int(data.get("department_id"), "department_id", 1, required=True)
    appt_date = parse_date(data.get("appointment_date"), "appointment_date", required=True)
    status = parse_choice(data.get("appointment_status"), "appointment_status", STATUSES) or "Scheduled"
    wait = parse_int(data.get("waiting_time_minutes"), "waiting_time_minutes", 0, 600)
    _check_status_rules(status, appt_date, wait)
    if not scalar("SELECT 1 FROM patients WHERE patient_id = ?", (patient_id,)):
        return fail("Patient not found.", 404)
    if not scalar("SELECT 1 FROM departments WHERE department_id = ?", (dept,)):
        return fail("Department not found.", 404)
    cur = execute("""INSERT INTO appointments (patient_id, department_id, appointment_date, appointment_status,
                     waiting_time_minutes) VALUES (?, ?, ?, ?, ?)""", (patient_id, dept, appt_date, status, wait))
    return ok(_get(cur.lastrowid), 201, message="Appointment created.")


@bp.get("/<int:appointment_id>")
@login_required
def get_appointment(appointment_id):
    row = _get(appointment_id)
    return ok(row) if row else fail("Appointment not found.", 404)


@bp.put("/<int:appointment_id>")
@login_required
def update_appointment(appointment_id):
    row = _get(appointment_id)
    if not row:
        return fail("Appointment not found.", 404)
    data = json_body()
    appt_date = parse_date(data.get("appointment_date"), "appointment_date") or row["appointment_date"]
    status = parse_choice(data.get("appointment_status"), "appointment_status", STATUSES) or row["appointment_status"]
    dept = parse_int(data.get("department_id"), "department_id", 1) or row["department_id"]
    if "waiting_time_minutes" in data:
        wait = parse_int(data.get("waiting_time_minutes"), "waiting_time_minutes", 0, 600)
    else:
        wait = row["waiting_time_minutes"] if status == "Completed" else None
    _check_status_rules(status, appt_date, wait)
    if not scalar("SELECT 1 FROM departments WHERE department_id = ?", (dept,)):
        return fail("Department not found.", 404)
    execute("""UPDATE appointments SET appointment_date = ?, appointment_status = ?, department_id = ?,
               waiting_time_minutes = ? WHERE appointment_id = ?""", (appt_date, status, dept, wait, appointment_id))
    return ok(_get(appointment_id), message="Appointment updated.")
