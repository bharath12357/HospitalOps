-- =====================================================================
-- HospitalOps - BASIC SQL QUERIES (1-10)          file: sql/basic_queries.sql
-- Database: data/hospitalops.db (SQLite, synthetic data)
-- Run in DB Browser for SQLite (free) or: python scripts\run_sql.py sql\basic_queries.sql
-- =====================================================================

-- Q1. Total number of patients
-- Purpose: size of the registered (synthetic) patient base.
-- Output: total_patients (1 row)
-- Interpretation: baseline for per-patient ratios such as staff-to-patient.
SELECT COUNT(*) AS total_patients FROM patients;

-- Q2. Total admissions
-- Purpose: inpatient volume in the reporting window.
-- Output: total_admissions (1 row)
-- Interpretation: main demand indicator for beds and staff.
SELECT COUNT(*) AS total_admissions FROM admissions;

-- Q3. Total appointments
-- Purpose: outpatient workload (all statuses, including future scheduled).
-- Output: total_appointments (1 row)
SELECT COUNT(*) AS total_appointments FROM appointments;

-- Q4. Total discharges
-- Purpose: completed inpatient stays.
-- Output: total_discharges (1 row)
-- Interpretation: admissions minus discharges = patients currently in a bed.
SELECT COUNT(*) AS total_discharges FROM discharges;

-- Q5. Department-wise admissions
-- Purpose: which departments receive the most patients.
-- Output: department_name, admissions (one row per department)
-- Interpretation: high-volume departments need more beds / staff.
SELECT d.department_name, COUNT(a.admission_id) AS admissions
FROM departments d
LEFT JOIN admissions a ON a.department_id = d.department_id
GROUP BY d.department_name
ORDER BY admissions DESC;

-- Q6. Gender distribution
-- Purpose: demographic mix of patients.
-- Output: gender, patients, pct
SELECT gender, COUNT(*) AS patients,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM patients), 2) AS pct
FROM patients
GROUP BY gender
ORDER BY patients DESC;

-- Q7. Age group distribution
-- Purpose: understand age profile (pediatric vs elderly demand).
-- Output: age_group, patients
SELECT CASE
         WHEN age < 18 THEN '0-17'
         WHEN age < 35 THEN '18-34'
         WHEN age < 50 THEN '35-49'
         WHEN age < 65 THEN '50-64'
         ELSE '65+'
       END AS age_group,
       COUNT(*) AS patients
FROM patients
GROUP BY age_group
ORDER BY age_group;

-- Q8. Appointment status distribution
-- Purpose: how many appointments are completed, cancelled, no-show, scheduled.
-- Output: appointment_status, appointments, pct
SELECT appointment_status, COUNT(*) AS appointments,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM appointments), 2) AS pct
FROM appointments
GROUP BY appointment_status
ORDER BY appointments DESC;

-- Q9. Average waiting time (admissions and completed appointments)
-- Purpose: patient access speed.
-- Output: avg_admission_wait_min, avg_appointment_wait_min
-- Interpretation: long waits hurt satisfaction and indicate capacity issues.
SELECT
  (SELECT ROUND(AVG(waiting_time_minutes), 2) FROM admissions)  AS avg_admission_wait_min,
  (SELECT ROUND(AVG(waiting_time_minutes), 2) FROM appointments
     WHERE appointment_status = 'Completed')                      AS avg_appointment_wait_min;

-- Q10. Average length of stay (discharged admissions only)
-- Purpose: average days a patient occupies a bed.
-- Output: avg_length_of_stay_days
-- Interpretation: lower LOS (with stable readmissions) = better bed turnover.
SELECT ROUND(AVG(length_of_stay), 2) AS avg_length_of_stay_days
FROM admissions
WHERE admission_status = 'Discharged';
