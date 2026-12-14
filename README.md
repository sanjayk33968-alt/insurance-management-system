# Insurance Management System

Internship task **PY-FN-005** | Student code **DAS-FN-005** | Data Alcott Systems
Task page: https://www.freeinternships.in/blog/

Insurance policy, customer, claim, premium, agent, commission, renewal, and reporting application.

## Stack

Python 3.14 Â· Django 6.1.4 Â· Django REST Framework Â· MySQL 8 Â· HTML/CSS Â· Bootstrap 5 Â· JavaScript Â· Chart.js Â· ReportLab Â· OpenPyXL

Django uses mysqlclient when its native driver loads. On Windows environments that block its native extension, the settings use the pure-Python PyMySQL compatibility driver instead; both connect through Django's MySQL backend.

## Features

- Insurance company, product, and policy management for life, health, auto, property, travel, and business policies.
- Customer and policyholder records; agent profiles, license details, and commission rates.
- Claim submission, staff review, approve/reject workflow, payment records, and supporting document uploads.
- Premium payment tracking, due dates, status, transaction details, and receipt numbers.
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

Open http://127.0.0.1:8000/ and sign in with the account created by createsuperuser. Synthetic demo user: demo_customer / ChangeMe123! Do not use that password for a live deployment.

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

After applying migrations, create the required schema-only dump with:

    .\scripts\export_schema.ps1

Demo data is created with seed_demo. The export script reads local MySQL settings from .env and writes schema-only SQL. Keep real customer records and credentials out of this public repository.

## Public GitHub repository

After signing in with the GitHub CLI, create and push the public repository from this folder:

    gh auth login
    gh repo create insurance-management-system --public --source=. --remote=origin --push --description "Django insurance management internship project"

## Internship submission

Add at least seven desktop/mobile screenshots, the 1â€“2 page project report, and the 3â€“5 minute demo video. Deploy through a hosting account you control, then submit the repository and video through https://www.freeinternships.in/blog/.
