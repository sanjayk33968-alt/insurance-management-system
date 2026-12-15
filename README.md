# Insurance Management System

Internship task **PY-FN-005** | Student code **DAS-FN-005** | Data Alcott Systems
Task page: https://www.freeinternships.in/blog/

Insurance policy, customer, claim, premium, agent, commission, renewal, and reporting application.

## Demo video

[Watch the Insurance Management System demo on YouTube](https://www.youtube.com/watch?v=LI_qvhTGSl4)

[![Watch the project demo](https://img.youtube.com/vi/LI_qvhTGSl4/hqdefault.jpg)](https://www.youtube.com/watch?v=LI_qvhTGSl4)

## Screenshots

The supplied screenshots are displayed below and stored in [`submission/screenshots`](submission/screenshots/). These ten captures show desktop layouts; mobile screenshots are still needed to complete the internship's desktop-and-mobile screenshot requirement.

| Agent sign-in | Manager overview |
| --- | --- |
| <img src="submission/screenshots/01-agent-sign-in-desktop.png" width="420" alt="Agent sign-in page"> | <img src="submission/screenshots/02-manager-dashboard-overview-desktop.png" width="420" alt="Manager dashboard overview"> |

| Manager activity and payments | Manager claims and team |
| --- | --- |
| <img src="submission/screenshots/03-manager-dashboard-chart-and-payments-desktop.png" width="420" alt="Manager dashboard chart and premium follow-ups"> | <img src="submission/screenshots/04-manager-dashboard-claims-and-team-desktop.png" width="420" alt="Manager dashboard claims and agent performance"> |

| Policy form, top | Policy form, lower section |
| --- | --- |
| <img src="submission/screenshots/05-policy-create-form-top-desktop.png" width="420" alt="Create policy form, top section"> | <img src="submission/screenshots/06-policy-create-form-bottom-desktop.png" width="420" alt="Create policy form, lower section"> |

| Customer overview | Customer activity |
| --- | --- |
| <img src="submission/screenshots/07-customer-dashboard-overview-desktop.png" width="420" alt="Customer dashboard overview"> | <img src="submission/screenshots/08-customer-dashboard-activity-desktop.png" width="420" alt="Customer dashboard activity"> |

| Agent overview | Agent activity |
| --- | --- |
| <img src="submission/screenshots/09-agent-dashboard-overview-desktop.png" width="420" alt="Agent dashboard overview"> | <img src="submission/screenshots/10-agent-dashboard-activity-desktop.png" width="420" alt="Agent dashboard activity"> |

## Stack

Python 3.14 Â· Django 6.1.4 Â· Django REST Framework Â· MySQL 8 Â· HTML/CSS Â· Bootstrap 5 Â· JavaScript Â· Chart.js Â· ReportLab Â· OpenPyXL

Django uses mysqlclient when its native driver loads. On Windows environments that block its native extension, the settings use the pure-Python PyMySQL compatibility driver instead; both connect through Django's MySQL backend.

## Features

- Insurance company, product, and policy management for life, health, auto, property, travel, and business policies.
- Customer and policyholder records; agent profiles, license details, and commission rates.
- Customer claim submission and supporting document uploads; staff can move a claim through review, approve or reject it, then record its payment.
- Premium payment tracking with staff actions to mark a payment paid, overdue, or cancelled, plus due dates, transaction details, and receipt numbers.
- Staff policy status actions; record lists include relevant details, search, and status or policy-type filters.
- Policy renewal records, renewal action, and due-date reminders.
- Automatic agent commission calculation when a policy is assigned to an agent (premium Ã— commission rate); unpaid commissions update when the policy premium changes.
- Dashboard counts, policy type chart, payment due list, recent claims, and agent performance.
- PDF and Excel reports for policies, claims, premium payments, commissions, agents, and renewals.
- Authenticated web interface, Django admin, and authenticated REST API.

## Requirements

Install Python 3.14 and MySQL Server 8. MySQL Server must be running before the app starts.

Create the database and application user from MySQL Workbench or an administrator account:

    CREATE DATABASE insurance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    CREATE USER 'insurance_user'@'localhost' IDENTIFIED BY 'choose-a-password';
    GRANT ALL PRIVILEGES ON insurance_db.* TO 'insurance_user'@'localhost';
    FLUSH PRIVILEGES;

## Local setup (Windows PowerShell)

From this project directory:

    py -3.14 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    Copy-Item .env.example .env

Edit .env and set MYSQL_PASSWORD to the database user's password. Set DJANGO_SECRET_KEY to a private random value. For SMTP reminders, configure EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend plus EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, and DEFAULT_FROM_EMAIL. Keep .env private.

Initialize the schema, create a staff login, add synthetic demo records, then run the app:

    python manage.py migrate
    python manage.py createsuperuser
    python manage.py seed_demo
    python manage.py runserver

Open http://127.0.0.1:8000/ and sign in with the account created by createsuperuser, or use one of the local synthetic accounts listed on the login page:

| Role | Username | Password |
| --- | --- | --- |
| Customer | `demo_customer` | `CustomerDemo123!` |
| Customer | `demo_customer2` | `CustomerDemo123!` |
| Agent | `demo_agent` | `AgentDemo123!` |
| Agent | `demo_agent2` | `AgentDemo123!` |
| Administrator | `demo_manager` | `ManagerDemo123!` |

These are shared local demo credentials. Change or remove them before any public deployment.

## Sign-up and account access

Customer and agent registration use separate routes: `/signup/customer/` and `/signup/agent/`. Sign-in routes are `/login/customer/`, `/login/agent/`, and `/login/manager/`; each rejects accounts from the other roles. Manager accounts are created by authorized staff only. Agent sign-up requires an active insurance company, contact details, and license details. After registration, agents can see only policies assigned to them and the related records. Customers can see their own policies, policyholder profile, claims, payments, and renewals, and can submit claims and upload documents for their own policies. Staff accounts can manage all records and review claims. Non-staff accounts cannot create, edit, or delete shared management records. These checks apply to both the web pages and REST API.

## Reports and API

Download PDF or Excel reports from /reports/<dataset>/<format>/, where dataset is policies, claims, payments, commissions, agents, or renewals and format is pdf or xlsx. The API root is /api/ and includes companies, policies, policyholders, claims, claim-documents, premium-payments, agents, commissions, renewals, and products. API requests require authentication.

## Automated reminders

The command sends reminders at selected lead times (default 30, 7, 1, and 0 days):

    python manage.py send_reminders
    python manage.py send_reminders --days 14,3,0

The default email backend prints reminders to the console. Configure SMTP in .env for delivery. To schedule daily delivery at 9:00 AM while your Windows account is signed in, run:

    .\scripts\register_reminders.ps1

The scheduled task calls this app's reminder command daily. Configure the MySQL connection and SMTP settings in .env before registering it. Remove it with:

    Unregister-ScheduledTask -TaskName "Insurance Management Reminders" -Confirm:$false

## Tests

Run the automated workflow suite against its isolated SQLite test database:

    python manage.py test policies --settings=insurance.test_settings

The application itself remains configured to use MySQL.

## MySQL schema dump

The repository includes [`database.sql`](database.sql), a schema-only MySQL dump. It contains table definitions and constraints, not local account/customer data. To rebuild the schema, create an empty `insurance_db` database and import the dump from Command Prompt:

    mysql -u insurance_user -p insurance_db < database.sql

Then generate synthetic sample records using `python manage.py seed_demo`. Alternatively, create the schema through migrations with `python manage.py migrate` and then run `python manage.py seed_demo`.

To regenerate the schema-only dump on Windows, run:

    .\scripts\export_schema.ps1

The export script reads local MySQL settings from `.env`. Keep real customer records and credentials out of this public repository.

## Public GitHub repository

After signing in with the GitHub CLI, create and push the public repository from this folder:

    gh auth login
    gh repo create insurance-management-system --public --source=. --remote=origin --push --description "Django insurance management internship project"

## Internship submission

The 1–2 page project report is available in [`submission/PROJECT_REPORT.pdf`](submission/PROJECT_REPORT.pdf), with its editable source in [`PROJECT_REPORT.md`](PROJECT_REPORT.md). The ten supplied desktop screenshots and YouTube demo link are displayed above and documented in [`submission/README.md`](submission/README.md). Mobile view screenshots are still needed to complete the desktop-and-mobile requirement. Deploy through a hosting account you control, then submit the repository and video through https://www.freeinternships.in/blog/.
