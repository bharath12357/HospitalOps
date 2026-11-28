"""Dashboard routes (near-real-time style; synthetic data simulation)."""
import random
from datetime import date, datetime

from flask import Blueprint

from database import get_db, query_all, scalar
from helpers import common_filters, login_required, ok, role_required
from services import analytics_service as svc

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


def _stamp():
    return datetime.now().isoformat(timespec="seconds")


@bp.get("/summary")
@login_required
def summary():
    f = common_filters()
    return ok({"kpis": svc.summary(f), "alerts": svc.alerts(f), "filters": f, "updated_at": _stamp(),
               "data_notice": "Synthetic data simulation - not connected to any real hospital system."})


@bp.get("/admissions")
@login_required
def admissions():
    return ok(svc.admissions_trend(common_filters()), updated_at=_stamp())


@bp.get("/bed-occupancy")
@login_required
def bed_occupancy():
    return ok(svc.bed_occupancy(common_filters()), updated_at=_stamp())


@bp.get("/appointments")
@login_required
def appointments():
    return ok(svc.appointments_overview(common_filters()), updated_at=_stamp())


@bp.get("/departments")
@login_required
def departments():
    return ok(svc.department_metrics(common_filters()), updated_at=_stamp())


@bp.post("/simulate")
@role_required("admin")
def simulate():
    """Admin-only: insert a few new synthetic admissions dated today (and discharge one
    long-stay patient) so the live-style KPIs visibly change. Uses real DB writes."""
    conn = get_db()
    today = date.today().isoformat()
    free = query_all("""SELECT department_id, COUNT(*) AS free FROM beds
                        WHERE bed_status = 'Available' GROUP BY department_id""")
    created = []
    max_patient = scalar("SELECT MAX(patient_id) FROM patients")
    for _ in range(random.randint(1, 3)):
        options = [d for d in free if d["free"] > 0]
        if not options:
            break
        dept = random.choice(options)
        dept["free"] -= 1
        free_patient_sql = ("SELECT 1 FROM patients p WHERE p.patient_id = ? AND NOT EXISTS (SELECT 1 FROM "
                            "admissions x WHERE x.patient_id = p.patient_id AND x.admission_status = 'Admitted')")
        patient_id = random.randint(1, max_patient)
        while not scalar(free_patient_sql, (patient_id,)):
            patient_id = random.randint(1, max_patient)
        adm_type = "Emergency" if dept["department_id"] == 1 else random.choice(["Emergency", "Urgent", "Scheduled"])
        wait = max(0, int(random.gauss(55 if adm_type == "Emergency" else 30, 15)))
        cur = conn.execute("""INSERT INTO admissions (patient_id, department_id, admission_date, admission_type,
                              admission_status, waiting_time_minutes) VALUES (?, ?, ?, ?, 'Admitted', ?)""",
                           (patient_id, dept["department_id"], today, adm_type, wait))
        conn.execute("""UPDATE beds SET bed_status = 'Occupied' WHERE bed_id = (
                        SELECT bed_id FROM beds WHERE department_id = ? AND bed_status = 'Available' LIMIT 1)""",
                     (dept["department_id"],))
        created.append(cur.lastrowid)
    discharged = None
    oldest = conn.execute("""SELECT admission_id, patient_id, department_id, admission_date FROM admissions
                             WHERE admission_status = 'Admitted' AND admission_date < ? ORDER BY admission_date LIMIT 1""",
                          (today,)).fetchone()
    if oldest:
        los = (date.today() - date.fromisoformat(oldest["admission_date"])).days
        conn.execute("""UPDATE admissions SET admission_status = 'Discharged', discharge_date = ?, length_of_stay = ?,
                        discharge_type = 'Routine Home' WHERE admission_id = ?""", (today, los, oldest["admission_id"]))
        conn.execute("""INSERT INTO discharges (admission_id, patient_id, department_id, discharge_date, discharge_type,
                        length_of_stay) VALUES (?, ?, ?, ?, 'Routine Home', ?)""",
                     (oldest["admission_id"], oldest["patient_id"], oldest["department_id"], today, los))
        conn.execute("""UPDATE beds SET bed_status = 'Available' WHERE bed_id = (
                        SELECT bed_id FROM beds WHERE department_id = ? AND bed_status = 'Occupied' LIMIT 1)""",
                     (oldest["department_id"],))
        discharged = oldest["admission_id"]
    conn.commit()
    return ok({"new_admission_ids": created, "discharged_admission_id": discharged},
              message=f"Simulated {len(created)} new admission(s)" + (" and 1 discharge." if discharged else "."))
