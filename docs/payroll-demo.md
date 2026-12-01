# Payroll demo walkthrough

Follow two sample overnight shifts through the Django reconciliation app. The results below were captured from a run of its import, supervisor approval, and payroll export endpoints using synthetic data. No sign-in is required to read the walkthrough.

[Sample shift roster](../reconciliation/samples/roster.csv) · [Sample clock punches](../reconciliation/samples/punches.csv) · [Run the application locally](../START-HERE.md)

## 1. Import the sample shifts

Two overnight shifts and three punches imported from the sample CSV files.

| Employee | Shift | Review status | Approved hours | Gross pay (INR) |
|---|---|---|---:|---:|
| EMP-001 | 22:00 – 06:00 | Ready for approval | — | — |
| EMP-002 | 22:00 – 06:00 | Missing checkout | — | — |

## 2. Approve the complete shift

8 hours × ₹200/hour = ₹1,600. The incomplete shift stays pending.

| Employee | Shift | Review status | Approved hours | Gross pay (INR) |
|---|---|---|---:|---:|
| EMP-001 | 22:00 – 06:00 | Approved | 8.0000 | 1600.00 |
| EMP-002 | 22:00 – 06:00 | Missing checkout | — | — |

## 3. Repeat the same import

Zero new shifts and zero new punches. Approved gross pay stays at ₹1,600.

| Employee | Shift | Review status | Approved hours | Gross pay (INR) |
|---|---|---|---:|---:|
| EMP-001 | 22:00 – 06:00 | Approved | 8.0000 | 1600.00 |
| EMP-002 | 22:00 – 06:00 | Missing checkout | — | — |

## 4. Export approved payroll

The downloaded CSV contains one employee. EMP-002 remains in the review queue because its checkout is missing.

```csv
employee,shift_start,approved_in,approved_out,hours,hourly_rate_inr,estimated_gross_inr
EMP-001,2026-11-23 22:00:00,2026-11-23 22:00:00,2026-11-24 06:00:00,8.0000,200.00,1600.00
```
