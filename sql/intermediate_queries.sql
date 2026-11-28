-- =====================================================================
-- HospitalOps - INTERMEDIATE SQL QUERIES (11-20)   file: sql/intermediate_queries.sql
-- =====================================================================

-- Q11. Monthly admission trends
-- Purpose: seasonality / growth of inpatient demand.
-- Output: month (YYYY-MM), admissions, emergency, scheduled
SELECT strftime('%Y-%m', admission_date) AS month,
       COUNT(*) AS admissions,
       SUM(admission_type = 'Emergency') AS emergency,
       SUM(admission_type = 'Scheduled') AS scheduled
FROM admissions
GROUP BY month
ORDER BY month;

-- Q12. Department-wise bed occupancy (current snapshot from beds table)
-- Purpose: where beds are under pressure right now.
-- Output: department_name, total_beds, occupied_beds, occupancy_pct
SELECT d.department_name,
       COUNT(*) AS total_beds,
       SUM(b.bed_status = 'Occupied') AS occupied_beds,
       ROUND(100.0 * SUM(b.bed_status = 'Occupied') / COUNT(*), 2) AS occupancy_pct
FROM beds b
JOIN departments d ON d.department_id = b.department_id
GROUP BY d.department_name
ORDER BY occupancy_pct DESC;

-- Q13. Available beds by department
-- Purpose: where new patients can be placed.
-- Output: department_name, available_beds
SELECT d.department_name, SUM(b.bed_status = 'Available') AS available_beds
FROM beds b
JOIN departments d ON d.department_id = b.department_id
GROUP BY d.department_name
ORDER BY available_beds DESC;

-- Q14. Highest admission department
-- Purpose: single busiest department.
-- Output: department_name, admissions (1 row)
SELECT d.department_name, COUNT(*) AS admissions
FROM admissions a
JOIN departments d ON d.department_id = a.department_id
GROUP BY d.department_name
ORDER BY admissions DESC
LIMIT 1;

-- Q15. Department-wise patient satisfaction
-- Purpose: patient experience by department.
-- Output: department_name, feedback_count, avg_satisfaction, low_score_pct
-- Interpretation: departments under 3.5 need service-quality review.
SELECT d.department_name,
       COUNT(*) AS feedback_count,
       ROUND(AVG(f.satisfaction_score), 2) AS avg_satisfaction,
       ROUND(100.0 * SUM(f.satisfaction_score <= 2) / COUNT(*), 2) AS low_score_pct
FROM patient_feedback f
JOIN departments d ON d.department_id = f.department_id
GROUP BY d.department_name
ORDER BY avg_satisfaction DESC;

-- Q16. Staff count by department and role
-- Output: department_name, doctors, nurses, other_staff, total_staff
SELECT d.department_name,
       SUM(s.staff_role = 'Doctor') AS doctors,
       SUM(s.staff_role = 'Nurse')  AS nurses,
       SUM(s.staff_role NOT IN ('Doctor', 'Nurse')) AS other_staff,
       COUNT(*) AS total_staff
FROM staff s
JOIN departments d ON d.department_id = s.department_id
GROUP BY d.department_name
ORDER BY total_staff DESC;

-- Q17. Staff working hours (last 28 days of shifts)
-- Output: department_name, shifts, total_hours, avg_hours_per_shift, night_shifts
SELECT d.department_name,
       COUNT(sh.shift_id) AS shifts,
       ROUND(SUM(sh.hours_worked), 1) AS total_hours,
       ROUND(AVG(sh.hours_worked), 2) AS avg_hours_per_shift,
       SUM(sh.shift_type = 'Night') AS night_shifts
FROM staff_shifts sh
JOIN staff s ON s.staff_id = sh.staff_id
JOIN departments d ON d.department_id = s.department_id
GROUP BY d.department_name
ORDER BY total_hours DESC;

-- Q18. Appointment cancellation percentage (past appointments only)
-- Output: total_past_appointments, cancelled, cancellation_pct
SELECT COUNT(*) AS total_past_appointments,
       SUM(appointment_status = 'Cancelled') AS cancelled,
       ROUND(100.0 * SUM(appointment_status = 'Cancelled') / COUNT(*), 2) AS cancellation_pct
FROM appointments
WHERE appointment_status IN ('Completed', 'Cancelled', 'No-Show');

-- Q19. No-show appointment percentage by department
-- Output: department_name, past_appointments, no_shows, no_show_pct
-- Interpretation: high no-show departments may benefit from reminder calls/SMS.
SELECT d.department_name,
       COUNT(*) AS past_appointments,
       SUM(a.appointment_status = 'No-Show') AS no_shows,
       ROUND(100.0 * SUM(a.appointment_status = 'No-Show') / COUNT(*), 2) AS no_show_pct
FROM appointments a
JOIN departments d ON d.department_id = a.department_id
WHERE a.appointment_status IN ('Completed', 'Cancelled', 'No-Show')
GROUP BY d.department_name
ORDER BY no_show_pct DESC;

-- Q20. Daily discharge trends (last 30 days in the data)
-- Output: discharge_date, discharges, avg_los
SELECT discharge_date, COUNT(*) AS discharges, ROUND(AVG(length_of_stay), 2) AS avg_los
FROM discharges
WHERE discharge_date >= date((SELECT MAX(discharge_date) FROM discharges), '-29 days')
GROUP BY discharge_date
ORDER BY discharge_date;
