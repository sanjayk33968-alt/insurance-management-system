# Insurance Management System — Project Report

**Task:** PY-FN-005 · **Student code:** DAS-FN-005 · **Industry:** Insurance

## Objective
Build an insurance management platform to organize policies, customers, claims, premiums, agents, renewals, and reports.

## Technology
Python 3.14, Django 6.1.4, Django REST Framework, MySQL 8, Bootstrap 5, HTML/CSS, JavaScript, Chart.js, ReportLab, and OpenPyXL. PyMySQL provides a pure-Python fallback when the native MySQL driver is blocked on Windows.

## Features
Insurance companies and products; policies across life, health, auto, property, travel, and business; customer/policyholder records; claims with staff review, payment, and documents; premium status and due-date tracking; agents, licenses, and automatically calculated commissions; renewal management and reminders; dashboard analytics; PDF/Excel reports for policies, claims, payments, commissions, agents, and renewals; authenticated pages, admin, and REST endpoints.

## Database design
The relational models are InsuranceCompany, InsuranceProduct, Policy, PolicyHolder, Agent, Claim, ClaimDocument, PremiumPayment, Commission, and PolicyRenewal. Django's built-in user model supports authentication and links customer and agent records.

## Learning outcomes
Practiced Django models and migrations, MySQL relationships, CRUD pages, REST APIs, file uploads, email reminders, dashboard charts, PDF/Excel reports, environment-based configuration, and repository documentation.
