"""Analytics accuracy tests (SQL vs Python) and data-quality tests."""
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"


@pytest.fixture(scope="module")
def frames():
    return {n: pd.read_csv(PROCESSED / f"{n}.csv") for n in
            ["patients", "departments", "beds", "admissions", "appointments", "staff", "staff_shifts",
             "discharges", "patient_feedback", "daily_operations"]}


# ---------------- data quality ----------------
def test_no_missing_required_values(frames):
    assert frames["patients"][["patient_id", "age", "gender", "city", "registration_date"]].notna().all().all()
    a = frames["admissions"]
    assert a[["patient_id", "department_id", "admission_date", "admission_type", "waiting_time_minutes"]].notna().all().all()


def test_no_duplicates(frames):
    pk = {"patients": "patient_id", "admissions": "admission_id", "appointments": "appointment_id",
          "patient_feedback": "feedback_id", "beds": "bed_id"}
    for name, col in pk.items():
        assert not frames[name][col].duplicated().any(), name


def test_foreign_keys_valid(frames):
    assert frames["admissions"]["patient_id"].isin(frames["patients"]["patient_id"]).all()
    assert frames["admissions"]["department_id"].isin(frames["departments"]["department_id"]).all()
    assert frames["appointments"]["patient_id"].isin(frames["patients"]["patient_id"]).all()
    assert frames["staff_shifts"]["staff_id"].isin(frames["staff"]["staff_id"]).all()
    assert frames["discharges"]["admission_id"].isin(frames["admissions"]["admission_id"]).all()


def test_no_negative_waiting_times(frames):
    assert (frames["admissions"]["waiting_time_minutes"] >= 0).all()
    assert (frames["appointments"]["waiting_time_minutes"].dropna() >= 0).all()


def test_valid_admission_dates(frames):
    a = frames["admissions"].dropna(subset=["discharge_date"])
    assert (pd.to_datetime(a["discharge_date"]) >= pd.to_datetime(a["admission_date"])).all()


def test_bed_occupancy_within_capacity(frames):
    ops = frames["daily_operations"]
    assert (ops["occupied_beds"] <= ops["total_beds"]).all()
    assert (ops["occupied_beds"] + ops["available_beds"] == ops["total_beds"]).all()


def test_minimum_volumes(frames):
    assert len(frames["patients"]) >= 500 and len(frames["admissions"]) >= 1000
    assert len(frames["departments"]) >= 8 and len(frames["beds"]) >= 150
    assert len(frames["staff"]) >= 30 and len(frames["appointments"]) >= 1000
    assert len(frames["patient_feedback"]) >= 500
    assert frames["patient_feedback"]["satisfaction_score"].between(1, 5).all()


# ---------------- SQL vs Python ----------------
def test_sql_totals_match_python(db_path, frames):
    conn = sqlite3.connect(db_path)
    for table, name in [("patients", "patients"), ("appointments", "appointments"), ("beds", "beds"),
                        ("patient_feedback", "patient_feedback"), ("staff", "staff")]:
        assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == len(frames[name]), table
    conn.close()


def test_api_kpis_match_python(analyst_client, frames):
    k = analyst_client.get("/api/dashboard/summary").get_json()["data"]["kpis"]
    a, beds, ap, fb = frames["admissions"], frames["beds"], frames["appointments"], frames["patient_feedback"]
    # These tests run on a session DB shared with CRUD tests, so compare with tolerance.
    assert abs(k["total_admissions"] - len(a)) <= 5
    occupied = (beds["bed_status"] == "Occupied").sum()
    assert k["total_beds"] == len(beds)
    assert abs(k["occupied_beds"] - occupied) <= 5
    # bed occupancy formula
    assert k["bed_occupancy_pct"] == round(100 * k["occupied_beds"] / k["total_beds"], 2)
    assert k["available_beds"] == k["total_beds"] - k["occupied_beds"]
    assert abs(k["avg_waiting_time_min"] - a["waiting_time_minutes"].mean()) < 0.5
    d = a[a["admission_status"] == "Discharged"]
    assert abs(k["avg_length_of_stay"] - d["length_of_stay"].mean()) < 0.05
    past = ap[ap["appointment_status"].isin(["Completed", "Cancelled", "No-Show"])]
    completion = 100 * (past["appointment_status"] == "Completed").mean()
    assert abs(k["appointment_completion_pct"] - completion) < 0.5
    assert abs(k["patient_satisfaction"] - fb["satisfaction_score"].mean()) < 0.01


def test_readmission_rate_sql_matches_python(db_path, frames):
    """Python flag from clean_data.py vs SQL EXISTS logic in the hospital_kpi_summary view."""
    a = frames["admissions"]
    d = a[a["admission_status"] == "Discharged"]
    py_rate = round(100 * d["readmitted_30d"].mean(), 2)
    fresh = Path(db_path).with_name("readmit_check.db")
    import sys
    sys.path.insert(0, str(ROOT / "sql"))
    from import_data import build_database
    build_database(fresh, verbose=False)
    conn = sqlite3.connect(fresh)
    sql_rate = conn.execute("SELECT readmission_30d_pct FROM hospital_kpi_summary").fetchone()[0]
    conn.close()
    assert sql_rate == py_rate


def test_analytics_endpoints(analyst_client):
    perf = analyst_client.get("/api/analytics/department-performance").get_json()["data"]
    assert [p["efficiency_rank"] for p in perf] == list(range(1, len(perf) + 1))
    los = analyst_client.get("/api/analytics/length-of-stay").get_json()["data"]
    assert los["overall_avg_los"] > 0 and los["by_admission_type"]
    sat = analyst_client.get("/api/analytics/patient-satisfaction").get_json()["data"]
    assert sum(r["responses"] for r in sat["distribution"]) == sat["overall"]["responses"]
    re = analyst_client.get("/api/analytics/readmissions").get_json()["data"]
    o = re["overall"]
    assert o["readmission_rate"] == round(100 * o["readmissions"] / o["index_admissions"], 2)
    wt = analyst_client.get("/api/analytics/waiting-time").get_json()["data"]
    assert wt["overall_avg_wait_min"] > 0 and wt["distribution"]
