"""Dashboard, CRUD and department API tests."""
from datetime import date


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.get_json()["data"]["database"] == "ok"


def test_dashboard_summary_has_all_12_kpis(analyst_client):
    r = analyst_client.get("/api/dashboard/summary")
    assert r.status_code == 200
    data = r.get_json()["data"]
    for key in ["total_patients", "total_admissions", "todays_admissions", "total_discharges", "available_beds",
                "occupied_beds", "bed_occupancy_pct", "avg_waiting_time_min", "avg_length_of_stay",
                "appointment_completion_pct", "patient_satisfaction", "readmission_rate_30d"]:
        assert data["kpis"][key] is not None, key
    assert "items" in data["alerts"] and "thresholds" in data["alerts"]
    assert data["updated_at"]


def test_dashboard_filters(analyst_client):
    full = analyst_client.get("/api/dashboard/summary").get_json()["data"]["kpis"]
    f = analyst_client.get("/api/dashboard/summary?department_id=1").get_json()["data"]["kpis"]
    assert 0 < f["total_admissions"] < full["total_admissions"]
    assert analyst_client.get("/api/dashboard/summary?start_date=2026-13-01").status_code == 400
    assert analyst_client.get("/api/dashboard/summary?start_date=2026-10-01&end_date=2026-09-01").status_code == 400


def test_dashboard_chart_endpoints(analyst_client):
    for url, key in [("/api/dashboard/admissions", "monthly"), ("/api/dashboard/bed-occupancy", "by_department"),
                     ("/api/dashboard/appointments", "status")]:
        r = analyst_client.get(url)
        assert r.status_code == 200 and len(r.get_json()["data"][key]) > 0, url
    depts = analyst_client.get("/api/dashboard/departments").get_json()["data"]
    assert len(depts) >= 8


def test_patients_crud(admin_client):
    h = {"X-CSRF-Token": admin_client.csrf}
    r = admin_client.get("/api/patients?page=1&page_size=10")
    body = r.get_json()["data"]
    assert r.status_code == 200 and len(body["items"]) == 10 and body["total"] >= 500
    assert admin_client.post("/api/patients", json={"age": 200, "gender": "Male", "city": "Pune"}, headers=h).status_code == 400
    created = admin_client.post("/api/patients", json={"age": 30, "gender": "Female", "city": "pune"}, headers=h)
    assert created.status_code == 201
    pid = created.get_json()["data"]["patient_id"]
    assert created.get_json()["data"]["age_group"] == "18-34"
    upd = admin_client.put(f"/api/patients/{pid}", json={"age": 70}, headers=h)
    assert upd.status_code == 200 and upd.get_json()["data"]["age_group"] == "65+"
    detail = admin_client.get(f"/api/patients/{pid}").get_json()["data"]
    assert detail["summary"]["total_admissions"] == 0
    assert admin_client.delete(f"/api/patients/{pid}", headers=h).status_code == 200
    assert admin_client.get(f"/api/patients/{pid}").status_code == 404
    assert admin_client.delete("/api/patients/1", headers=h).status_code in (409, 200)


def test_patient_search(analyst_client):
    r = analyst_client.get("/api/patients?search=Mumbai")
    assert r.status_code == 200
    assert all(p["city"] == "Mumbai" for p in r.get_json()["data"]["items"])


def test_admissions_api_and_bed_flow(admin_client):
    h = {"X-CSRF-Token": admin_client.csrf}
    lst = admin_client.get("/api/admissions?admission_type=Emergency&page_size=5").get_json()["data"]
    assert all(a["admission_type"] == "Emergency" for a in lst["items"])
    before = admin_client.get("/api/dashboard/summary").get_json()["data"]["kpis"]
    p = admin_client.post("/api/patients", json={"age": 45, "gender": "Male", "city": "Delhi"}, headers=h).get_json()["data"]
    depts = admin_client.get("/api/departments").get_json()["data"]
    dept = next(d for d in depts if d["available_beds"] > 0)
    r = admin_client.post("/api/admissions", json={"patient_id": p["patient_id"], "department_id": dept["department_id"],
                                                   "admission_type": "Urgent", "waiting_time_minutes": 25}, headers=h)
    assert r.status_code == 201, r.get_json()
    adm_id = r.get_json()["data"]["admission_id"]
    after = admin_client.get("/api/dashboard/summary").get_json()["data"]["kpis"]
    assert after["total_admissions"] == before["total_admissions"] + 1
    assert after["occupied_beds"] == before["occupied_beds"] + 1
    assert admin_client.get(f"/api/admissions/{adm_id}").status_code == 200
    d = admin_client.put(f"/api/admissions/{adm_id}/discharge", json={"discharge_date": date.today().isoformat()}, headers=h)
    assert d.status_code == 200 and d.get_json()["data"]["admission_status"] == "Discharged"
    final = admin_client.get("/api/dashboard/summary").get_json()["data"]["kpis"]
    assert final["occupied_beds"] == before["occupied_beds"]
    assert final["total_discharges"] == before["total_discharges"] + 1


def test_appointments_api(analyst_client):
    h = {"X-CSRF-Token": analyst_client.csrf}
    lst = analyst_client.get("/api/appointments?status=Cancelled&page_size=5").get_json()["data"]
    assert all(a["appointment_status"] == "Cancelled" for a in lst["items"])
    r = analyst_client.post("/api/appointments", json={"patient_id": 1, "department_id": 2,
                                                       "appointment_date": date.today().isoformat()}, headers=h)
    assert r.status_code == 201
    appt_id = r.get_json()["data"]["appointment_id"]
    bad = analyst_client.put(f"/api/appointments/{appt_id}", json={"appointment_status": "Completed"}, headers=h)
    assert bad.status_code == 400  # waiting time required for completed
    ok = analyst_client.put(f"/api/appointments/{appt_id}", json={"appointment_status": "Completed",
                                                                  "waiting_time_minutes": 20}, headers=h)
    assert ok.status_code == 200 and ok.get_json()["data"]["waiting_time_minutes"] == 20
    assert analyst_client.put("/api/appointments/99999999", json={}, headers=h).status_code == 404


def test_departments_api(analyst_client):
    r = analyst_client.get("/api/departments")
    assert r.status_code == 200
    for d in r.get_json()["data"]:
        assert d["occupied_beds"] <= d["total_beds"]


def test_reports_download(analyst_client):
    csv_r = analyst_client.get("/api/reports/kpi_summary?format=csv")
    assert csv_r.status_code == 200 and "Total Admissions" in csv_r.get_data(as_text=True)
    xlsx_r = analyst_client.get("/api/reports/department_performance?format=xlsx")
    assert xlsx_r.status_code == 200 and xlsx_r.data[:2] == b"PK"
    assert analyst_client.get("/api/reports/unknown").status_code == 404
