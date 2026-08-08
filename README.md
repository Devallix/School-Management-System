# Ebenezer Educational Centre Management System (EBSMS)

A full-featured Django platform for managing a basic school: students, teachers,
attendance, examinations and results, promotions, finance, library, analytics,
reports, and system settings.

- **Framework:** Django 6.0 / SQLite (dev) · PostgreSQL (prod)
- **UI:** Bootstrap 5, Chart.js, Font Awesome
- **Theme:** Ebenezer maroon (dark `#4a1b1b` / light `#C65353`)

---

## Table of Contents

1. [Features](#features)
2. [Quick Start (Development)](#quick-start-development)
3. [Configuration](#configuration)
4. [Seeding Data](#seeding-data)
5. [Running Tests](#running-tests)
6. [Module Guide](#module-guide)
7. [Deployment (Production)](#deployment-production)
8. [Project Structure](#project-structure)

---

## Features

| Area | Highlights |
| --- | --- |
| **Accounts & Security** | Roles (Principal, Assistant Principal, Teacher, Bursar, Librarian, Admin), audit logging, login activity, password policy, maintenance mode |
| **Academics** | Academic years, terms, school levels, classes, subjects |
| **Students** | Admissions, guardians, enrollments, documents, CSV exports |
| **Teachers** | Teacher profiles, user accounts, class/subject assignments |
| **Attendance** | Daily class registers with present/absent/late status |
| **Results** | Examinations, class sheets, grade bands, term reports, rankings |
| **Promotions** | Annual promotion/repetition workflow per class |
| **Finance** | Fee items, invoices, payments, expenses, revenue summary |
| **Library** | Catalogue, copies/inventory, members, issuing & returns, fines |
| **Analytics** | Cross-module charts, rule-based student risk assessment |
| **Reports** | Branded printable & exportable reports (enrollment, attendance, results, directory) |
| **Settings** | School profile, academic config, preferences, backups/restore, system health |

---

## Quick Start (Development)

Prerequisites: Python 3.12+.

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd "Ebenezer School Management System"

# 2. Create and activate a virtual environment
py -m venv .venv
.\.venv\Scripts\activate        # Windows
# source .venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements/development.txt

# 4. Configure environment
copy .env.example .env           # Windows
# cp .env.example .env           # macOS / Linux

# 5. Prepare the database and seed foundational data
python manage.py migrate
python manage.py seed_data

# 6. Create a superuser
python manage.py createsuperuser

# 7. Run the development server
python manage.py runserver
```

Open <http://127.0.0.1:8000/> and log in.

---

## Configuration

Settings are split across `config/settings/`:

| File | Purpose |
| --- | --- |
| `base.py` | Shared settings, environment loading via `.env` |
| `development.py` | Development extras (debug toolbar) |
| `production.py` | Production hardening (secure cookies, HTTPS, WhiteNoise) |

Copy `.env.example` to `.env` and set:

| Variable | Description |
| --- | --- |
| `SECRET_KEY` | Django secret key (random in production) |
| `DEBUG` | `True` in development, `False` in production |
| `ALLOWED_HOSTS` | Comma-separated hostnames |
| `DATABASE_NAME/USER/PASSWORD/HOST/PORT` | PostgreSQL settings (production) |
| `EMAIL_HOST*` | SMTP settings for notifications |
| `DEFAULT_FROM_EMAIL` | Sender address for system emails |

---

## Seeding Data

```bash
python manage.py seed_data
```

Idempotent; creates school levels (KG, Primary, JHS), their classes, core subjects,
default system preferences, and the settings singletons (school profile, academic
configuration, password policy).

---

## Running Tests

```bash
python manage.py test
```

The full suite covers models, forms, views, services, and workflows across every app.

---

## Module Guide

All modules live under the `templates/<module>/` directory and expose their URLs under
`/<module>/`. Every list view supports search, filters, pagination, and CSV export.

- **Dashboard** — `dashboard:index` — KPIs, enrollment/gender/class/attendance charts, quick actions.
- **Academics** — manage years, terms, levels, classes, subjects.
- **Students** — `students` — admissions and student records with guardians and documents.
- **Teachers** — `teachers` — staff teaching assignments and accounts.
- **Attendance** — `attendance` — daily registers and summaries.
- **Results** — `results` — examinations, class sheets, report cards, rankings.
- **Promotions** — `promotions` — annual promote/repeat workflow.
- **Finance** — `finance` — fees, invoices, payments, expenses.
- **Library** — `library` — catalogue, inventory, members, issues, fines.
- **Analytics** — `analytics` — charts across modules plus risk assessment (`analytics:risk_list`).
- **Reports** — `reports` — branded enrollment/attendance/results/directory reports.
- **Settings** — `settings_app` — school profile, preferences, security dashboards, backup/restore, maintenance, health.

---

## Deployment (Production)

1. Install production dependencies: `pip install -r requirements/production.txt`.
2. Configure `.env` with a real `SECRET_KEY`, `DJANGO_ENV=production`, `DEBUG=False`, allowed hosts, and PostgreSQL credentials.
3. Collect static files: `python manage.py collectstatic`.
4. Run migrations and seed data: `python manage.py migrate && python manage.py seed_data`.
5. Serve with Gunicorn behind Nginx:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

6. Nginx serves static/media and proxies requests to Gunicorn. Static files are handled
   by WhiteNoise when not served by Nginx.

---

## Project Structure

```
config/          Django settings, root urls, wsgi/asgi
core/            Shared models, mixins, CSV export, template filters, seed command
accounts/        CustomUser, roles, auth views, audit middleware
dashboard/       Landing dashboard
academics/       Years, terms, levels, classes, subjects
students/        Students, guardians, admissions, enrollments
teachers/        Teacher profiles and assignments
teacher_workspace/  Teacher-facing tools
attendance/      Attendance records
results/         Examinations and results
promotions/      Promotion workflow
finance/         Fees, invoices, payments, expenses
library/         Catalogue, inventory, members, issues, fines
analytics/       Aggregations, charts, risk assessment
reports/         Branded reports and exports
settings_app/    Settings, security, backup, health
templates/       Project-wide templates + components
static/          Custom static assets
```
