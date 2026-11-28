# HospitalOps Data Quality Report (synthetic data)

- Loaded `patients`: 8015 rows, 5 columns
- Loaded `departments`: 10 rows, 3 columns
- Loaded `beds`: 186 rows, 4 columns
- Loaded `admissions`: 8631 rows, 10 columns
- Loaded `appointments`: 4212 rows, 6 columns
- Loaded `staff`: 79 rows, 4 columns
- Loaded `staff_shifts`: 1468 rows, 5 columns
- Loaded `discharges`: 8482 rows, 7 columns
- Loaded `patient_feedback`: 1808 rows, 5 columns
- Loaded `daily_operations`: 1800 rows, 8 columns

## Missing values
- `patients.city`: 10 missing - UNEXPECTED
- `admissions.discharge_date`: 149 missing - expected (open / not completed records)
- `admissions.length_of_stay`: 149 missing - expected (open / not completed records)
- `admissions.discharge_type`: 149 missing - expected (open / not completed records)
- `appointments.waiting_time_minutes`: 1144 missing - expected (open / not completed records)
- Filled 10 missing patient cities with 'Unknown'

## Duplicate records
- `patients`: removed 15 duplicate rows
- `departments`: removed 0 duplicate rows
- `beds`: removed 0 duplicate rows
- `admissions`: removed 0 duplicate rows
- `appointments`: removed 12 duplicate rows
- `staff`: removed 0 duplicate rows
- `staff_shifts`: removed 0 duplicate rows
- `discharges`: removed 0 duplicate rows
- `patient_feedback`: removed 8 duplicate rows
- `daily_operations`: removed 0 duplicate rows

## Standardisation & data types
- Patient gender values after cleaning: ['Female', 'Male', 'Other']

## Invalid values / business rules
- Discharge date before admission date: 0
- Negative admission waiting times: 0
- Negative appointment waiting times: 0
- Satisfaction outside 1-5: 0
- Occupied beds > total beds: 0
- available + occupied != total: 0
- Age outside 0-120: 0
- Discharged without discharge date: 0

## Foreign key validation
- `beds.department_id` -> `departments`: 0 orphan rows
- `admissions.patient_id` -> `patients`: 0 orphan rows
- `admissions.department_id` -> `departments`: 0 orphan rows
- `appointments.patient_id` -> `patients`: 0 orphan rows
- `appointments.department_id` -> `departments`: 0 orphan rows
- `staff.department_id` -> `departments`: 0 orphan rows
- `staff_shifts.staff_id` -> `staff`: 0 orphan rows
- `discharges.admission_id` -> `admissions`: 0 orphan rows
- `patient_feedback.patient_id` -> `patients`: 0 orphan rows
- `patient_feedback.department_id` -> `departments`: 0 orphan rows
- `daily_operations.department_id` -> `departments`: 0 orphan rows

## Outliers (IQR rule, flagged not removed - they are plausible)
- `admissions.waiting_time_minutes`: 397 values above 131.5 (max 299.0)
- `admissions.length_of_stay`: 593 values above 8.5 (max 29.0)
- `appointments.waiting_time_minutes`: 111 values above 67.0 (max 128.0)
- `staff_shifts.hours_worked`: 94 values above 11.4 (max 12.0)

## Calculated columns
- patients.age_group, admissions.admission_month / admission_weekday / los_category / readmitted_30d,
  appointments.appointment_month, patient_feedback.feedback_month / sentiment, daily_operations.occupancy_pct

## Exported cleaned files
- data/processed/patients.csv: 8000 rows
- data/processed/departments.csv: 10 rows
- data/processed/beds.csv: 186 rows
- data/processed/admissions.csv: 8631 rows
- data/processed/appointments.csv: 4200 rows
- data/processed/staff.csv: 79 rows
- data/processed/staff_shifts.csv: 1468 rows
- data/processed/discharges.csv: 8482 rows
- data/processed/patient_feedback.csv: 1800 rows
- data/processed/daily_operations.csv: 1800 rows