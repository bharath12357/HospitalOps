-- =====================================================================
-- HospitalOps SQLite schema  (synthetic data only)
-- File: sql/schema.sql
-- Data tables are dropped and recreated on every import.
-- The users table is created only if it does not exist, so registered
-- accounts survive a data re-import.
-- Dates are stored as ISO-8601 TEXT ('YYYY-MM-DD'), the SQLite standard,
-- so date(), strftime() and julianday() work on them.
-- =====================================================================
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT    NOT NULL CHECK (length(full_name) BETWEEN 2 AND 100),
    email         TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'analyst' CHECK (role IN ('admin', 'analyst')),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    last_login    TEXT
);

DROP VIEW IF EXISTS hospital_kpi_summary;
DROP VIEW IF EXISTS department_performance;
DROP VIEW IF EXISTS monthly_admission_summary;
DROP VIEW IF EXISTS bed_occupancy_summary;
DROP VIEW IF EXISTS appointment_performance;

DROP TABLE IF EXISTS daily_operations;
DROP TABLE IF EXISTS patient_feedback;
DROP TABLE IF EXISTS discharges;
DROP TABLE IF EXISTS staff_shifts;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS admissions;
DROP TABLE IF EXISTS beds;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS departments;

CREATE TABLE departments (
    department_id   INTEGER PRIMARY KEY,
    department_name TEXT NOT NULL UNIQUE,
    department_type TEXT NOT NULL
);

CREATE TABLE patients (
    patient_id        INTEGER PRIMARY KEY,
    age               INTEGER NOT NULL CHECK (age BETWEEN 0 AND 120),
    gender            TEXT    NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
    city              TEXT    NOT NULL,
    registration_date TEXT    NOT NULL CHECK (date(registration_date) IS NOT NULL),
    age_group         TEXT
);

CREATE TABLE beds (
    bed_id        INTEGER PRIMARY KEY,
    department_id INTEGER NOT NULL REFERENCES departments(department_id),
    bed_type      TEXT    NOT NULL,
    bed_status    TEXT    NOT NULL CHECK (bed_status IN ('Occupied', 'Available'))
);

CREATE TABLE admissions (
    admission_id         INTEGER PRIMARY KEY,
    patient_id           INTEGER NOT NULL REFERENCES patients(patient_id),
    department_id        INTEGER NOT NULL REFERENCES departments(department_id),
    admission_date       TEXT    NOT NULL CHECK (date(admission_date) IS NOT NULL),
    discharge_date       TEXT    CHECK (discharge_date IS NULL OR discharge_date >= admission_date),
    admission_type       TEXT    NOT NULL CHECK (admission_type IN ('Emergency', 'Urgent', 'Scheduled')),
    admission_status     TEXT    NOT NULL CHECK (admission_status IN ('Admitted', 'Discharged')),
    length_of_stay       INTEGER CHECK (length_of_stay IS NULL OR length_of_stay >= 0),
    waiting_time_minutes INTEGER NOT NULL CHECK (waiting_time_minutes >= 0),
    discharge_type       TEXT,
    CHECK ((admission_status = 'Discharged' AND discharge_date IS NOT NULL)
        OR (admission_status = 'Admitted'   AND discharge_date IS NULL))
);

CREATE TABLE appointments (
    appointment_id       INTEGER PRIMARY KEY,
    patient_id           INTEGER NOT NULL REFERENCES patients(patient_id),
    department_id        INTEGER NOT NULL REFERENCES departments(department_id),
    appointment_date     TEXT    NOT NULL CHECK (date(appointment_date) IS NOT NULL),
    appointment_status   TEXT    NOT NULL CHECK (appointment_status IN ('Scheduled', 'Completed', 'Cancelled', 'No-Show')),
    waiting_time_minutes INTEGER CHECK (waiting_time_minutes IS NULL OR waiting_time_minutes >= 0)
);

CREATE TABLE staff (
    staff_id          INTEGER PRIMARY KEY,
    department_id     INTEGER NOT NULL REFERENCES departments(department_id),
    staff_role        TEXT    NOT NULL,
    employment_status TEXT    NOT NULL
);

CREATE TABLE staff_shifts (
    shift_id     INTEGER PRIMARY KEY,
    staff_id     INTEGER NOT NULL REFERENCES staff(staff_id),
    shift_date   TEXT    NOT NULL CHECK (date(shift_date) IS NOT NULL),
    shift_type   TEXT    NOT NULL CHECK (shift_type IN ('Morning', 'Evening', 'Night')),
    hours_worked REAL    NOT NULL CHECK (hours_worked > 0 AND hours_worked <= 24)
);

CREATE TABLE discharges (
    discharge_id   INTEGER PRIMARY KEY,
    admission_id   INTEGER NOT NULL UNIQUE REFERENCES admissions(admission_id),
    patient_id     INTEGER NOT NULL REFERENCES patients(patient_id),
    department_id  INTEGER NOT NULL REFERENCES departments(department_id),
    discharge_date TEXT    NOT NULL CHECK (date(discharge_date) IS NOT NULL),
    discharge_type TEXT    NOT NULL,
    length_of_stay INTEGER NOT NULL CHECK (length_of_stay >= 0)
);

CREATE TABLE patient_feedback (
    feedback_id        INTEGER PRIMARY KEY,
    patient_id         INTEGER NOT NULL REFERENCES patients(patient_id),
    department_id      INTEGER NOT NULL REFERENCES departments(department_id),
    feedback_date      TEXT    NOT NULL CHECK (date(feedback_date) IS NOT NULL),
    satisfaction_score INTEGER NOT NULL CHECK (satisfaction_score BETWEEN 1 AND 5)
);

CREATE TABLE daily_operations (
    snapshot_id      INTEGER PRIMARY KEY,
    snapshot_date    TEXT    NOT NULL CHECK (date(snapshot_date) IS NOT NULL),
    department_id    INTEGER NOT NULL REFERENCES departments(department_id),
    total_beds       INTEGER NOT NULL CHECK (total_beds > 0),
    occupied_beds    INTEGER NOT NULL CHECK (occupied_beds >= 0 AND occupied_beds <= total_beds),
    available_beds   INTEGER NOT NULL CHECK (available_beds >= 0),
    total_admissions INTEGER NOT NULL DEFAULT 0 CHECK (total_admissions >= 0),
    total_discharges INTEGER NOT NULL DEFAULT 0 CHECK (total_discharges >= 0),
    CHECK (occupied_beds + available_beds = total_beds),
    UNIQUE (snapshot_date, department_id)
);

-- Indexes for joins, filters and the readmission self-join
CREATE INDEX idx_beds_dept            ON beds(department_id, bed_status);
CREATE INDEX idx_adm_patient_date     ON admissions(patient_id, admission_date);
CREATE INDEX idx_adm_dept_date        ON admissions(department_id, admission_date);
CREATE INDEX idx_adm_date             ON admissions(admission_date);
CREATE INDEX idx_adm_discharge        ON admissions(discharge_date);
CREATE INDEX idx_appt_dept_date       ON appointments(department_id, appointment_date);
CREATE INDEX idx_appt_patient         ON appointments(patient_id);
CREATE INDEX idx_staff_dept           ON staff(department_id);
CREATE INDEX idx_shift_staff          ON staff_shifts(staff_id, shift_date);
CREATE INDEX idx_disc_date            ON discharges(discharge_date);
CREATE INDEX idx_fb_dept_date         ON patient_feedback(department_id, feedback_date);
CREATE INDEX idx_ops_date             ON daily_operations(snapshot_date);
