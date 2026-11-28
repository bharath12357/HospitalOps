"""
HospitalOps - Exploratory Data Analysis (Pandas + NumPy)
========================================================
Reads the cleaned CSVs in data/processed/ and prints / saves the EDA results
to reports/eda_summary.md. All numbers come from the (synthetic) data.

Run:  python scripts\\exploratory_analysis.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "eda_summary.md"
lines = ["# HospitalOps - Exploratory Data Analysis (synthetic data)\n"]


def section(title):
    lines.append(f"\n## {title}\n")
    print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)


def out(text):
    print(text)
    lines.append(text + "  ")


def table(df):
    text = df.to_string()
    print(text)
    lines.append("```\n" + text + "\n```")


def main():
    d = {n: pd.read_csv(P / f"{n}.csv") for n in
         ["patients", "departments", "beds", "admissions", "appointments", "staff", "staff_shifts",
          "discharges", "patient_feedback", "daily_operations"]}
    names = d["departments"].set_index("department_id")["department_name"]
    p, a, ap, fb, ops = d["patients"], d["admissions"], d["appointments"], d["patient_feedback"], d["daily_operations"]
    a["admission_date"] = pd.to_datetime(a["admission_date"])

    section("1. Patient analysis")
    out(f"Total patients: {len(p):,}")
    out(f"Age: mean {p.age.mean():.1f}, median {p.age.median():.0f}, min {p.age.min()}, max {p.age.max()}")
    table(p["age_group"].value_counts().sort_index().rename("patients").to_frame())
    table((p["gender"].value_counts(normalize=True) * 100).round(2).rename("pct").to_frame())
    reg = pd.to_datetime(p["registration_date"]).dt.to_period("Q").value_counts().sort_index().tail(8)
    table(reg.rename("registrations (last 8 quarters)").to_frame())
    table(p["city"].value_counts().rename("patients").to_frame())

    section("2. Admission analysis")
    out(f"Total admissions: {len(a):,}")
    table(a["department_id"].map(names).value_counts().rename("admissions").to_frame())
    table(a["admission_type"].value_counts().rename("admissions").to_frame())
    daily = a.groupby("admission_date").size()
    out(f"Daily admissions: mean {daily.mean():.1f}, min {daily.min()}, max {daily.max()} (on {daily.idxmax().date()})")
    table(a.groupby(a["admission_date"].dt.to_period("M")).size().rename("admissions").to_frame())
    out(f"Average length of stay (discharged): {a['length_of_stay'].mean():.2f} days")

    section("3. Bed occupancy")
    beds = d["beds"]
    occupied = (beds.bed_status == "Occupied").sum()
    out(f"Total beds: {len(beds)} | Occupied: {occupied} | Available: {len(beds) - occupied} | "
        f"Occupancy: {100 * occupied / len(beds):.2f}%")
    dept_occ = ops.groupby("department_id").apply(
        lambda g: 100 * g.occupied_beds.sum() / g.total_beds.sum(), include_groups=False).round(2)
    dept_occ.index = dept_occ.index.map(names)
    table(dept_occ.sort_values(ascending=False).rename("avg daily occupancy %").to_frame())
    hosp = ops.groupby("snapshot_date")[["occupied_beds", "total_beds"]].sum()
    hosp["pct"] = 100 * hosp.occupied_beds / hosp.total_beds
    out(f"Peak hospital occupancy: {hosp.pct.max():.2f}% on {hosp.pct.idxmax()}")
    weekday = pd.to_datetime(hosp.index).day_name()
    table(hosp.groupby(weekday)["pct"].mean().round(2).rename("avg occupancy % by weekday").to_frame())

    section("4. Appointment analysis")
    out(f"Total appointments: {len(ap):,}")
    table(ap["appointment_status"].value_counts().rename("appointments").to_frame())
    past = ap[ap.appointment_status.isin(["Completed", "Cancelled", "No-Show"])]
    out(f"Completion rate: {100 * (past.appointment_status == 'Completed').mean():.2f}% | "
        f"Cancellation: {100 * (past.appointment_status == 'Cancelled').mean():.2f}% | "
        f"No-show: {100 * (past.appointment_status == 'No-Show').mean():.2f}%")
    out(f"Average waiting time (completed): {ap['waiting_time_minutes'].mean():.1f} min")

    section("5. Staff analysis")
    st, sh = d["staff"], d["staff_shifts"]
    out(f"Total staff: {len(st)}")
    table(pd.crosstab(st["department_id"].map(names), st["staff_role"]))
    table(sh["shift_type"].value_counts().rename("shifts").to_frame())
    out(f"Total hours worked (last 28 days): {sh.hours_worked.sum():,.1f}")
    active = (a["admission_status"] == "Admitted").sum()
    out(f"Staff-to-current-inpatient ratio: {len(st) / max(active, 1):.2f} staff per admitted patient")
    out(f"Admissions per staff member (window): {len(a) / len(st):.1f}")

    section("6. Discharge analysis")
    dis = d["discharges"]
    out(f"Total discharges: {len(dis):,} | Average LOS: {dis.length_of_stay.mean():.2f} days")
    table(pd.to_datetime(dis.discharge_date).dt.to_period("M").value_counts().sort_index().rename("discharges").to_frame())
    table(dis["discharge_type"].value_counts().rename("discharges").to_frame())
    idx = a[a.admission_status == "Discharged"]
    out("Readmission definition: same patient admitted again 1-30 days after a discharge.")
    out(f"30-day readmission rate: {100 * idx.readmitted_30d.mean():.2f}% "
        f"({int(idx.readmitted_30d.sum())} of {len(idx)} discharges)")

    section("7. Patient satisfaction")
    out(f"Average satisfaction: {fb.satisfaction_score.mean():.2f} / 5 (n={len(fb)})")
    table(fb.groupby(fb.department_id.map(names))["satisfaction_score"].mean().round(2)
          .sort_values(ascending=False).rename("avg score").to_frame())
    table(fb["satisfaction_score"].value_counts().sort_index().rename("responses").to_frame())
    table(fb.groupby("feedback_month")["satisfaction_score"].mean().round(2).rename("monthly avg").to_frame())
    corr = np.corrcoef(*a.merge(fb, on=["patient_id", "department_id"])[["waiting_time_minutes", "satisfaction_score"]].T.values)[0, 1]
    out(f"Correlation between admission waiting time and satisfaction: {corr:.2f}")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
