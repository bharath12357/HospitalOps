"""
HospitalOps - Operations analysis from the SQLite database
==========================================================
Queries data/hospitalops.db, cross-checks SQL results against Pandas
calculations on the cleaned CSVs, and writes reports/operations_summary.md
with key business insights.

Run:  python scripts\\operations_analysis.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "hospitalops.db"
P = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "operations_summary.md"


def main():
    conn = sqlite3.connect(DB)
    q = lambda sql: pd.read_sql_query(sql, conn)
    kpi = q("SELECT * FROM hospital_kpi_summary").iloc[0]
    dept = q("SELECT * FROM department_performance ORDER BY admissions DESC")
    appt = q("SELECT * FROM appointment_performance ORDER BY cancellation_pct DESC")
    occ = q("SELECT * FROM bed_occupancy_summary ORDER BY avg_occupancy_pct DESC")
    monthly = q("SELECT * FROM monthly_admission_summary ORDER BY month")

    # ---- SQL vs Python cross-check ----
    a = pd.read_csv(P / "admissions.csv")
    ap = pd.read_csv(P / "appointments.csv")
    fb = pd.read_csv(P / "patient_feedback.csv")
    past = ap[ap.appointment_status.isin(["Completed", "Cancelled", "No-Show"])]
    checks = [
        ("Total admissions", kpi.total_admissions, len(a)),
        ("Avg waiting time", kpi.avg_waiting_time_min, round(a.waiting_time_minutes.mean(), 2)),
        ("Avg length of stay", kpi.avg_length_of_stay, round(a[a.admission_status == "Discharged"].length_of_stay.mean(), 2)),
        ("Completion %", kpi.appointment_completion_pct, round(100 * (past.appointment_status == "Completed").mean(), 2)),
        ("Avg satisfaction", kpi.avg_satisfaction, round(fb.satisfaction_score.mean(), 2)),
        ("30-day readmission %", kpi.readmission_30d_pct,
         round(100 * a[a.admission_status == "Discharged"].readmitted_30d.mean(), 2)),
    ]
    lines = ["# HospitalOps - Operations Summary (synthetic data)\n", "## SQL vs Python validation\n",
             "| Metric | SQL | Python | Match |", "|---|---|---|---|"]
    print("SQL vs Python validation")
    for name, sql_v, py_v in checks:
        match = abs(float(sql_v) - float(py_v)) < 0.011
        print(f"  {name:<22} SQL={sql_v:<10} Python={py_v:<10} {'OK' if match else 'MISMATCH'}")
        lines.append(f"| {name} | {sql_v} | {py_v} | {'Yes' if match else 'NO'} |")

    lines += ["\n## Hospital KPIs\n", "```", kpi.to_string(), "```",
              "\n## Department performance\n", "```", dept.to_string(index=False), "```",
              "\n## Bed occupancy (average daily)\n", "```", occ.to_string(index=False), "```",
              "\n## Appointment performance\n", "```", appt.to_string(index=False), "```",
              "\n## Monthly admissions\n", "```", monthly.to_string(index=False), "```"]

    # ---- insights generated from the numbers ----
    busiest = dept.iloc[0]
    hi_occ = occ.iloc[0]
    worst_wait = dept.sort_values("avg_wait_min", ascending=False).iloc[0]
    worst_sat = dept.sort_values("avg_satisfaction").iloc[0]
    best_sat = dept.sort_values("avg_satisfaction", ascending=False).iloc[0]
    worst_cancel = appt.iloc[0]
    insights = [
        f"{busiest.department_name} handles the most admissions ({busiest.admissions:,}, "
        f"{100 * busiest.admissions / kpi.total_admissions:.1f}% of all admissions).",
        f"{hi_occ.department_name} has the highest average daily bed occupancy ({hi_occ.avg_occupancy_pct}%), "
        f"leaving little surge capacity.",
        f"{worst_wait.department_name} has the longest average waiting time ({worst_wait.avg_wait_min} min) "
        f"and {worst_sat.department_name} the lowest satisfaction ({worst_sat.avg_satisfaction}); "
        f"{best_sat.department_name} scores highest ({best_sat.avg_satisfaction}).",
        f"{worst_cancel.department_name} has the highest appointment cancellation rate ({worst_cancel.cancellation_pct}%).",
        f"Overall bed occupancy is {kpi.bed_occupancy_pct}% and the 30-day readmission rate is {kpi.readmission_30d_pct}%.",
    ]
    lines += ["\n## Key insights (from synthetic data)\n"] + [f"- {i}" for i in insights]
    print("\nKey insights")
    for i in insights:
        print("  -", i)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    conn.close()
    print(f"\nSaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
