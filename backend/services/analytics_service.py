"""
Analytics service - every KPI and chart value is calculated from the SQLite
database at request time (nothing is hard-coded).

30-day readmission definition: an index admission is a discharged admission;
it is "readmitted" when the same patient has another admission 1-30 days after
the index discharge date. Rate = readmitted index admissions / index admissions.
"""
from datetime import date, datetime, timedelta

from flask import current_app

from database import query_all, query_one, scalar

READMIT_EXISTS = """CASE WHEN EXISTS (
    SELECT 1 FROM admissions r
    WHERE r.patient_id = a.patient_id
      AND julianday(r.admission_date) - julianday(a.discharge_date) BETWEEN 1 AND 30
) THEN 1 ELSE 0 END"""


def _where(f, date_col=None, dept_col=None, extra=None):
    """Build a parameterised WHERE clause. Column names are internal constants only."""
    clauses, params = list(extra or []), []
    if date_col and f.get("start_date"):
        clauses.append(f"{date_col} >= ?")
        params.append(f["start_date"])
    if date_col and f.get("end_date"):
        clauses.append(f"{date_col} <= ?")
        params.append(f["end_date"])
    if dept_col and f.get("department_id"):
        clauses.append(f"{dept_col} = ?")
        params.append(f["department_id"])
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def _pct(num, den):
    return round(100.0 * num / den, 2) if den else 0.0


def _r(value, digits=2):
    return round(value, digits) if value is not None else None


def _has_filter(f):
    return any(f.get(k) for k in ("start_date", "end_date", "department_id"))


# ------------------------------------------------------------------ KPIs
def readmission_stats(f):
    w, p = _where(f, "a.discharge_date", "a.department_id", ["a.admission_status = 'Discharged'"])
    row = query_one(f"SELECT COUNT(*) AS index_admissions, COALESCE(SUM({READMIT_EXISTS}), 0) AS readmissions "
                    f"FROM admissions a{w}", p)
    row["readmission_rate"] = _pct(row["readmissions"], row["index_admissions"])
    return row


def reference_date(f):
    """Latest admission date that is not in the future (= 'today' for live-style KPIs)."""
    w, p = _where({"department_id": f.get("department_id")}, None, "department_id", ["admission_date <= ?"])
    return scalar(f"SELECT MAX(admission_date) FROM admissions{w}", [date.today().isoformat()] + p)


def summary(f):
    adm_w, adm_p = _where(f, "admission_date", "department_id")
    if _has_filter(f):
        total_patients = scalar(f"SELECT COUNT(DISTINCT patient_id) FROM admissions{adm_w}", adm_p)
    else:
        total_patients = scalar("SELECT COUNT(*) FROM patients")
    total_admissions = scalar(f"SELECT COUNT(*) FROM admissions{adm_w}", adm_p)
    avg_wait = scalar(f"SELECT AVG(waiting_time_minutes) FROM admissions{adm_w}", adm_p)

    ref = reference_date(f)
    tw, tp = _where({"department_id": f.get("department_id")}, None, "department_id", ["admission_date = ?"])
    today_adm = scalar(f"SELECT COUNT(*) FROM admissions{tw}", [ref] + tp) if ref else 0

    dw, dp = _where(f, "discharge_date", "department_id")
    total_discharges = scalar(f"SELECT COUNT(*) FROM discharges{dw}", dp)
    avg_los = scalar(f"SELECT AVG(length_of_stay) FROM discharges{dw}", dp)

    bw, bp = _where(f, None, "department_id")
    beds = query_one(f"SELECT COUNT(*) AS total, COALESCE(SUM(bed_status = 'Occupied'), 0) AS occupied FROM beds{bw}", bp)

    aw, ap = _where(f, "appointment_date", "department_id",
                    ["appointment_status IN ('Completed', 'Cancelled', 'No-Show')"])
    appt = query_one(f"SELECT COUNT(*) AS past, COALESCE(SUM(appointment_status = 'Completed'), 0) AS completed "
                     f"FROM appointments{aw}", ap)

    fw, fp = _where(f, "feedback_date", "department_id")
    satisfaction = scalar(f"SELECT AVG(satisfaction_score) FROM patient_feedback{fw}", fp)
    readmit = readmission_stats(f)

    return {
        "total_patients": total_patients,
        "total_admissions": total_admissions,
        "todays_admissions": today_adm,
        "reference_date": ref,
        "total_discharges": total_discharges,
        "total_beds": beds["total"],
        "occupied_beds": beds["occupied"],
        "available_beds": beds["total"] - beds["occupied"],
        "bed_occupancy_pct": _pct(beds["occupied"], beds["total"]),
        "avg_waiting_time_min": _r(avg_wait, 1),
        "avg_length_of_stay": _r(avg_los, 2),
        "appointment_completion_pct": _pct(appt["completed"], appt["past"]),
        "patient_satisfaction": _r(satisfaction, 2),
        "readmission_rate_30d": readmit["readmission_rate"],
    }


# ------------------------------------------------------------------ department metrics
def department_metrics(f):
    date_only = {"start_date": f.get("start_date"), "end_date": f.get("end_date")}
    depts = {d["department_id"]: d for d in query_all(
        "SELECT department_id, department_name, department_type FROM departments ORDER BY department_id")}

    def merge(rows):
        for r in rows:
            depts[r.pop("department_id")].update(r)

    w, p = _where(date_only, "admission_date")
    merge(query_all(f"""SELECT department_id, COUNT(*) AS admissions,
        SUM(admission_type = 'Emergency') AS emergency_admissions,
        ROUND(AVG(waiting_time_minutes), 1) AS avg_wait_min
        FROM admissions{w} GROUP BY department_id""", p))
    w, p = _where(date_only, "discharge_date")
    merge(query_all(f"""SELECT department_id, COUNT(*) AS discharges, ROUND(AVG(length_of_stay), 2) AS avg_los
        FROM discharges{w} GROUP BY department_id""", p))
    merge(query_all("""SELECT department_id, COUNT(*) AS total_beds,
        SUM(bed_status = 'Occupied') AS occupied_beds FROM beds GROUP BY department_id"""))
    w, p = _where(date_only, "appointment_date")
    merge(query_all(f"""SELECT department_id,
        SUM(appointment_status IN ('Completed','Cancelled','No-Show')) AS past_appointments,
        SUM(appointment_status = 'Completed') AS completed_appointments,
        SUM(appointment_status = 'Cancelled') AS cancelled_appointments,
        SUM(appointment_status = 'No-Show') AS no_show_appointments,
        ROUND(AVG(waiting_time_minutes), 1) AS avg_appointment_wait_min
        FROM appointments{w} GROUP BY department_id""", p))
    w, p = _where(date_only, "feedback_date")
    merge(query_all(f"""SELECT department_id, ROUND(AVG(satisfaction_score), 2) AS avg_satisfaction,
        COUNT(*) AS feedback_count FROM patient_feedback{w} GROUP BY department_id""", p))
    w, p = _where(date_only, "a.discharge_date", None, ["a.admission_status = 'Discharged'"])
    merge(query_all(f"""SELECT a.department_id, COUNT(*) AS index_admissions, SUM({READMIT_EXISTS}) AS readmissions
        FROM admissions a{w} GROUP BY a.department_id""", p))
    merge(query_all("SELECT department_id, COUNT(*) AS staff_count FROM staff GROUP BY department_id"))

    rows = list(depts.values())
    for d in rows:
        for key in ("admissions", "emergency_admissions", "discharges", "total_beds", "occupied_beds",
                    "past_appointments", "completed_appointments", "cancelled_appointments",
                    "no_show_appointments", "feedback_count", "index_admissions", "readmissions", "staff_count"):
            d[key] = d.get(key) or 0
        for key in ("avg_wait_min", "avg_los", "avg_appointment_wait_min", "avg_satisfaction"):
            d.setdefault(key, None)
        d["available_beds"] = d["total_beds"] - d["occupied_beds"]
        d["occupancy_pct"] = _pct(d["occupied_beds"], d["total_beds"])
        d["completion_pct"] = _pct(d["completed_appointments"], d["past_appointments"])
        d["cancellation_pct"] = _pct(d["cancelled_appointments"], d["past_appointments"])
        d["no_show_pct"] = _pct(d["no_show_appointments"], d["past_appointments"])
        d["readmission_pct"] = _pct(d["readmissions"], d["index_admissions"])

    # efficiency score = mean of (satisfaction/5, 1 - wait/max wait, 1 - LOS/max LOS) * 100
    max_wait = max((d["avg_wait_min"] or 0) for d in rows) or 1
    max_los = max((d["avg_los"] or 0) for d in rows) or 1
    for d in rows:
        parts = []
        if d["avg_satisfaction"] is not None:
            parts.append(d["avg_satisfaction"] / 5)
        if d["avg_wait_min"] is not None:
            parts.append(1 - d["avg_wait_min"] / max_wait)
        if d["avg_los"] is not None:
            parts.append(1 - d["avg_los"] / max_los)
        d["efficiency_score"] = round(100 * sum(parts) / len(parts), 2) if parts else None
    ranked = sorted(rows, key=lambda d: d["efficiency_score"] or -1, reverse=True)
    for i, d in enumerate(ranked, start=1):
        d["efficiency_rank"] = i
    if f.get("department_id"):
        rows = [d for d in rows if d["department_id"] == f["department_id"]]
    return rows


def alerts(f):
    cfg = current_app.config
    thresholds = {
        "occupancy_pct": cfg["ALERT_OCCUPANCY_PCT"], "cancellation_pct": cfg["ALERT_CANCELLATION_PCT"],
        "wait_minutes": cfg["ALERT_WAIT_MINUTES"], "satisfaction_min": cfg["ALERT_SATISFACTION_MIN"],
    }
    items = []
    for d in department_metrics(f):
        name = d["department_name"]
        if d["occupancy_pct"] > thresholds["occupancy_pct"]:
            items.append({"severity": "critical" if d["occupancy_pct"] >= 95 else "warning", "type": "occupancy",
                          "department": name,
                          "message": f"{name}: bed occupancy {d['occupancy_pct']}% is above {thresholds['occupancy_pct']:g}%"})
        if d["past_appointments"] and d["cancellation_pct"] > thresholds["cancellation_pct"]:
            items.append({"severity": "warning", "type": "cancellation", "department": name,
                          "message": f"{name}: appointment cancellation rate {d['cancellation_pct']}% is above {thresholds['cancellation_pct']:g}%"})
        if d["avg_wait_min"] is not None and d["avg_wait_min"] > thresholds["wait_minutes"]:
            items.append({"severity": "warning", "type": "waiting_time", "department": name,
                          "message": f"{name}: average waiting time {d['avg_wait_min']} min is above {thresholds['wait_minutes']:g} min"})
        if d["avg_satisfaction"] is not None and d["avg_satisfaction"] < thresholds["satisfaction_min"]:
            items.append({"severity": "warning", "type": "satisfaction", "department": name,
                          "message": f"{name}: patient satisfaction {d['avg_satisfaction']} is below {thresholds['satisfaction_min']:g}"})
    order = {"critical": 0, "warning": 1}
    items.sort(key=lambda a: order[a["severity"]])
    return {"thresholds": thresholds, "items": items}


# ------------------------------------------------------------------ chart datasets
def _window_end(f, table, col):
    return f.get("end_date") or scalar(f"SELECT MAX({col}) FROM {table} WHERE {col} <= ?",
                                       [date.today().isoformat()]) or date.today().isoformat()


def admissions_trend(f):
    w, p = _where(f, "admission_date", "department_id")
    monthly = query_all(f"""SELECT strftime('%Y-%m', admission_date) AS month, COUNT(*) AS admissions,
        SUM(admission_type = 'Emergency') AS emergency, SUM(admission_type = 'Urgent') AS urgent,
        SUM(admission_type = 'Scheduled') AS scheduled
        FROM admissions{w} GROUP BY month ORDER BY month""", p)
    end = datetime.strptime(_window_end(f, "admissions", "admission_date"), "%Y-%m-%d").date()
    start = end - timedelta(days=29)
    if f.get("start_date") and f["start_date"] > start.isoformat():
        start = datetime.strptime(f["start_date"], "%Y-%m-%d").date()
    days = {(start + timedelta(days=i)).isoformat(): {"admissions": 0, "discharges": 0}
            for i in range((end - start).days + 1)}
    sub = {"start_date": start.isoformat(), "end_date": end.isoformat(), "department_id": f.get("department_id")}
    w, p = _where(sub, "admission_date", "department_id")
    for r in query_all(f"SELECT admission_date AS d, COUNT(*) AS n FROM admissions{w} GROUP BY d", p):
        days[r["d"]]["admissions"] = r["n"]
    w, p = _where(sub, "discharge_date", "department_id")
    for r in query_all(f"SELECT discharge_date AS d, COUNT(*) AS n FROM discharges{w} GROUP BY d", p):
        days[r["d"]]["discharges"] = r["n"]
    daily = [{"date": d, **v} for d, v in days.items()]
    by_type = query_all(f"SELECT admission_type, COUNT(*) AS admissions FROM admissions"
                        f"{_where(f, 'admission_date', 'department_id')[0]} GROUP BY admission_type "
                        f"ORDER BY admissions DESC", _where(f, "admission_date", "department_id")[1])
    return {"monthly": monthly, "daily": daily, "by_type": by_type}


def bed_occupancy(f):
    bw, bp = _where(f, None, "b.department_id")
    by_dept = query_all(f"""SELECT d.department_name, COUNT(*) AS total_beds,
        SUM(b.bed_status = 'Occupied') AS occupied_beds, SUM(b.bed_status = 'Available') AS available_beds,
        ROUND(100.0 * SUM(b.bed_status = 'Occupied') / COUNT(*), 2) AS occupancy_pct
        FROM beds b JOIN departments d ON d.department_id = b.department_id{bw}
        GROUP BY d.department_id ORDER BY occupancy_pct DESC""", bp)
    ow, op = _where(f, "snapshot_date", "department_id")
    daily = query_all(f"""SELECT snapshot_date AS date, SUM(occupied_beds) AS occupied_beds,
        SUM(total_beds) AS total_beds, ROUND(100.0 * SUM(occupied_beds) / SUM(total_beds), 2) AS occupancy_pct
        FROM daily_operations{ow} GROUP BY snapshot_date ORDER BY snapshot_date""", op)
    peak = max(daily, key=lambda r: r["occupancy_pct"]) if daily else None
    by_type = query_all(f"""SELECT b.bed_type, COUNT(*) AS total_beds, SUM(b.bed_status='Occupied') AS occupied_beds
        FROM beds b{bw} GROUP BY b.bed_type ORDER BY total_beds DESC""", bp)
    return {"by_department": by_dept, "daily": daily, "peak": peak, "by_bed_type": by_type}


def appointments_overview(f):
    w, p = _where(f, "appointment_date", "department_id")
    status = query_all(f"""SELECT appointment_status AS status, COUNT(*) AS count FROM appointments{w}
        GROUP BY appointment_status ORDER BY count DESC""", p)
    w2, p2 = _where(f, "a.appointment_date", "a.department_id")
    by_dept = query_all(f"""SELECT d.department_name,
        COUNT(*) AS total, SUM(a.appointment_status='Completed') AS completed,
        SUM(a.appointment_status='Cancelled') AS cancelled, SUM(a.appointment_status='No-Show') AS no_show,
        ROUND(AVG(a.waiting_time_minutes), 1) AS avg_wait_min
        FROM appointments a JOIN departments d ON d.department_id = a.department_id{w2}
        GROUP BY d.department_id ORDER BY total DESC""", p2)
    monthly = query_all(f"""SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS total,
        SUM(appointment_status='Completed') AS completed, SUM(appointment_status='Cancelled') AS cancelled,
        SUM(appointment_status='No-Show') AS no_show
        FROM appointments{w} GROUP BY month ORDER BY month""", p)
    return {"status": status, "by_department": by_dept, "monthly": monthly}


def length_of_stay(f):
    w, p = _where(f, "a.discharge_date", "a.department_id", ["a.admission_status = 'Discharged'"])
    base = f"FROM admissions a JOIN departments d ON d.department_id = a.department_id{w}"
    by_dept = query_all(f"""SELECT d.department_name, COUNT(*) AS discharges, ROUND(AVG(a.length_of_stay), 2) AS avg_los,
        MAX(a.length_of_stay) AS max_los {base} GROUP BY d.department_id ORDER BY avg_los DESC""", p)
    by_type = query_all(f"""SELECT a.admission_type, COUNT(*) AS discharges, ROUND(AVG(a.length_of_stay), 2) AS avg_los
        {base} GROUP BY a.admission_type ORDER BY avg_los DESC""", p)
    distribution = query_all(f"""SELECT CASE WHEN a.length_of_stay <= 1 THEN '0-1 days'
        WHEN a.length_of_stay <= 3 THEN '2-3 days' WHEN a.length_of_stay <= 7 THEN '4-7 days'
        WHEN a.length_of_stay <= 14 THEN '8-14 days' ELSE '15+ days' END AS bucket,
        MIN(a.length_of_stay) AS sort_key, COUNT(*) AS discharges {base} GROUP BY bucket ORDER BY sort_key""", p)
    overall = scalar(f"SELECT AVG(a.length_of_stay) {base}", p)
    return {"overall_avg_los": _r(overall), "by_department": by_dept, "by_admission_type": by_type,
            "distribution": distribution}


def patient_satisfaction(f):
    w, p = _where(f, "f.feedback_date", "f.department_id")
    base = f"FROM patient_feedback f JOIN departments d ON d.department_id = f.department_id{w}"
    overall = query_one(f"SELECT ROUND(AVG(f.satisfaction_score), 2) AS avg_score, COUNT(*) AS responses {base}", p)
    distribution = query_all(f"""SELECT f.satisfaction_score AS score, COUNT(*) AS responses {base}
        GROUP BY f.satisfaction_score ORDER BY score""", p)
    by_dept = query_all(f"""SELECT d.department_name, ROUND(AVG(f.satisfaction_score), 2) AS avg_score,
        COUNT(*) AS responses {base} GROUP BY d.department_id ORDER BY avg_score DESC""", p)
    monthly = query_all(f"""SELECT strftime('%Y-%m', f.feedback_date) AS month,
        ROUND(AVG(f.satisfaction_score), 2) AS avg_score, COUNT(*) AS responses {base}
        GROUP BY month ORDER BY month""", p)
    return {"overall": overall, "distribution": distribution, "by_department": by_dept, "monthly": monthly}


def readmissions(f):
    overall = readmission_stats(f)
    w, p = _where(f, "a.discharge_date", "a.department_id", ["a.admission_status = 'Discharged'"])
    by_dept = query_all(f"""SELECT d.department_name, COUNT(*) AS index_admissions, SUM({READMIT_EXISTS}) AS readmissions,
        ROUND(100.0 * SUM({READMIT_EXISTS}) / COUNT(*), 2) AS readmission_pct
        FROM admissions a JOIN departments d ON d.department_id = a.department_id{w}
        GROUP BY d.department_id ORDER BY readmission_pct DESC""", p)
    monthly = query_all(f"""SELECT strftime('%Y-%m', a.discharge_date) AS month, COUNT(*) AS index_admissions,
        SUM({READMIT_EXISTS}) AS readmissions, ROUND(100.0 * SUM({READMIT_EXISTS}) / COUNT(*), 2) AS readmission_pct
        FROM admissions a{w} GROUP BY month ORDER BY month""", p)
    return {"definition": "Same patient re-admitted 1-30 days after a discharge (any department).",
            "overall": overall, "by_department": by_dept, "monthly": monthly}


def waiting_time(f):
    w, p = _where(f, "a.admission_date", "a.department_id")
    base = f"FROM admissions a JOIN departments d ON d.department_id = a.department_id{w}"
    by_dept = query_all(f"""SELECT d.department_name, ROUND(AVG(a.waiting_time_minutes), 1) AS avg_wait_min,
        MAX(a.waiting_time_minutes) AS max_wait_min, COUNT(*) AS admissions {base}
        GROUP BY d.department_id ORDER BY avg_wait_min DESC""", p)
    by_type = query_all(f"""SELECT a.admission_type, ROUND(AVG(a.waiting_time_minutes), 1) AS avg_wait_min,
        COUNT(*) AS admissions {base} GROUP BY a.admission_type ORDER BY avg_wait_min DESC""", p)
    distribution = query_all(f"""SELECT CASE WHEN a.waiting_time_minutes <= 15 THEN '0-15 min'
        WHEN a.waiting_time_minutes <= 30 THEN '16-30 min' WHEN a.waiting_time_minutes <= 60 THEN '31-60 min'
        WHEN a.waiting_time_minutes <= 120 THEN '61-120 min' ELSE '120+ min' END AS bucket,
        MIN(a.waiting_time_minutes) AS sort_key, COUNT(*) AS admissions {base} GROUP BY bucket ORDER BY sort_key""", p)
    aw, ap = _where(f, "a.appointment_date", "a.department_id", ["a.appointment_status = 'Completed'"])
    appt_by_dept = query_all(f"""SELECT d.department_name, ROUND(AVG(a.waiting_time_minutes), 1) AS avg_wait_min,
        COUNT(*) AS completed FROM appointments a JOIN departments d ON d.department_id = a.department_id{aw}
        GROUP BY d.department_id ORDER BY avg_wait_min DESC""", ap)
    overall = scalar(f"SELECT AVG(a.waiting_time_minutes) {base}", p)
    return {"overall_avg_wait_min": _r(overall, 1), "threshold_min": current_app.config["ALERT_WAIT_MINUTES"],
            "admissions_by_department": by_dept, "admissions_by_type": by_type,
            "distribution": distribution, "appointments_by_department": appt_by_dept}
