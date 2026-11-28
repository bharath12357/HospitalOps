"""Patient management routes. Only non-identifying synthetic fields are stored."""
from datetime import date

from flask import Blueprint, request

from database import execute, query_all, query_one, scalar
from helpers import (ApiError, fail, json_body, login_required, ok, paged, pagination, parse_choice,
                     parse_date, parse_int, role_required)

bp = Blueprint("patients", __name__, url_prefix="/api/patients")
GENDERS = ["Male", "Female", "Other"]
AGE_GROUP_SQL = """CASE WHEN ? < 18 THEN '0-17' WHEN ? < 35 THEN '18-34' WHEN ? < 50 THEN '35-49'
                   WHEN ? < 65 THEN '50-64' ELSE '65+' END"""


def _validate(data, partial=False):
    age = parse_int(data.get("age"), "age", 0, 120, required=not partial)
    gender = parse_choice(data.get("gender"), "gender", GENDERS, required=not partial)
    city = data.get("city")
    if city is not None or not partial:
        city = str(city or "").strip()
        if not (2 <= len(city) <= 60):
            raise ApiError("city must be between 2 and 60 characters.")
        city = city.title()
    reg = parse_date(data.get("registration_date"), "registration_date") or (None if partial else date.today().isoformat())
    if reg and reg > date.today().isoformat():
        raise ApiError("registration_date cannot be in the future.")
    return {"age": age, "gender": gender, "city": city, "registration_date": reg}


@bp.get("")
@login_required
def list_patients():
    page, size, offset = pagination()
    clauses, params = [], []
    search = request.args.get("search", "").strip()
    if search:
        if search.isdigit():
            clauses.append("(patient_id = ? OR city LIKE ?)")
            params += [int(search), f"%{search}%"]
        else:
            clauses.append("city LIKE ?")
            params.append(f"%{search}%")
    gender = parse_choice(request.args.get("gender"), "gender", GENDERS)
    if gender:
        clauses.append("gender = ?")
        params.append(gender)
    age_group = request.args.get("age_group")
    if age_group:
        clauses.append("age_group = ?")
        params.append(age_group)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    total = scalar(f"SELECT COUNT(*) FROM patients{where}", params)
    items = query_all(f"""SELECT p.patient_id, p.age, p.gender, p.city, p.registration_date, p.age_group,
        (SELECT COUNT(*) FROM admissions a WHERE a.patient_id = p.patient_id) AS admissions
        FROM patients p{where} ORDER BY p.patient_id DESC LIMIT ? OFFSET ?""", params + [size, offset])
    return ok(paged(items, total, page, size))


@bp.post("")
@login_required
def create_patient():
    v = _validate(json_body())
    cur = execute(f"""INSERT INTO patients (age, gender, city, registration_date, age_group)
                      VALUES (?, ?, ?, ?, {AGE_GROUP_SQL})""",
                  (v["age"], v["gender"], v["city"], v["registration_date"], *[v["age"]] * 4))
    return ok(query_one("SELECT * FROM patients WHERE patient_id = ?", (cur.lastrowid,)), 201,
              message="Patient created.")


@bp.get("/<int:patient_id>")
@login_required
def get_patient(patient_id):
    patient = query_one("SELECT * FROM patients WHERE patient_id = ?", (patient_id,))
    if not patient:
        return fail("Patient not found.", 404)
    summary = query_one("""SELECT
        (SELECT COUNT(*) FROM admissions WHERE patient_id = :p) AS total_admissions,
        (SELECT COUNT(*) FROM admissions WHERE patient_id = :p AND admission_status = 'Admitted') AS active_admissions,
        (SELECT MAX(admission_date) FROM admissions WHERE patient_id = :p) AS last_admission_date,
        (SELECT ROUND(AVG(length_of_stay), 2) FROM admissions WHERE patient_id = :p) AS avg_length_of_stay,
        (SELECT COUNT(*) FROM appointments WHERE patient_id = :p) AS total_appointments,
        (SELECT ROUND(AVG(satisfaction_score), 2) FROM patient_feedback WHERE patient_id = :p) AS avg_satisfaction
        """, {"p": patient_id})
    admissions = query_all("""SELECT a.admission_id, a.admission_date, a.discharge_date, a.admission_type,
        a.admission_status, a.length_of_stay, d.department_name FROM admissions a
        JOIN departments d ON d.department_id = a.department_id WHERE a.patient_id = ?
        ORDER BY a.admission_date DESC LIMIT 5""", (patient_id,))
    appointments = query_all("""SELECT a.appointment_id, a.appointment_date, a.appointment_status,
        a.waiting_time_minutes, d.department_name FROM appointments a
        JOIN departments d ON d.department_id = a.department_id WHERE a.patient_id = ?
        ORDER BY a.appointment_date DESC LIMIT 5""", (patient_id,))
    return ok({"patient": patient, "summary": summary, "recent_admissions": admissions,
               "recent_appointments": appointments})


@bp.put("/<int:patient_id>")
@login_required
def update_patient(patient_id):
    if not query_one("SELECT patient_id FROM patients WHERE patient_id = ?", (patient_id,)):
        return fail("Patient not found.", 404)
    v = {k: val for k, val in _validate(json_body(), partial=True).items() if val is not None}
    if not v:
        raise ApiError("Provide at least one field to update: age, gender, city, registration_date.")
    sets = ", ".join(f"{k} = ?" for k in v)
    params = list(v.values())
    if "age" in v:
        sets += f", age_group = {AGE_GROUP_SQL}"
        params += [v["age"]] * 4
    execute(f"UPDATE patients SET {sets} WHERE patient_id = ?", params + [patient_id])
    return ok(query_one("SELECT * FROM patients WHERE patient_id = ?", (patient_id,)), message="Patient updated.")


@bp.delete("/<int:patient_id>")
@role_required("admin")
def delete_patient(patient_id):
    if not query_one("SELECT patient_id FROM patients WHERE patient_id = ?", (patient_id,)):
        return fail("Patient not found.", 404)
    linked = scalar("""SELECT (SELECT COUNT(*) FROM admissions WHERE patient_id = :p)
                            + (SELECT COUNT(*) FROM appointments WHERE patient_id = :p)
                            + (SELECT COUNT(*) FROM patient_feedback WHERE patient_id = :p)""", {"p": patient_id})
    if linked:
        return fail("Patient has linked admissions, appointments or feedback and cannot be deleted.", 409)
    execute("DELETE FROM patients WHERE patient_id = ?", (patient_id,))
    return ok(None, message="Patient deleted.")
