# HospitalOps - Exploratory Data Analysis (synthetic data)


## 1. Patient analysis

Total patients: 8,000  
Age: mean 43.7, median 42, min 0, max 95  
```
           patients
age_group          
0-17           1303
18-34          1863
35-49          1668
50-64          1414
65+            1752
```
```
          pct
gender       
Female  49.24
Male    48.74
Other    2.02
```
```
                   registrations (last 8 quarters)
registration_date                                 
2025Q1                                         792
2025Q2                                         784
2025Q3                                         788
2025Q4                                         774
2026Q1                                         778
2026Q2                                         713
2026Q3                                         402
2026Q4                                         134
```
```
             patients
city                 
Mumbai           1320
Delhi            1188
Bengaluru         996
Hyderabad         896
Chennai           794
Kolkata           671
Pune              635
Jaipur            418
Ahmedabad         368
Lucknow           316
Kochi             245
Bhubaneswar       143
Unknown            10
```

## 2. Admission analysis

Total admissions: 8,631  
```
                         admissions
department_id                      
Emergency                      3218
General Medicine               1193
Pediatrics                      751
Cardiology                      714
Obstetrics & Gynecology         701
General Surgery                 641
Orthopedics                     490
Intensive Care Unit             321
Oncology                        311
Neurology                       291
```
```
                admissions
admission_type            
Emergency             4724
Scheduled             3003
Urgent                 904
```
Daily admissions: mean 44.3, min 26, max 62 (on 2026-10-23)  
```
                admissions
admission_date            
2026-05                704
2026-06               1399
2026-07               1368
2026-08               1323
2026-09               1308
2026-10               1356
2026-11               1173
```
Average length of stay (discharged): 3.41 days  

## 3. Bed occupancy

Total beds: 186 | Occupied: 149 | Available: 37 | Occupancy: 80.11%  
```
                         avg daily occupancy %
department_id                                 
Emergency                                94.63
General Medicine                         88.02
Cardiology                               80.18
Oncology                                 79.52
Orthopedics                              79.26
General Surgery                          79.03
Intensive Care Unit                      78.70
Neurology                                75.79
Obstetrics & Gynecology                  75.63
Pediatrics                               73.12
```
Peak hospital occupancy: 94.09% on 2026-06-25  
```
               avg occupancy % by weekday
snapshot_date                            
Friday                              84.24
Monday                              81.02
Saturday                            81.42
Sunday                              78.15
Thursday                            84.22
Tuesday                             82.18
Wednesday                           83.29
```

## 4. Appointment analysis

Total appointments: 4,200  
```
                    appointments
appointment_status              
Completed                   3059
Cancelled                    530
No-Show                      323
Scheduled                    288
```
Completion rate: 78.20% | Cancellation: 13.55% | No-show: 8.26%  
Average waiting time (completed): 25.1 min  

## 5. Staff analysis

Total staff: 79  
```
staff_role               Administrative  Doctor  Nurse  Technician
department_id                                                     
Cardiology                            0       3      5           1
Emergency                             2       3      6           2
General Medicine                      0       3      6           3
General Surgery                       0       4      3           1
Intensive Care Unit                   1       2      1           1
Neurology                             1       1      3           0
Obstetrics & Gynecology               1       1      2           2
Oncology                              0       2      4           0
Orthopedics                           0       1      4           3
Pediatrics                            2       0      5           0
```
```
            shifts
shift_type        
Morning        724
Evening        445
Night          299
```
Total hours worked (last 28 days): 12,656.1  
Staff-to-current-inpatient ratio: 0.53 staff per admitted patient  
Admissions per staff member (window): 109.3  

## 6. Discharge analysis

Total discharges: 8,482 | Average LOS: 3.41 days  
```
                discharges
discharge_date            
2026-05                540
2026-06               1408
2026-07               1366
2026-08               1330
2026-09               1306
2026-10               1363
2026-11               1169
```
```
                             discharges
discharge_type                         
Routine Home                       6316
Home Health Care                   1070
Transferred                         848
Left Against Medical Advice         248
```
Readmission definition: same patient admitted again 1-30 days after a discharge.  
30-day readmission rate: 18.19% (1543 of 8482 discharges)  

## 7. Patient satisfaction

Average satisfaction: 3.78 / 5 (n=1800)  
```
                         avg score
department_id                     
Oncology                      4.39
Cardiology                    4.23
Obstetrics & Gynecology       4.15
Pediatrics                    4.13
Neurology                     4.12
General Surgery               4.08
Orthopedics                   4.08
Intensive Care Unit           3.94
General Medicine              3.82
Emergency                     3.28
```
```
                    responses
satisfaction_score           
1                          16
2                         149
3                         516
4                         653
5                         466
```
```
                monthly avg
feedback_month             
2026-05                3.60
2026-06                3.81
2026-07                3.77
2026-08                3.73
2026-09                3.80
2026-10                3.84
2026-11                3.79
```
Correlation between admission waiting time and satisfaction: -0.33  