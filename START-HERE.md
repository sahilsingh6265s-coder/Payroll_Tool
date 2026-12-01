# Shift Attendance and Payroll Reconciliation

## Run on Windows

1. Extract the entire ZIP to a short folder such as C:\Projects. Install Python 3.12 with the Windows Python launcher. The first setup needs internet access for Python dependencies.
2. Open Start-Windows.bat. At first launch, choose your supervisor username and password when prompted. Password entry is hidden.
3. Visit http://127.0.0.1:8000/ and sign in. Leave the terminal open during the demo. Press Ctrl+C to stop.
4. The reconciliation folder contains the custom Django application. You can open this folder in VS Code. The local database keeps records between runs.

## Reproduce the demo

1. On Payroll review, select reconciliation/samples/roster.csv and punches.csv and click Import CSV. The result is two shifts and three punches. Both shifts initially await approval.
2. Open EMP-001. Check the 22:00 to 06:00 interval, enter a reason, and approve. Download the CSV. It contains one employee, 8.0000 hours, and INR 1600.00.
3. Import the same two files again. The page reports zero new records, and the export stays the same.
4. Review EMP-002, whose checkout is missing. Set approved out to 2026-11-24 06:00:00, enter a reason, and approve. The second employee now appears in the export. Open the review again to see the original punch and reviewer history.

## Other systems and PostgreSQL

In the reconciliation directory, create and activate a Python 3.12 virtual environment. Run:

    python -m pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver 127.0.0.1:8000

SQLite is the local default. To use PostgreSQL, create a dedicated database with an owner account. Set PGDATABASE, PGUSER, PGPASSWORD, PGHOST and PGPORT in the shell before migration, account creation and startup. Tests with PostgreSQL need an account permitted to create its temporary test database.

## Frappe integration

The full Frappe HR source tree is included. In an installed HRMS site running this source version, rebuild HRMS assets and clear the site cache. As an HR Manager with Employee Checkin read and export permissions, select explicitly typed records in the Employee Checkin list and choose Actions → Export Reconciliation Punches. Import the resulting CSV together with the matching roster in the companion. The supervisor account in Django is local to that application.

The reconciliation tool accepts CSVs and exports a review file. It does not submit salary slips back to Frappe. Hours use a single local clock and a single payable interval per shift. Separate IN and OUT records are required. Overnight shifts need an explicit next-day end date. Out-of-window events reject the batch and identify the unmatched employee and time. Split shifts should be separate roster rows. Multiple punches in one window require manual review. Payroll estimates use INR hourly rates and exclude breaks unless represented as separate shifts, tax, deductions, and overtime premiums. Use synthetic data for demonstrations.

## Verification

In reconciliation, run:

    python -m pip install -r requirements-test.txt
    python -m pytest -q

Seven application tests were run on SQLite and PostgreSQL. They exercise import, approval, CSV export, overnight boundaries, duplicate replay, correction history, late punches, stale approvals, atomic rollback, and supervisor access. The Frappe action received Python and JavaScript syntax checks. A full Frappe Bench installation and the Windows launcher were not executed during packaging.

## Provenance

Upstream: https://github.com/frappe/hrms/tree/7216420935f6abe227a2fcb4a620995c6220f655
The original source archive was downloaded from GitHub. Its copyright notices and license.txt are included. Custom changes comprise the reconciliation directory, this guide, the launcher, an entry in README.md, and the Employee Checkin CSV export action and server method under hrms/hr/doctype/employee_checkin. The new code is distributed under the same license as the included upstream project.
