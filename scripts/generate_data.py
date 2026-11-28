"""
HospitalOps - Synthetic Hospital Operations Data Generator
==========================================================

Creates 10 fully SYNTHETIC / FICTITIOUS operational datasets in data/raw/.
No real patients, no real hospital. Educational / portfolio use only.

Run (from D:\\HospitalOps with the virtual environment active):
    python scripts\\generate_data.py
    python scripts\\generate_data.py --end-date 2026-11-30
    python scripts\\generate_data.py --synthea-dir D:\\synthea_sample_data_csv

Reproducibility: the random seed is fixed (42). The same --end-date always
produces exactly the same files. By default the end date is "today" so that
the dashboard's "Today's Admissions" KPI has data.

Optional Synthea input: if you download the free Synthea CSV sample
(https://synthetichealth.github.io/downloads.html) and pass the folder that
contains patients.csv, ages / genders / cities are sampled from Synthea's
synthetic population instead of the built-in distributions. Operational data
(beds, admissions, shifts, ...) is always generated here because Synthea
does not contain hospital operations metrics.

Note: a handful of deliberate "dirty" records (duplicate rows, inconsistent
gender spelling, blank cities) are injected into the RAW files so that
scripts/clean_data.py has realistic cleaning work to do. No impossible values
(negative waits, discharge before admission, over-capacity beds) are created.
"""
import argparse
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SEED = 42
WINDOW_DAYS = 180          # reporting window (about 6 months)
WARMUP_DAYS = 15           # simulated before the window so beds start realistically full
N_PATIENTS = 8000
N_APPOINTMENTS = 4200
N_FEEDBACK = 1800

# id, name, type, beds, mean length of stay (days), target occupancy, wait multiplier, satisfaction mean
DEPARTMENTS = [
    (1, "Emergency", "Emergency", 30, 1.6, 0.90, 1.55, 3.35),
    (2, "Cardiology", "Clinical", 22, 5.0, 0.84, 1.00, 4.15),
    (3, "Orthopedics", "Surgical", 18, 6.0, 0.80, 0.95, 3.95),
    (4, "Pediatrics", "Clinical", 16, 3.0, 0.70, 0.85, 4.30),
    (5, "General Medicine", "Clinical", 28, 4.0, 0.88, 1.15, 3.80),
    (6, "Neurology", "Clinical", 12, 6.0, 0.78, 1.00, 4.05),
    (7, "Oncology", "Clinical", 14, 7.0, 0.86, 0.90, 4.35),
    (8, "General Surgery", "Surgical", 20, 5.0, 0.82, 1.05, 3.95),
    (9, "Obstetrics & Gynecology", "Surgical", 14, 3.0, 0.74, 0.90, 4.25),
    (10, "Intensive Care Unit", "Critical Care", 12, 6.0, 0.92, 0.70, 3.90),
]
OUTPATIENT_DEPTS = [2, 3, 4, 5, 6, 7, 8, 9]
# appointment cancellation probability per department (Orthopedics deliberately high)
CANCEL_P = {2: 0.12, 3: 0.23, 4: 0.10, 5: 0.15, 6: 0.13, 7: 0.09, 8: 0.14, 9: 0.11}
NOSHOW_P = {2: 0.09, 3: 0.10, 4: 0.07, 5: 0.13, 6: 0.09, 7: 0.05, 8: 0.08, 9: 0.08}

CITIES = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Kolkata",
          "Pune", "Ahmedabad", "Jaipur", "Lucknow", "Kochi", "Bhubaneswar"]
CITY_W = [0.16, 0.15, 0.13, 0.11, 0.10, 0.08, 0.08, 0.05, 0.05, 0.04, 0.03, 0.02]
DISCHARGE_TYPES = ["Routine Home", "Home Health Care", "Transferred", "Left Against Medical Advice"]
DISCHARGE_W = [0.74, 0.13, 0.10, 0.03]


def parse_args():
    p = argparse.ArgumentParser(description="Generate synthetic HospitalOps data")
    p.add_argument("--end-date", default=date.today().isoformat(),
                   help="Last day of the reporting window (YYYY-MM-DD). Default: today")
    p.add_argument("--synthea-dir", default=None,
                   help="Optional folder containing Synthea patients.csv")
    return p.parse_args()


def build_patients(rng, end_date, synthea_dir):
    ids = np.arange(1, N_PATIENTS + 1)
    if synthea_dir and (Path(synthea_dir) / "patients.csv").exists():
        syn = pd.read_csv(Path(synthea_dir) / "patients.csv", usecols=["BIRTHDATE", "GENDER", "CITY"])
        sample = syn.sample(N_PATIENTS, replace=True, random_state=SEED).reset_index(drop=True)
        birth = pd.to_datetime(sample["BIRTHDATE"], errors="coerce")
        ages = ((pd.Timestamp(end_date) - birth).dt.days // 365).clip(0, 100).fillna(40).astype(int).to_numpy()
        genders = np.where(sample["GENDER"].str.upper().str.startswith("F"), "Female", "Male")
        cities = sample["CITY"].fillna("Unknown").astype(str).to_numpy()
        print(f"  Using Synthea demographics from {synthea_dir}")
    else:
        group = rng.choice(["child", "adult", "senior"], size=N_PATIENTS, p=[0.16, 0.58, 0.26])
        ages = np.where(group == "child", rng.integers(0, 18, N_PATIENTS),
                        np.where(group == "adult", rng.integers(18, 60, N_PATIENTS),
                                 rng.integers(60, 96, N_PATIENTS)))
        genders = rng.choice(["Male", "Female", "Other"], size=N_PATIENTS, p=[0.49, 0.49, 0.02])
        cities = rng.choice(CITIES, size=N_PATIENTS, p=CITY_W)
    frailty = rng.lognormal(0, 0.55, N_PATIENTS)  # some patients return more often
    frailty = frailty * np.where(ages >= 60, 1.3, 1.0)
    return pd.DataFrame({"patient_id": ids, "age": ages.astype(int), "gender": genders,
                         "city": cities, "_frailty": frailty})


def patient_pools(patients):
    pools = {}
    child = patients[patients.age < 18]
    adult = patients[patients.age >= 18]
    obg = patients[(patients.gender == "Female") & patients.age.between(16, 48)]
    for dept_id, *_ in DEPARTMENTS:
        if dept_id == 4:
            pool = child
        elif dept_id == 9:
            pool = obg
        elif dept_id == 1:
            pool = patients
        else:
            pool = adult
        w = pool["_frailty"].to_numpy()
        pools[dept_id] = (pool["patient_id"].to_numpy(), w / w.sum())
    return pools


def simulate_admissions(rng, start, pools):
    total_days = WARMUP_DAYS + WINDOW_DAYS
    occ = np.zeros((len(DEPARTMENTS), total_days + 60), dtype=int)
    rows = []
    for day_i in range(total_days):
        day = start - timedelta(days=WARMUP_DAYS) + timedelta(days=day_i)
        weekday_factor = 1.08 if day.weekday() < 5 else 0.82
        season = 1.0 + 0.08 * math.sin(2 * math.pi * day.timetuple().tm_yday / 365.0)
        for di, (dept_id, _name, _type, beds, mean_los, target, wait_mult, _sat) in enumerate(DEPARTMENTS):
            rate = target * beds / mean_los * weekday_factor * season * 1.12
            for _ in range(rng.poisson(rate)):
                los = int(max(1, min(30, round(rng.gamma(2.0, mean_los / 2.0)))))
                if (occ[di, day_i:day_i + los] >= beds).any():
                    continue  # no bed free for the whole stay -> patient diverted (not recorded)
                occ[di, day_i:day_i + los] += 1
                if dept_id == 1:
                    adm_type = "Emergency"
                elif dept_id == 10:
                    adm_type = rng.choice(["Emergency", "Urgent"], p=[0.6, 0.4])
                elif dept_id == 9:
                    adm_type = rng.choice(["Emergency", "Urgent", "Scheduled"], p=[0.35, 0.15, 0.5])
                else:
                    adm_type = rng.choice(["Emergency", "Urgent", "Scheduled"], p=[0.25, 0.15, 0.6])
                scale = {"Emergency": 22, "Urgent": 28, "Scheduled": 14}[adm_type]
                wait = int(max(0, round(rng.gamma(2.0, scale) * wait_mult)))
                ids, w = pools[dept_id]
                rows.append({
                    "patient_id": int(rng.choice(ids, p=w)),
                    "department_id": dept_id,
                    "admission_date": day,
                    "planned_discharge": day + timedelta(days=los),
                    "admission_type": adm_type,
                    "los": los,
                    "waiting_time_minutes": wait,
                    "discharge_type": rng.choice(DISCHARGE_TYPES, p=DISCHARGE_W),
                })
    return rows, occ


def main():
    args = parse_args()
    rng = np.random.default_rng(SEED)
    end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    start_date = end_date - timedelta(days=WINDOW_DAYS - 1)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Generating SYNTHETIC data for {start_date} .. {end_date} (seed={SEED})")

    # ---------------- departments ----------------
    departments = pd.DataFrame([{"department_id": d[0], "department_name": d[1], "department_type": d[2]}
                                for d in DEPARTMENTS])

    # ---------------- patients ----------------
    patients = build_patients(rng, end_date, args.synthea_dir)
    pools = patient_pools(patients)

    # ---------------- admissions ----------------
    adm_rows, occ = simulate_admissions(rng, start_date, pools)
    admissions = pd.DataFrame(adm_rows).sort_values(["admission_date", "department_id"]).reset_index(drop=True)
    admissions.insert(0, "admission_id", np.arange(1, len(admissions) + 1))
    discharged = admissions["planned_discharge"] <= end_date
    admissions["admission_status"] = np.where(discharged, "Discharged", "Admitted")
    admissions["discharge_date"] = np.where(discharged, admissions["planned_discharge"], None)
    admissions["length_of_stay"] = np.where(discharged, admissions["los"], None)
    admissions["discharge_type"] = np.where(discharged, admissions["discharge_type"], None)
    admissions = admissions[["admission_id", "patient_id", "department_id", "admission_date", "discharge_date",
                             "admission_type", "admission_status", "length_of_stay", "waiting_time_minutes",
                             "discharge_type", "planned_discharge"]]

    # ---------------- beds (current status = active admissions on end date) ----------------
    bed_rows, bed_id = [], 1
    active_counts = admissions[admissions.admission_status == "Admitted"].groupby("department_id").size()
    for dept_id, _name, _t, n_beds, *_ in DEPARTMENTS:
        occupied = int(active_counts.get(dept_id, 0))
        for i in range(n_beds):
            if dept_id == 10:
                btype = "ICU"
            elif dept_id == 1:
                btype = "Emergency"
            elif dept_id == 9:
                btype = "Maternity"
            elif dept_id == 4:
                btype = "Pediatric"
            else:
                btype = rng.choice(["General", "Semi-Private", "Private"], p=[0.65, 0.2, 0.15])
            bed_rows.append({"bed_id": bed_id, "department_id": dept_id, "bed_type": btype,
                             "bed_status": "Occupied" if i < occupied else "Available"})
            bed_id += 1
    beds = pd.DataFrame(bed_rows)

    # ---------------- appointments ----------------
    appt_rows = []
    future_days = 14
    for appt_id in range(1, N_APPOINTMENTS + 1):
        dept_id = int(rng.choice(OUTPATIENT_DEPTS))
        offset = int(rng.integers(0, WINDOW_DAYS + future_days))
        appt_date = start_date + timedelta(days=offset)
        while appt_date.weekday() == 6:  # outpatient clinics closed on Sunday
            appt_date += timedelta(days=1)
        ids, w = pools[dept_id]
        if appt_date > end_date:
            status, wait = "Scheduled", None
        else:
            r = rng.random()
            if r < CANCEL_P[dept_id]:
                status, wait = "Cancelled", None
            elif r < CANCEL_P[dept_id] + NOSHOW_P[dept_id]:
                status, wait = "No-Show", None
            else:
                mult = DEPARTMENTS[dept_id - 1][6]
                status, wait = "Completed", int(max(0, round(rng.gamma(2.0, 13) * mult)))
        appt_rows.append({"appointment_id": appt_id, "patient_id": int(rng.choice(ids, p=w)),
                          "department_id": dept_id, "appointment_date": appt_date,
                          "appointment_status": status, "waiting_time_minutes": wait})
    appointments = pd.DataFrame(appt_rows).sort_values("appointment_date").reset_index(drop=True)
    appointments["appointment_id"] = np.arange(1, len(appointments) + 1)

    # ---------------- patient registration dates ----------------
    first_seen = pd.concat([
        admissions[["patient_id", "admission_date"]].rename(columns={"admission_date": "d"}),
        appointments[["patient_id", "appointment_date"]].rename(columns={"appointment_date": "d"}),
    ]).groupby("patient_id")["d"].min()
    reg_dates = []
    for pid in patients.patient_id:
        if pid in first_seen.index:
            reg = first_seen[pid] - timedelta(days=int(rng.integers(0, 900)))
        else:
            reg = end_date - timedelta(days=int(rng.integers(0, 1100)))
        reg_dates.append(reg)
    patients["registration_date"] = reg_dates
    patients = patients[["patient_id", "age", "gender", "city", "registration_date"]]

    # ---------------- staff ----------------
    staff_rows, staff_id = [], 1
    for dept_id, _n, _t, n_beds, *_ in DEPARTMENTS:
        for _ in range(max(5, int(round(n_beds * 0.42)))):
            staff_rows.append({
                "staff_id": staff_id, "department_id": dept_id,
                "staff_role": rng.choice(["Doctor", "Nurse", "Technician", "Administrative"], p=[0.25, 0.5, 0.15, 0.10]),
                "employment_status": rng.choice(["Full-Time", "Part-Time", "Contract", "On Leave"], p=[0.75, 0.12, 0.10, 0.03]),
            })
            staff_id += 1
    staff = pd.DataFrame(staff_rows)

    # ---------------- staff shifts (last 28 days) ----------------
    shift_rows, shift_id = [], 1
    for s in staff.itertuples():
        if s.employment_status == "On Leave":
            continue
        p_work = 3 / 7 if s.employment_status == "Part-Time" else 5 / 7
        for d in range(28):
            if rng.random() > p_work:
                continue
            if s.staff_role == "Nurse" or s.department_id in (1, 10):
                stype = rng.choice(["Morning", "Evening", "Night"], p=[0.38, 0.34, 0.28])
            else:
                stype = rng.choice(["Morning", "Evening", "Night"], p=[0.7, 0.25, 0.05])
            base = 11.0 if stype == "Night" else 8.0
            hours = float(np.clip(round(rng.normal(base, 0.8), 1), 4, 12))
            shift_rows.append({"shift_id": shift_id, "staff_id": s.staff_id,
                               "shift_date": end_date - timedelta(days=27 - d),
                               "shift_type": stype, "hours_worked": hours})
            shift_id += 1
    staff_shifts = pd.DataFrame(shift_rows)

    # ---------------- discharges ----------------
    disc = admissions[admissions.admission_status == "Discharged"].copy()
    discharges = pd.DataFrame({
        "discharge_id": np.arange(1, len(disc) + 1),
        "admission_id": disc.admission_id.values, "patient_id": disc.patient_id.values,
        "department_id": disc.department_id.values, "discharge_date": disc.discharge_date.values,
        "discharge_type": disc.discharge_type.values, "length_of_stay": disc.length_of_stay.values,
    })

    # ---------------- patient feedback ----------------
    sample = disc.sample(min(N_FEEDBACK, len(disc)), random_state=SEED)
    fb_rows = []
    for i, a in enumerate(sample.itertuples(), start=1):
        sat_mean = DEPARTMENTS[a.department_id - 1][7]
        mean = sat_mean - 0.006 * (a.waiting_time_minutes - 45)
        score = int(np.clip(round(rng.normal(mean, 0.85)), 1, 5))
        fb_date = min(a.discharge_date + timedelta(days=int(rng.integers(0, 8))), end_date)
        fb_rows.append({"feedback_id": i, "patient_id": a.patient_id, "department_id": a.department_id,
                        "feedback_date": fb_date, "satisfaction_score": score})
    feedback = pd.DataFrame(fb_rows).sort_values("feedback_date").reset_index(drop=True)
    feedback["feedback_id"] = np.arange(1, len(feedback) + 1)

    # ---------------- daily operations ----------------
    adm_count = admissions.groupby(["admission_date", "department_id"]).size()
    dis_count = discharges.groupby(["discharge_date", "department_id"]).size()
    ops_rows, snap = [], 1
    for d in range(WINDOW_DAYS):
        day = start_date + timedelta(days=d)
        for di, (dept_id, _n, _t, beds_n, *_) in enumerate(DEPARTMENTS):
            occupied = int(occ[di, WARMUP_DAYS + d])
            ops_rows.append({"snapshot_id": snap, "snapshot_date": day, "department_id": dept_id,
                             "total_beds": beds_n, "occupied_beds": occupied,
                             "available_beds": beds_n - occupied,
                             "total_admissions": int(adm_count.get((day, dept_id), 0)),
                             "total_discharges": int(dis_count.get((day, dept_id), 0))})
            snap += 1
    daily_ops = pd.DataFrame(ops_rows)
    admissions = admissions.drop(columns=["planned_discharge"])

    # ---------------- inject a few realistic data-entry issues into RAW files ----------------
    raw_patients = patients.copy()
    idx = rng.choice(raw_patients.index, 40, replace=False)
    raw_patients.loc[idx[:20], "gender"] = raw_patients.loc[idx[:20], "gender"].str.lower()
    raw_patients.loc[idx[20:30], "gender"] = " " + raw_patients.loc[idx[20:30], "gender"] + " "
    raw_patients.loc[idx[30:40], "city"] = None
    raw_patients = pd.concat([raw_patients, raw_patients.sample(15, random_state=SEED)])
    raw_appointments = pd.concat([appointments, appointments.sample(12, random_state=SEED)])
    raw_feedback = pd.concat([feedback, feedback.sample(8, random_state=SEED)])

    files = {
        "patients.csv": raw_patients, "departments.csv": departments, "beds.csv": beds,
        "admissions.csv": admissions, "appointments.csv": raw_appointments, "staff.csv": staff,
        "staff_shifts.csv": staff_shifts, "discharges.csv": discharges,
        "patient_feedback.csv": raw_feedback, "daily_operations.csv": daily_ops,
    }
    for name, df in files.items():
        df.to_csv(RAW_DIR / name, index=False)
        print(f"  data/raw/{name:<22} {len(df):>6} rows")
    print("Done. All records are synthetic and fictitious.")


if __name__ == "__main__":
    main()
