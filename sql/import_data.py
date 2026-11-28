"""
HospitalOps - Build the SQLite database from cleaned CSV files
==============================================================
Creates data/hospitalops.db using sql/schema.sql, loads data/processed/*.csv,
then creates the views in sql/views.sql. Registered users are kept.

Run:  python sql\\import_data.py
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
PROCESSED = ROOT / "data" / "processed"
DEFAULT_DB = ROOT / "data" / "hospitalops.db"

# load order respects foreign keys; value = columns kept in the database
TABLES = {
    "departments": ["department_id", "department_name", "department_type"],
    "patients": ["patient_id", "age", "gender", "city", "registration_date", "age_group"],
    "beds": ["bed_id", "department_id", "bed_type", "bed_status"],
    "admissions": ["admission_id", "patient_id", "department_id", "admission_date", "discharge_date",
                   "admission_type", "admission_status", "length_of_stay", "waiting_time_minutes", "discharge_type"],
    "appointments": ["appointment_id", "patient_id", "department_id", "appointment_date",
                     "appointment_status", "waiting_time_minutes"],
    "staff": ["staff_id", "department_id", "staff_role", "employment_status"],
    "staff_shifts": ["shift_id", "staff_id", "shift_date", "shift_type", "hours_worked"],
    "discharges": ["discharge_id", "admission_id", "patient_id", "department_id", "discharge_date",
                   "discharge_type", "length_of_stay"],
    "patient_feedback": ["feedback_id", "patient_id", "department_id", "feedback_date", "satisfaction_score"],
    "daily_operations": ["snapshot_id", "snapshot_date", "department_id", "total_beds", "occupied_beds",
                         "available_beds", "total_admissions", "total_discharges"],
}


def build_database(db_path=DEFAULT_DB, processed_dir=PROCESSED, verbose=True):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        for table, cols in TABLES.items():
            df = pd.read_csv(Path(processed_dir) / f"{table}.csv")[cols]
            df = df.astype(object).where(pd.notna(df), None)
            placeholders = ",".join("?" for _ in cols)
            conn.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})",
                             df.itertuples(index=False, name=None))
            if verbose:
                print(f"  {table:<18} {len(df):>6} rows imported")
        conn.executescript((SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        conn.commit()
        problems = conn.execute("PRAGMA foreign_key_check").fetchall()
        if problems:
            raise RuntimeError(f"Foreign key violations: {problems[:5]}")
        if verbose:
            print("  views created: hospital_kpi_summary, department_performance, monthly_admission_summary,")
            print("                 bed_occupancy_summary, appointment_performance")
    finally:
        conn.close()
    return db_path


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB
    print(f"Building SQLite database: {target}")
    build_database(target)
    print("Done. Database ready (synthetic data).")
