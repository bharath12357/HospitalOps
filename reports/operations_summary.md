# HospitalOps - Operations Summary (synthetic data)

## SQL vs Python validation

| Metric | SQL | Python | Match |
|---|---|---|---|
| Total admissions | 8631.0 | 8631 | Yes |
| Avg waiting time | 47.8 | 47.8 | Yes |
| Avg length of stay | 3.41 | 3.41 | Yes |
| Completion % | 78.2 | 78.2 | Yes |
| Avg satisfaction | 3.78 | 3.78 | Yes |
| 30-day readmission % | 18.19 | 18.19 | Yes |

## Hospital KPIs

```
total_patients                8000.00
total_admissions              8631.00
total_discharges              8482.00
total_appointments            4200.00
total_beds                     186.00
occupied_beds                  149.00
available_beds                  37.00
bed_occupancy_pct               80.11
avg_waiting_time_min            47.80
avg_length_of_stay               3.41
appointment_completion_pct      78.20
avg_satisfaction                 3.78
readmission_30d_pct             18.19
```

## Department performance

```
 department_id         department_name department_type  admissions  avg_wait_min  avg_los  total_beds  occupied_beds  occupancy_pct  avg_satisfaction  feedback_count  staff_count
             1               Emergency       Emergency        3218         68.03     1.72          30             30         100.00              3.28             656           13
             5        General Medicine        Clinical        1193         41.44     4.02          28             14          50.00              3.82             262           12
             4              Pediatrics        Clinical         751         29.02     3.02          16             14          87.50              4.13             143            7
             2              Cardiology        Clinical         714         36.80     4.78          22             19          86.36              4.23             151            9
             9 Obstetrics & Gynecology        Surgical         701         34.92     2.95          14              7          50.00              4.15             148            6
             8         General Surgery        Surgical         641         36.52     4.77          20             17          85.00              4.08             138            8
             3             Orthopedics        Surgical         490         36.23     5.67          18             18         100.00              4.08              97            8
            10     Intensive Care Unit   Critical Care         321         33.13     5.66          12              8          66.67              3.94              71            5
             7                Oncology        Clinical         311         32.56     6.80          14             10          71.43              4.39              66            6
             6               Neurology        Clinical         291         33.56     5.99          12             12         100.00              4.12              68            5
```

## Bed occupancy (average daily)

```
 department_id         department_name  total_beds  avg_occupied_beds  avg_available_beds  avg_occupancy_pct  peak_occupied_beds
             1               Emergency          30              28.39                1.61              94.63                  30
             5        General Medicine          28              24.64                3.36              88.02                  28
             2              Cardiology          22              17.64                4.36              80.18                  22
             7                Oncology          14              11.13                2.87              79.52                  14
             3             Orthopedics          18              14.27                3.73              79.26                  18
             8         General Surgery          20              15.81                4.19              79.03                  20
            10     Intensive Care Unit          12               9.44                2.56              78.70                  12
             6               Neurology          12               9.09                2.91              75.79                  12
             9 Obstetrics & Gynecology          14              10.59                3.41              75.63                  14
             4              Pediatrics          16              11.70                4.30              73.13                  16
```

## Appointment performance

```
 department_id         department_name  total_appointments  completed  cancelled  no_show  scheduled  completion_pct  cancellation_pct  avg_wait_min
             3             Orthopedics                 528        322        126       44         36           65.45             25.61         23.92
             5        General Medicine                 496        332         69       58         37           72.33             15.03         29.07
             8         General Surgery                 589        421         81       57         30           75.31             14.49         27.69
             9 Obstetrics & Gynecology                 503        372         57       37         37           79.83             12.23         24.71
             2              Cardiology                 546        402         60       43         41           79.60             11.88         25.15
             6               Neurology                 511        386         55       35         35           81.09             11.55         26.21
             4              Pediatrics                 499        393         46       27         33           84.33              9.87         21.61
             7                Oncology                 528        431         36       22         39           88.14              7.36         23.21
```

## Monthly admissions

```
  month  admissions  emergency_admissions  urgent_admissions  scheduled_admissions  avg_wait_min  avg_los  unique_patients
2026-05         704                   381                 57                   266         48.14     3.33              662
2026-06        1399                   739                154                   506         47.67     3.51             1233
2026-07        1368                   770                144                   454         48.03     3.47             1224
2026-08        1323                   747                137                   439         48.02     3.58             1196
2026-09        1308                   723                140                   445         48.19     3.40             1170
2026-10        1356                   730                146                   480         46.88     3.32             1211
2026-11        1173                   634                126                   413         47.90     3.18             1064
```

## Key insights (from synthetic data)

- Emergency handles the most admissions (3,218, 37.3% of all admissions).
- Emergency has the highest average daily bed occupancy (94.63%), leaving little surge capacity.
- Emergency has the longest average waiting time (68.03 min) and Emergency the lowest satisfaction (3.28); Oncology scores highest (4.39).
- Orthopedics has the highest appointment cancellation rate (25.61%).
- Overall bed occupancy is 80.11% and the 30-day readmission rate is 18.19%.