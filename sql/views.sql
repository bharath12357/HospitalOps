-- =====================================================================
-- HospitalOps SQL views (SQLite) - file: sql/views.sql
-- Created automatically by sql/import_data.py.
-- 30-day readmission definition used everywhere in this project:
--   An INDEX admission is any discharged admission. It counts as
--   "readmitted" when the same patient has another admission whose
--   admission_date is 1 to 30 days AFTER the index discharge_date.
--   Readmission rate = readmitted index admissions / index admissions.
-- =====================================================================
DROP VIEW IF EXISTS hospital_kpi_summary;
DROP VIEW IF EXISTS department_performance;
DROP VIEW IF EXISTS monthly_admission_summary;
DROP VIEW IF EXISTS bed_occupancy_summary;
DROP VIEW IF EXISTS appointment_performance;

-- One-row KPI summary for the whole hospital
CREATE VIEW hospital_kpi_summary AS
SELECT
    (SELECT COUNT(*) FROM patients)                                         AS total_patients,
    (SELECT COUNT(*) FROM admissions)                                       AS total_admissions,
    (SELECT COUNT(*) FROM discharges)                                       AS total_discharges,
    (SELECT COUNT(*) FROM appointments)                                     AS total_appointments,
    (SELECT COUNT(*) FROM beds)                                             AS total_beds,
    (SELECT COUNT(*) FROM beds WHERE bed_status = 'Occupied')               AS occupied_beds,
    (SELECT COUNT(*) FROM beds WHERE bed_status = 'Available')              AS available_beds,
    ROUND(100.0 * (SELECT COUNT(*) FROM beds WHERE bed_status = 'Occupied')
          / (SELECT COUNT(*) FROM beds), 2)                                 AS bed_occupancy_pct,
    (SELECT ROUND(AVG(waiting_time_minutes), 2) FROM admissions)            AS avg_waiting_time_min,
    (SELECT ROUND(AVG(length_of_stay), 2) FROM admissions
       WHERE admission_status = 'Discharged')                               AS avg_length_of_stay,
    (SELECT ROUND(100.0 * SUM(appointment_status = 'Completed')
          / NULLIF(SUM(appointment_status IN ('Completed','Cancelled','No-Show')), 0), 2)
       FROM appointments)                                                   AS appointment_completion_pct,
    (SELECT ROUND(AVG(satisfaction_score), 2) FROM patient_feedback)        AS avg_satisfaction,
    (SELECT ROUND(100.0 * SUM(CASE WHEN EXISTS (
                SELECT 1 FROM admissions r
                WHERE r.patient_id = a.patient_id
                  AND julianday(r.admission_date) - julianday(a.discharge_date) BETWEEN 1 AND 30)
             THEN 1 ELSE 0 END) / COUNT(*), 2)
       FROM admissions a WHERE a.admission_status = 'Discharged')           AS readmission_30d_pct;

-- Department-level performance scorecard
CREATE VIEW department_performance AS
WITH adm AS (
    SELECT department_id,
           COUNT(*)                                   AS admissions,
           ROUND(AVG(waiting_time_minutes), 2)        AS avg_wait_min,
           ROUND(AVG(CASE WHEN admission_status = 'Discharged' THEN length_of_stay END), 2) AS avg_los
    FROM admissions GROUP BY department_id
), bed AS (
    SELECT department_id, COUNT(*) AS total_beds,
           SUM(bed_status = 'Occupied') AS occupied_beds
    FROM beds GROUP BY department_id
), fb AS (
    SELECT department_id, ROUND(AVG(satisfaction_score), 2) AS avg_satisfaction, COUNT(*) AS feedback_count
    FROM patient_feedback GROUP BY department_id
), st AS (
    SELECT department_id, COUNT(*) AS staff_count FROM staff GROUP BY department_id
)
SELECT d.department_id, d.department_name, d.department_type,
       COALESCE(adm.admissions, 0) AS admissions, adm.avg_wait_min, adm.avg_los,
       bed.total_beds, bed.occupied_beds,
       ROUND(100.0 * bed.occupied_beds / bed.total_beds, 2) AS occupancy_pct,
       fb.avg_satisfaction, fb.feedback_count, COALESCE(st.staff_count, 0) AS staff_count
FROM departments d
LEFT JOIN adm ON adm.department_id = d.department_id
LEFT JOIN bed ON bed.department_id = d.department_id
LEFT JOIN fb  ON fb.department_id  = d.department_id
LEFT JOIN st  ON st.department_id  = d.department_id;

-- Month-level admission summary
CREATE VIEW monthly_admission_summary AS
SELECT strftime('%Y-%m', admission_date)                    AS month,
       COUNT(*)                                             AS admissions,
       SUM(admission_type = 'Emergency')                    AS emergency_admissions,
       SUM(admission_type = 'Urgent')                       AS urgent_admissions,
       SUM(admission_type = 'Scheduled')                    AS scheduled_admissions,
       ROUND(AVG(waiting_time_minutes), 2)                  AS avg_wait_min,
       ROUND(AVG(length_of_stay), 2)                        AS avg_los,
       COUNT(DISTINCT patient_id)                           AS unique_patients
FROM admissions
GROUP BY strftime('%Y-%m', admission_date);

-- Average daily bed occupancy per department over the whole window
CREATE VIEW bed_occupancy_summary AS
SELECT o.department_id, d.department_name,
       MAX(o.total_beds)                                            AS total_beds,
       ROUND(AVG(o.occupied_beds), 2)                               AS avg_occupied_beds,
       ROUND(AVG(o.available_beds), 2)                              AS avg_available_beds,
       ROUND(100.0 * SUM(o.occupied_beds) / SUM(o.total_beds), 2)   AS avg_occupancy_pct,
       MAX(o.occupied_beds)                                         AS peak_occupied_beds
FROM daily_operations o
JOIN departments d ON d.department_id = o.department_id
GROUP BY o.department_id, d.department_name;

-- Appointment performance per department
CREATE VIEW appointment_performance AS
SELECT d.department_id, d.department_name,
       COUNT(*)                                     AS total_appointments,
       SUM(a.appointment_status = 'Completed')      AS completed,
       SUM(a.appointment_status = 'Cancelled')      AS cancelled,
       SUM(a.appointment_status = 'No-Show')        AS no_show,
       SUM(a.appointment_status = 'Scheduled')      AS scheduled,
       ROUND(100.0 * SUM(a.appointment_status = 'Completed')
             / NULLIF(SUM(a.appointment_status IN ('Completed','Cancelled','No-Show')), 0), 2) AS completion_pct,
       ROUND(100.0 * SUM(a.appointment_status = 'Cancelled')
             / NULLIF(SUM(a.appointment_status IN ('Completed','Cancelled','No-Show')), 0), 2) AS cancellation_pct,
       ROUND(AVG(a.waiting_time_minutes), 2)        AS avg_wait_min
FROM appointments a
JOIN departments d ON d.department_id = a.department_id
GROUP BY d.department_id, d.department_name;
