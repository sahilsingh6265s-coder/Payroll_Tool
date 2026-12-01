<div align="center">

# Shift Attendance & Payroll Reconciliation

**Turn shift rosters and clock punches into a reviewed, auditable payroll estimate.**

[Open the local app](http://127.0.0.1:8000/login/) · [Windows setup](START-HERE.md) · [Sample roster](reconciliation/samples/roster.csv) · [Sample punches](reconciliation/samples/punches.csv)

</div>

> **Local demo link:** the app runs on your own computer. Open [http://127.0.0.1:8000/login/](http://127.0.0.1:8000/login/) after starting the Windows launcher. This link is available only while the local server is running; it is not a public deployment.

## What this project does

This project provides a supervisor workflow for checking scheduled shifts against clock-in/clock-out records. It imports two CSV files, highlights incomplete or unusual attendance, lets a supervisor approve the payable interval with a recorded reason, and exports approved gross-pay estimates.

The repository also includes the Frappe HR source tree and an optional Employee Checkin export action. The standalone reconciliation app uses Django and SQLite for the local demo; it does not create salary slips or submit payroll back to Frappe.

## The pipeline

```text
Shift roster CSV ─┐
                  ├─> Validate & import ─> Match punches to shifts ─> Supervisor review
Clock punches CSV ┘                                                │
                                                                   v
                                                     Approve payable time + reason
                                                                   │
                                                                   v
                                              Download approved payroll CSV
```

1. **Provide the planned shifts.** The roster defines each employee, the shift window, and the INR hourly rate.
2. **Provide raw attendance events.** Punches are explicitly typed `IN` or `OUT` and timestamped. Overnight shifts use a next-day end timestamp.
3. **Validate and import.** The app checks the CSV headers, fields, timestamps, roster windows, and shift overlaps. The import is atomic: invalid input does not leave a partial batch. Re-importing identical shifts and punches adds no duplicates; conflicting roster data is rejected.
4. **Review each shift.** Punches are matched to an employee's roster window. The review shows original events and identifies issues such as a missing checkout, missing check-in, reversed times, or multiple punches.
5. **Approve payable time.** A supervisor checks or corrects the approved start and end, supplies a reason, and approves the shift. The approved interval must be positive and inside its roster window. The app records the reviewer, time, reason, and before/after state.
6. **Calculate and export.** Only approved shifts appear in the downloadable payroll CSV. Hours are rounded to four decimal places and estimated gross pay to two decimal places.

## Run it on Windows

1. Install Python 3.12 or 3.13 and the Windows Python Launcher. The first run needs internet access to install the pinned packages.
2. From the project folder, run this in PowerShell:

   ```powershell
   .\Start-Windows.bat
   ```

3. On first launch, create a supervisor username and password when Django prompts. Enter the password in the terminal; it is not stored in this README.
4. Keep that terminal open, then open the [local app login page](http://127.0.0.1:8000/login/). Sign in and use the Payroll review page.
5. To stop the server, press **Ctrl+C** in the launcher terminal.

The launcher creates `reconciliation\.venv` if needed, installs the app dependencies, applies database migrations, preserves the existing supervisor account and local SQLite data, and starts the web server. The default database is `reconciliation\demo.sqlite3`.

## Try the included payroll sample

On the Payroll review page, choose both files and select **Import CSV**:

| Upload field | Sample |
| --- | --- |
| Shift roster | [`reconciliation/samples/roster.csv`](reconciliation/samples/roster.csv) |
| Clock punches | [`reconciliation/samples/punches.csv`](reconciliation/samples/punches.csv) |

The sample creates two shifts and three punches:

- **EMP-001** has a complete 22:00–06:00 overnight shift at **₹200/hour**. Open its review, verify the interval, enter an approval reason, and approve it. The approved payroll export should show **8.0000 hours** and **₹1,600.00** estimated gross pay.
- **EMP-002** has an `IN` punch but no checkout. It should remain unapproved until a supervisor reviews and corrects it. Leave it pending to keep it out of the approved payroll export.

## CSV format

Headers must match exactly, in the order shown. Timestamps use `YYYY-MM-DD HH:MM:SS`.

**Roster** (`roster.csv`):

```csv
employee,start,end,hourly_rate
EMP-001,2026-11-23 22:00:00,2026-11-24 06:00:00,200
```

**Punches** (`punches.csv`):

```csv
employee,timestamp,type
EMP-001,2026-11-23 22:00:00,IN
EMP-001,2026-11-24 06:00:00,OUT
```

Each upload is limited to 2 MB. Shift windows must be positive and no longer than 24 hours; punch events must fall within a matching roster window. The workflow expects one `IN` and one `OUT` per shift for a clean match. Multiple punches require manual review.

## Payroll assumptions and boundaries

- Gross estimate = approved elapsed hours × roster hourly rate.
- The app uses one payable interval per shift and does not calculate taxes, deductions, overtime premiums, or breaks. Represent unpaid breaks as separate roster shifts if appropriate.
- Attendance timestamps are local wall-clock times; timezone conversion is not performed.
- Use synthetic data for demonstrations. A supervisor must review exceptions; this tool is not a payroll filing or salary-slip system.

## Optional Frappe HR integration

In an installed Frappe HR site, an HR Manager with Employee Checkin read and export permission can select check-in records with explicit `IN`/`OUT` types and use **Actions → Export Reconciliation Punches**. Import that punch CSV into this app alongside its matching roster CSV. The Django supervisor account is separate from the Frappe account.

## Tests

From the project folder, run the reconciliation app's tests with its environment:

```powershell
.\reconciliation\.venv\Scripts\python.exe -m pip install -r .\reconciliation\requirements-test.txt
.\reconciliation\.venv\Scripts\python.exe -m pytest -q .\reconciliation
```

See [START-HERE.md](START-HERE.md) for the full setup notes, PostgreSQL option, integration details, and test coverage.

## Project origin and license

The included HRMS source is based on [Frappe HR](https://github.com/frappe/hrms/tree/7216420935f6abe227a2fcb4a620995c6220f655). Its copyright notices and license are retained in [`license.txt`](license.txt). The reconciliation app, Windows launcher, setup guide, and Employee Checkin export integration are the project-specific additions.

