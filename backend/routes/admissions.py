"""Admission management routes."""
from datetime import date

from flask import Blueprint, request

from database import get_db, query_all, query_one, scalar
from helpers import (ApiError, fail, json_body, login_required, ok, paged, pagination, parse_choice,
                     parse_date, parse_int, role_required)

bp = Blueprint("admissions", __name__, url_prefix="/api/admissions")
TYPES = ["Emergency", "Urgent", "Scheduled"]
STATUSES = ["Admitted", "Discharged"]
DISCHARGE_TYPES = ["Routine Home", "Home Health Care", "Transferred", "Left Against Medical Advice"]
SELECT = """SELECT a.admission_id, a.patient_id, a.department_id, d.department_name, a.admission_date,
            a.discharge_date, a.admission_type, a.admission_status, a.length_of_stay,
            a.waiting_time_minutes, a.discharge_type
            FROM admissions a JOIN departments d ON d.department_id = a.department_id"""


def _get(admission_id):
    return query_one(f"{SELECT} WHERE a.admission_id = ?", (admission_id,))


@bp.get("")
@login_required
def list_admissions():
    page, size, offset = pagination()
    clauses, params = [], []
    search = request.args.get("search", "").strip()
    if search:
        if not search.isdigit():
            raise ApiError("search must be an admission ID or patient ID (numbers only).")
        clauses.append("(a.admission_id = ? OR a.patient_id = ?)")
        params += [int(search), int(search)]
    dept = parse_int(request.args.get("department_id"), "department_id", 1)
    if dept:
        clauses.append("a.department_id = ?")
        params.append(dept)
    adm_type = parse_choice(request.args.get("admission_type"), "admission_type", TYPES)
    if adm_type:
        clauses.append("a.admission_type = ?")
        params.append(adm_type)
    status = parse_choice(request.args.get("status"), "status", STATUSES)
    if status:
        clauses.append("a.admission_status = ?")
        params.append(status)
    start = parse_date(request.args.get("start_date"), "start_date")
    end = parse_date(request.args.get("end_date"), "end_date")
    if start:
        clauses.append("a.admission_date >= ?")
        params.append(start)
    if end:
        clauses.append("a.admission_date <= ?")
        params.append(end)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    total = scalar(f"SELECT COUNT(*) FROM admissions a{where}", params)
    items = query_all(f"{SELECT}{where} ORDER BY a.admission_date DESC, a.admission_id DESC LIMIT ? OFFSET ?",
                      params + [size, offset])
    return ok(paged(items, total, page, size))


@bp.post("")
@role_required("admin")
def create_admission():
    data = json_body()
    patient_id = parse_int(data.get("patient_id"), "patient_id", 1, required=True)
    dept = parse_int(data.get("department_id"), "department_id", 1, required=True)
    adm_type = parse_choice(data.get("admission_type"), "admission_type", TYPES, required=True)
    adm_date = parse_date(data.get("admission_date"), "admission_date") or date.today().isoformat()
    wait = parse_int(data.get("waiting_time_minutes"), "waiting_time_minutes", 0, 1440) or 0
    if adm_date > date.today().isoformat():
        raise ApiError("admission_date cannot be in the future.")
    if not scalar("SELECT 1 FROM patients WHERE patient_id = ?", (patient_id,)):
        return fail("Patient not found.", 404)
    if not scalar("SELECT 1 FROM departments WHERE department_id = ?", (dept,)):
        return fail("Department not found.", 404)
    if scalar("SELECT 1 FROM admissions WHERE patient_id = ? AND admission_status = 'Admitted'", (patient_id,)):
        return fail("This patient is already admitted. Discharge the current admission first.", 409)
    bed = scalar("SELECT bed_id FROM beds WHERE department_id = ? AND bed_status = 'Available' LIMIT 1", (dept,))
    if not bed:
        return fail("No available beds in this department.", 409)
    conn = get_db()
    cur = conn.execute("""INSERT INTO admissions (patient_id, department_id, admission_date, admission_type,
                          admission_status, waiting_time_minutes) VALUES (?, ?, ?, ?, 'Admitted', ?)""",
                       (patient_id, dept, adm_date, adm_type, wait))
    conn.execute("UPDATE beds SET bed_status = 'Occupied' WHERE bed_id = ?", (bed,))
    conn.commit()
    return ok(_get(cur.lastrowid), 201, message=f"Admission created and bed {bed} assigned.")


@bp.get("/<int:admission_id>")
@login_required
def get_admission(admission_id):
    row = _get(admission_id)
    return ok(row) if row else fail("Admission not found.", 404)


@bp.put("/<int:admission_id>/discharge")
@role_required("admin")
def discharge(admission_id):
    row = _get(admission_id)
    if not row:
        return fail("Admission not found.", 404)
    if row["admission_status"] == "Discharged":
        return fail("Admission is already discharged.", 409)
    data = json_body()
    dis_date = parse_date(data.get("discharge_date"), "discharge_date") or date.today().isoformat()
    dis_type = parse_choice(data.get("discharge_type"), "discharge_type", DISCHARGE_TYPES) or "Routine Home"
    if dis_date < row["admission_date"]:
        raise ApiError("discharge_date cannot be before admission_date.")
    if dis_date > date.today().isoformat():
        raise ApiError("discharge_date cannot be in the future.")
    los = (date.fromisoformat(dis_date) - date.fromisoformat(row["admission_date"])).days
    conn = get_db()
    conn.execute("""UPDATE admissions SET admission_status = 'Discharged', discharge_date = ?, length_of_stay = ?,
                    discharge_type = ? WHERE admission_id = ?""", (dis_date, los, dis_type, admission_id))
    conn.execute("""INSERT INTO discharges (admission_id, patient_id, department_id, discharge_date, discharge_type,
                    length_of_stay) VALUES (?, ?, ?, ?, ?, ?)""",
                 (admission_id, row["patient_id"], row["department_id"], dis_date, dis_type, los))
    conn.execute("""UPDATE beds SET bed_status = 'Available' WHERE bed_id = (
                    SELECT bed_id FROM beds WHERE department_id = ? AND bed_status = 'Occupied' LIMIT 1)""",
                 (row["department_id"],))
    conn.commit()
    return ok(_get(admission_id), message="Patient discharged and bed released.")
