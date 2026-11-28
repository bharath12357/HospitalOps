-- =====================================================================
-- HospitalOps - ADVANCED SQL QUERIES (21-30)   file: sql/advanced_queries.sql
-- Uses CTEs and window functions (SQLite 3.25+; bundled with Python 3.8+).
-- =====================================================================

-- Q21. CTE-based department performance
-- Purpose: one combined scorecard per department.
-- Output: department_name, admissions, avg_los, avg_wait_min, avg_satisfaction
WITH adm AS (
    SELECT department_id, COUNT(*) AS admissions,
           AVG(CASE WHEN admission_status = 'Discharged' THEN length_of_stay END) AS avg_los,
           AVG(waiting_time_minutes) AS avg_wait
    FROM admissions GROUP BY department_id
), fb AS (
    SELECT department_id, AVG(satisfaction_score) AS avg_sat
    FROM patient_feedback GROUP BY department_id
)
SELECT d.department_name, adm.admissions,
       ROUND(adm.avg_los, 2) AS avg_los, ROUND(adm.avg_wait, 2) AS avg_wait_min,
       ROUND(fb.avg_sat, 2) AS avg_satisfaction
FROM departments d
JOIN adm ON adm.department_id = d.department_id
LEFT JOIN fb ON fb.department_id = d.department_id
ORDER BY adm.admissions DESC;

-- Q22. Window-function ranking of departments by admissions
-- Output: department_name, admissions, admission_rank, share_pct
SELECT d.department_name,
       COUNT(*) AS admissions,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS admission_rank,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM admissions a
JOIN departments d ON d.department_id = a.department_id
GROUP BY d.department_name;

-- Q23. Month-over-month admission growth
-- Output: month, admissions, previous_month, mom_growth_pct
-- Note: first and last months may be partial months.
WITH m AS (
    SELECT strftime('%Y-%m', admission_date) AS month, COUNT(*) AS admissions
    FROM admissions GROUP BY month
)
SELECT month, admissions,
       LAG(admissions) OVER (ORDER BY month) AS previous_month,
       ROUND(100.0 * (admissions - LAG(admissions) OVER (ORDER BY month))
             / LAG(admissions) OVER (ORDER BY month), 2) AS mom_growth_pct
FROM m
ORDER BY month;

-- Q24. 30-day patient readmission analysis by department
-- Definition: index = discharged admission; readmitted = same patient admitted
-- again 1-30 days after the index discharge date (any department).
-- Output: department_name, index_discharges, readmissions, readmission_pct
WITH idx AS (
    SELECT a.admission_id, a.department_id,
           CASE WHEN EXISTS (
               SELECT 1 FROM admissions r
               WHERE r.patient_id = a.patient_id
                 AND julianday(r.admission_date) - julianday(a.discharge_date) BETWEEN 1 AND 30
           ) THEN 1 ELSE 0 END AS readmitted
    FROM admissions a
    WHERE a.admission_status = 'Discharged'
)
SELECT d.department_name, COUNT(*) AS index_discharges, SUM(readmitted) AS readmissions,
       ROUND(100.0 * SUM(readmitted) / COUNT(*), 2) AS readmission_pct
FROM idx JOIN departments d ON d.department_id = idx.department_id
GROUP BY d.department_name
ORDER BY readmission_pct DESC;

-- Q25. Department-wise operational efficiency ranking
-- Efficiency score (0-100, higher = better) = average of three normalised parts:
--   satisfaction/5, 1 - wait/max_wait, 1 - LOS/max_LOS.
-- Output: department_name, efficiency_score, efficiency_rank
WITH base AS (
    SELECT d.department_id, d.department_name,
           (SELECT AVG(satisfaction_score) FROM patient_feedback f WHERE f.department_id = d.department_id) AS sat,
           (SELECT AVG(waiting_time_minutes) FROM admissions a WHERE a.department_id = d.department_id) AS wait,
           (SELECT AVG(length_of_stay) FROM admissions a WHERE a.department_id = d.department_id
              AND a.admission_status = 'Discharged') AS los
    FROM departments d
), scored AS (
    SELECT department_name,
           ROUND(100 * ( sat / 5.0
                       + (1 - wait / MAX(wait) OVER ())
                       + (1 - los  / MAX(los)  OVER ()) ) / 3.0, 2) AS efficiency_score
    FROM base
)
SELECT department_name, efficiency_score,
       DENSE_RANK() OVER (ORDER BY efficiency_score DESC) AS efficiency_rank
FROM scored
ORDER BY efficiency_rank;

-- Q26. Bed occupancy percentage (current + average daily over the window)
-- Output: department_name, current_occupancy_pct, avg_daily_occupancy_pct, peak_occupancy_pct
SELECT d.department_name,
       ROUND(100.0 * (SELECT SUM(bed_status = 'Occupied') FROM beds b WHERE b.department_id = d.department_id)
             / (SELECT COUNT(*) FROM beds b WHERE b.department_id = d.department_id), 2) AS current_occupancy_pct,
       ROUND(100.0 * SUM(o.occupied_beds) / SUM(o.total_beds), 2) AS avg_daily_occupancy_pct,
       ROUND(100.0 * MAX(1.0 * o.occupied_beds / o.total_beds), 2) AS peak_occupancy_pct
FROM daily_operations o
JOIN departments d ON d.department_id = o.department_id
GROUP BY d.department_id, d.department_name
ORDER BY avg_daily_occupancy_pct DESC;

-- Q27. Waiting time ranking (worst first) with percentile band
-- Output: department_name, avg_wait_min, wait_rank, quartile
SELECT d.department_name,
       ROUND(AVG(a.waiting_time_minutes), 2) AS avg_wait_min,
       RANK()  OVER (ORDER BY AVG(a.waiting_time_minutes) DESC) AS wait_rank,
       NTILE(4) OVER (ORDER BY AVG(a.waiting_time_minutes) DESC) AS quartile
FROM admissions a
JOIN departments d ON d.department_id = a.department_id
GROUP BY d.department_name;

-- Q28. Running total of monthly admissions
-- Output: month, admissions, running_total
SELECT month, admissions,
       SUM(admissions) OVER (ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
FROM (SELECT strftime('%Y-%m', admission_date) AS month, COUNT(*) AS admissions
      FROM admissions GROUP BY month)
ORDER BY month;

-- Q29. Average length of stay by admission type
-- Output: admission_type, discharged_admissions, avg_los, max_los
SELECT admission_type,
       COUNT(*) AS discharged_admissions,
       ROUND(AVG(length_of_stay), 2) AS avg_los,
       MAX(length_of_stay) AS max_los
FROM admissions
WHERE admission_status = 'Discharged'
GROUP BY admission_type
ORDER BY avg_los DESC;

-- Q30. Department performance comparison vs hospital average
-- Output: department_name, avg_los, hospital_avg_los, los_diff, avg_wait_min, hospital_avg_wait, wait_diff
WITH dept AS (
    SELECT department_id,
           AVG(CASE WHEN admission_status = 'Discharged' THEN length_of_stay END) AS avg_los,
           AVG(waiting_time_minutes) AS avg_wait
    FROM admissions GROUP BY department_id
), hosp AS (
    SELECT AVG(CASE WHEN admission_status = 'Discharged' THEN length_of_stay END) AS h_los,
           AVG(waiting_time_minutes) AS h_wait
    FROM admissions
)
SELECT d.department_name,
       ROUND(dept.avg_los, 2) AS avg_los, ROUND(hosp.h_los, 2) AS hospital_avg_los,
       ROUND(dept.avg_los - hosp.h_los, 2) AS los_diff,
       ROUND(dept.avg_wait, 2) AS avg_wait_min, ROUND(hosp.h_wait, 2) AS hospital_avg_wait,
       ROUND(dept.avg_wait - hosp.h_wait, 2) AS wait_diff
FROM dept CROSS JOIN hosp
JOIN departments d ON d.department_id = dept.department_id
ORDER BY wait_diff DESC;
