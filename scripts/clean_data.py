"""
HospitalOps - Data Cleaning & Validation
========================================
Reads data/raw/*.csv, cleans and validates them, adds calculated columns and
writes data/processed/*.csv plus reports/data_quality_report.md.

Run:  python scripts\\clean_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

DATE_COLS = {
    "patients": ["registration_date"],
    "admissions": ["admission_date", "discharge_date"],
    "appointments": ["appointment_date"],
    "staff_shifts": ["shift_date"],
    "discharges": ["discharge_date"],
    "patient_feedback": ["feedback_date"],
    "daily_operations": ["snapshot_date"],
}
PK = {
    "patients": "patient_id", "departments": "department_id", "beds": "bed_id",
    "admissions": "admission_id", "appointments": "appointment_id", "staff": "staff_id",
    "staff_shifts": "shift_id", "discharges": "discharge_id",
    "patient_feedback": "feedback_id", "daily_operations": "snapshot_id",
}
log = []


def note(msg):
    print(msg)
    log.append(msg)


def load():
    tables = {}
    for name in PK:
        df = pd.read_csv(RAW / f"{name}.csv")
        for c in DATE_COLS.get(name, []):
            df[c] = pd.to_datetime(df[c], errors="coerce")
        tables[name] = df
        note(f"- Loaded `{name}`: {len(df)} rows, {df.shape[1]} columns")
    return tables


def check_missing(tables):
    note("\n## Missing values")
    allowed_null = {"admissions": {"discharge_date", "length_of_stay", "discharge_type"},
                    "appointments": {"waiting_time_minutes"}}
    for name, df in tables.items():
        nulls = df.isna().sum()
        nulls = nulls[nulls > 0]
        for col, n in nulls.items():
            kind = "expected (open / not completed records)" if col in allowed_null.get(name, set()) else "UNEXPECTED"
            note(f"- `{name}.{col}`: {n} missing - {kind}")
    p = tables["patients"]
    n = p["city"].isna().sum()
    p["city"] = p["city"].fillna("Unknown").astype(str).str.strip().str.title()
    note(f"- Filled {n} missing patient cities with 'Unknown'")


def remove_duplicates(tables):
    note("\n## Duplicate records")
    for name, df in tables.items():
        before = len(df)
        df = df.drop_duplicates().drop_duplicates(subset=[PK[name]], keep="first")
        tables[name] = df.reset_index(drop=True)
        note(f"- `{name}`: removed {before - len(df)} duplicate rows")


def standardise(tables):
    note("\n## Standardisation & data types")
    p = tables["patients"]
    p["gender"] = p["gender"].astype(str).str.strip().str.title()
    note(f"- Patient gender values after cleaning: {sorted(p['gender'].unique())}")
    for name, df in tables.items():
        for c in DATE_COLS.get(name, []):
            bad = df[c].isna().sum() if c not in ("discharge_date",) or name != "admissions" else 0
            if bad and not (name == "admissions" and c == "discharge_date"):
                note(f"- `{name}.{c}`: {bad} unparseable dates")
        df[PK[name]] = df[PK[name]].astype(int)


def check_invalid(tables):
    note("\n## Invalid values / business rules")
    a, ap, fb, ops, p = (tables[k] for k in ["admissions", "appointments", "patient_feedback", "daily_operations", "patients"])
    checks = {
        "Discharge date before admission date": (a["discharge_date"] < a["admission_date"]).sum(),
        "Negative admission waiting times": (a["waiting_time_minutes"] < 0).sum(),
        "Negative appointment waiting times": (ap["waiting_time_minutes"] < 0).sum(),
        "Satisfaction outside 1-5": (~fb["satisfaction_score"].between(1, 5)).sum(),
        "Occupied beds > total beds": (ops["occupied_beds"] > ops["total_beds"]).sum(),
        "available + occupied != total": (ops["available_beds"] + ops["occupied_beds"] != ops["total_beds"]).sum(),
        "Age outside 0-120": (~p["age"].between(0, 120)).sum(),
        "Discharged without discharge date": ((a["admission_status"] == "Discharged") & a["discharge_date"].isna()).sum(),
    }
    for k, v in checks.items():
        note(f"- {k}: {int(v)}")
    # enforce rules defensively (drop any violators)
    tables["admissions"] = a[~(a["discharge_date"] < a["admission_date"]) & (a["waiting_time_minutes"] >= 0)]
    tables["patient_feedback"] = fb[fb["satisfaction_score"].between(1, 5)]
    tables["daily_operations"] = ops[ops["occupied_beds"] <= ops["total_beds"]]


def check_foreign_keys(tables):
    note("\n## Foreign key validation")
    fks = [
        ("beds", "department_id", "departments"), ("admissions", "patient_id", "patients"),
        ("admissions", "department_id", "departments"), ("appointments", "patient_id", "patients"),
        ("appointments", "department_id", "departments"), ("staff", "department_id", "departments"),
        ("staff_shifts", "staff_id", "staff"), ("discharges", "admission_id", "admissions"),
        ("patient_feedback", "patient_id", "patients"), ("patient_feedback", "department_id", "departments"),
        ("daily_operations", "department_id", "departments"),
    ]
    for child, col, parent in fks:
        valid = tables[child][col].isin(tables[parent][PK[parent]])
        note(f"- `{child}.{col}` -> `{parent}`: {int((~valid).sum())} orphan rows")
        tables[child] = tables[child][valid]


def check_outliers(tables):
    note("\n## Outliers (IQR rule, flagged not removed - they are plausible)")
    for name, col in [("admissions", "waiting_time_minutes"), ("admissions", "length_of_stay"),
                      ("appointments", "waiting_time_minutes"), ("staff_shifts", "hours_worked")]:
        s = tables[name][col].dropna()
        q1, q3 = s.quantile([0.25, 0.75])
        upper = q3 + 1.5 * (q3 - q1)
        note(f"- `{name}.{col}`: {int((s > upper).sum())} values above {upper:.1f} (max {s.max():.1f})")


def add_calculated(tables):
    note("\n## Calculated columns")
    p = tables["patients"]
    p["age_group"] = pd.cut(p["age"], [-1, 17, 34, 49, 64, 200], labels=["0-17", "18-34", "35-49", "50-64", "65+"]).astype(str)
    a = tables["admissions"].sort_values(["patient_id", "admission_date"]).copy()
    a["admission_month"] = a["admission_date"].dt.strftime("%Y-%m")
    a["admission_weekday"] = a["admission_date"].dt.day_name()
    a["los_category"] = pd.cut(a["length_of_stay"], [-1, 1, 3, 7, 14, 1000],
                               labels=["0-1 days", "2-3 days", "4-7 days", "8-14 days", "15+ days"]).astype(str).replace("nan", "")
    # 30-day readmission flag on the INDEX admission: same patient admitted again
    # 1-30 days after this admission's discharge date.
    flags = []
    for pid, grp in a.groupby("patient_id", sort=False):
        dates = grp["admission_date"].to_numpy()
        for dis in grp["discharge_date"].to_numpy():
            if pd.isna(dis):
                flags.append(0)
                continue
            gap = (dates - dis).astype("timedelta64[D]").astype(int)
            flags.append(int(((gap >= 1) & (gap <= 30)).any()))
    a["readmitted_30d"] = flags
    tables["admissions"] = a.sort_values("admission_id").reset_index(drop=True)
    ap = tables["appointments"]
    ap["appointment_month"] = ap["appointment_date"].dt.strftime("%Y-%m")
    fb = tables["patient_feedback"]
    fb["feedback_month"] = fb["feedback_date"].dt.strftime("%Y-%m")
    fb["sentiment"] = np.select([fb["satisfaction_score"] <= 2, fb["satisfaction_score"] == 3], ["Negative", "Neutral"], "Positive")
    ops = tables["daily_operations"]
    ops["occupancy_pct"] = (ops["occupied_beds"] / ops["total_beds"] * 100).round(2)
    note("- patients.age_group, admissions.admission_month / admission_weekday / los_category / readmitted_30d,")
    note("  appointments.appointment_month, patient_feedback.feedback_month / sentiment, daily_operations.occupancy_pct")


def export(tables):
    OUT.mkdir(parents=True, exist_ok=True)
    note("\n## Exported cleaned files")
    for name, df in tables.items():
        df = df.copy()
        for c in DATE_COLS.get(name, []):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
        for c in ("length_of_stay", "waiting_time_minutes"):
            if c in df.columns and name in ("admissions", "appointments", "discharges"):
                df[c] = df[c].astype("Int64")
        df.to_csv(OUT / f"{name}.csv", index=False)
        note(f"- data/processed/{name}.csv: {len(df)} rows")


def main():
    log.append("# HospitalOps Data Quality Report (synthetic data)\n")
    tables = load()
    check_missing(tables)
    remove_duplicates(tables)
    standardise(tables)
    check_invalid(tables)
    check_foreign_keys(tables)
    check_outliers(tables)
    add_calculated(tables)
    export(tables)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "data_quality_report.md").write_text("\n".join(log), encoding="utf-8")
    print("\nSaved reports/data_quality_report.md")


if __name__ == "__main__":
    main()
