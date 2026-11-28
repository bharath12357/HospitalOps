"""
HospitalOps - Matplotlib charts from the SQLite database
========================================================
Creates 8 PNG charts in reports/charts/.

Run:  python scripts\\create_charts.py
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no window needed
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "hospitalops.db"
OUT = ROOT / "reports" / "charts"
NAVY, BLUE, LIGHT, CORAL, GREEN = "#13315c", "#2a6f97", "#61a5c2", "#e07a5f", "#2a9d8f"

plt.rcParams.update({"figure.figsize": (10, 5.5), "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "font.size": 10})


def save(fig, name):
    fig.text(0.99, 0.01, "Synthetic data - HospitalOps", ha="right", fontsize=8, color="#888")
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=130)
    plt.close(fig)
    print(f"  reports/charts/{name}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    q = lambda sql: pd.read_sql_query(sql, conn)

    m = q("SELECT * FROM monthly_admission_summary ORDER BY month")
    fig, ax = plt.subplots()
    ax.plot(m.month, m.admissions, marker="o", color=NAVY, lw=2.5, label="All")
    ax.plot(m.month, m.emergency_admissions, marker="o", color=CORAL, label="Emergency")
    ax.plot(m.month, m.scheduled_admissions, marker="o", color=LIGHT, label="Scheduled")
    ax.set(title="Monthly admissions (first/last month may be partial)", ylabel="Admissions")
    ax.legend()
    save(fig, "01_monthly_admissions.png")

    d = q("SELECT department_name, admissions FROM department_performance ORDER BY admissions")
    fig, ax = plt.subplots()
    ax.barh(d.department_name, d.admissions, color=NAVY)
    ax.set(title="Admissions by department", xlabel="Admissions")
    save(fig, "02_department_admissions.png")

    o = q("SELECT department_name, avg_occupancy_pct FROM bed_occupancy_summary ORDER BY avg_occupancy_pct")
    fig, ax = plt.subplots()
    ax.barh(o.department_name, o.avg_occupancy_pct, color=[CORAL if v > 85 else BLUE for v in o.avg_occupancy_pct])
    ax.axvline(85, color="red", ls="--", lw=1, label="85% alert threshold")
    ax.set(title="Average daily bed occupancy by department", xlabel="Occupancy %", xlim=(0, 100))
    ax.legend()
    save(fig, "03_bed_occupancy.png")

    s = q("SELECT appointment_status, COUNT(*) n FROM appointments GROUP BY appointment_status")
    colors = {"Completed": GREEN, "Cancelled": CORAL, "No-Show": "#f4a261", "Scheduled": BLUE}
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.pie(s.n, labels=s.appointment_status, autopct="%1.1f%%", startangle=90,
           colors=[colors[x] for x in s.appointment_status], wedgeprops={"width": 0.45})
    ax.set_title("Appointment status distribution")
    save(fig, "04_appointment_status.png")

    w = q("SELECT waiting_time_minutes FROM admissions")
    fig, ax = plt.subplots()
    ax.hist(w.waiting_time_minutes, bins=40, color=BLUE, edgecolor="white")
    ax.axvline(w.waiting_time_minutes.mean(), color=CORAL, ls="--", label=f"Mean {w.waiting_time_minutes.mean():.1f} min")
    ax.set(title="Admission waiting time distribution", xlabel="Minutes", ylabel="Admissions")
    ax.legend()
    save(fig, "05_waiting_time_distribution.png")

    los = q("""SELECT d.department_name, AVG(a.length_of_stay) avg_los FROM admissions a
               JOIN departments d USING (department_id) WHERE a.admission_status='Discharged'
               GROUP BY d.department_name ORDER BY avg_los""")
    fig, ax = plt.subplots()
    ax.barh(los.department_name, los.avg_los, color=NAVY)
    ax.set(title="Average length of stay by department", xlabel="Days")
    save(fig, "06_length_of_stay.png")

    sat = q("SELECT department_name, avg_satisfaction FROM department_performance ORDER BY avg_satisfaction")
    fig, ax = plt.subplots()
    ax.barh(sat.department_name, sat.avg_satisfaction, color=[CORAL if v < 3.5 else GREEN for v in sat.avg_satisfaction])
    ax.axvline(3.5, color="red", ls="--", lw=1, label="3.5 alert threshold")
    ax.set(title="Patient satisfaction by department", xlabel="Average score (1-5)", xlim=(0, 5))
    ax.legend()
    save(fig, "07_patient_satisfaction.png")

    st = q("""SELECT d.department_name, s.staff_role, COUNT(*) n FROM staff s JOIN departments d USING (department_id)
              GROUP BY d.department_name, s.staff_role""").pivot(index="department_name", columns="staff_role", values="n").fillna(0)
    fig, ax = plt.subplots()
    st.plot(kind="barh", stacked=True, ax=ax, color=[NAVY, BLUE, LIGHT, CORAL][: st.shape[1]])
    ax.set(title="Staff distribution by department and role", xlabel="Staff", ylabel="")
    save(fig, "08_staff_distribution.png")
    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
