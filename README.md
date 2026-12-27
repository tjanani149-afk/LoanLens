# LoanLens: Loan Management and Repayment Analytics

A full-stack web application to manage loan customers, record repayments and view analytics,
built with Flask, PostgreSQL and vanilla JavaScript.

## Problem statement
Small lenders often track loans in spreadsheets, where balances drift, overpayments slip through
and summaries are manual. LoanLens stores loans in a relational database, enforces the money rules
on the server and calculates every summary from the records.

This version is a loan management application. It does **not** predict repayment.

## Features
- Registration, login and logout with hashed passwords
- Each user sees only their own data
- Customer and loan create, view, edit, delete, search and status filter
- Repayment recording with history; overpayment is blocked
- Dashboard: counts, totals, outstanding balance, status distribution, monthly repayments
- Responsive layout

## Technology stack
Python 3.13, Flask 3.1, PostgreSQL 16, psycopg 3 (plain parameterised SQL), HTML/CSS/JavaScript,
pytest, Gunicorn, Docker Compose.

## Architecture
```
Browser -> routes (HTTP) -> services (rules + SQL) -> PostgreSQL
```
There is no ORM, so there is no `models/` folder: the tables are defined in `migrations/`.

## Database schema
```
users 1──< customers 1──< loans 1──< repayments
```
| Table | Holds | Key rules |
|---|---|---|
| users | accounts | unique lowercase email |
| customers | borrowers, owned by a user | email unique per owner |
| loans | principal, total repayable, dates, status | amounts > 0, total >= principal; a customer with loans cannot be deleted |
| repayments | payments against a loan | amount > 0; deleted with the loan |

Every table has `created_at` and `updated_at` (kept current by a trigger). Money is `NUMERIC(12,2)`.
Outstanding = `total_repayable - SUM(repayments)`; it is never stored.

## API
All responses are JSON. Money is sent as a string. Except `GET /api/auth/csrf`, `register` and
`login`, every endpoint needs a login. Every POST, PUT, PATCH and DELETE needs an `X-CSRFToken` header.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/auth/csrf | get a CSRF token |
| POST | /api/auth/register | `name, email, password` |
| POST | /api/auth/login | `email, password` |
| POST | /api/auth/logout | end the session |
| GET | /api/auth/me | current user |
| GET, POST | /api/customers | list (`?q=`), create (`full_name, email, phone`) |
| GET, PUT, DELETE | /api/customers/{id} | view, replace, delete |
| GET, POST | /api/loans | list (`?q=&status=`), create (`customer_id, principal, total_repayable, issued_on, due_on`) |
| GET, PUT, DELETE | /api/loans/{id} | view with history, edit, delete |
| PATCH | /api/loans/{id}/status | `status`: `pending` or `defaulted` (`repaid` is automatic) |
| POST | /api/loans/{id}/repayments | `amount, paid_on, note` |
| DELETE | /api/repayments/{id} | undo a mistaken entry |
| GET | /api/dashboard | analytics |

Status codes: 200, 201, 204, 400 (bad JSON), 401, 403 (CSRF), 404 (missing or not yours),
409 (conflict), 422 (validation).

### Example (bash)
```bash
B=http://localhost:8000
curl -c jar -b jar $B/api/auth/csrf        # copy csrf_token into T
curl -c jar -b jar -H "Content-Type: application/json" -H "X-CSRFToken: $T" \
  -d '{"email":"demo@example.com","password":"YOUR_DEMO_PASSWORD"}' $B/api/auth/login
# the login response has a NEW csrf_token; use it from now on
curl -c jar -b jar -H "Content-Type: application/json" -H "X-CSRFToken: $T" \
  -d '{"amount":"99999","paid_on":"2026-12-01"}' $B/api/loans/1/repayments
```
Response (422):
```json
{"error": {"message": "Amount exceeds the outstanding balance of 10000.00.",
           "fields": {"amount": "Amount exceeds the outstanding balance of 10000.00."}}}
```
`GET /api/dashboard` (200, shortened):
```json
{"total_customers": 6, "total_loans": 6, "repaid_loans": 2, "pending_loans": 3,
 "defaulted_loans": 1, "total_loan_amount": "290000.00", "total_repaid": "118750.00",
 "outstanding_balance": "201900.00",
 "monthly_repayments": [{"month": "2026-07", "payments": 2, "total": "23000.00"}]}
```

## Folder structure
```
app/          Flask application (routes, services, templates, static)
migrations/   SQL schema files
scripts/      migrate.py, seed.py, create_test_db.sql
tests/        pytest suite
docs/         interview notes, screenshots
```

## Run with Docker (recommended, Windows and Linux)
Needs Docker Desktop (Windows) or Docker Engine with the Compose plugin (Linux).

1. Copy the settings file: `copy .env.example .env` (Windows) or `cp .env.example .env` (Linux).
2. Edit `.env`: set `SECRET_KEY`, `POSTGRES_PASSWORD` (letters and digits) and `DEMO_PASSWORD`.
3. Run:

```bash
docker compose up --build -d                 # build and start
docker compose exec web python scripts/seed.py   # optional fictional data
docker compose logs -f web                   # view logs
docker compose down                          # stop, keep data
docker compose down -v                       # DANGER: erases the development database
```
Open http://localhost:8000. The demo login is `demo@example.com` with your `DEMO_PASSWORD`.

On Linux, if Docker says permission denied, prefix the commands with `sudo`.

## Run locally without the web container
PostgreSQL can still come from Docker: `docker compose up -d db`.
Keep the password in `DATABASE_URL` the same as `POSTGRES_PASSWORD`.

Windows (PowerShell):
```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts/migrate.py
.venv\Scripts\python scripts/seed.py
.venv\Scripts\python run.py
```
Linux:
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/migrate.py
.venv/bin/python scripts/seed.py
.venv/bin/python run.py
```
Open http://127.0.0.1:5000.

### Using your own PostgreSQL installation
In `psql` as an administrator, then set the two URLs in `.env` to match:
```sql
CREATE USER loanlens WITH PASSWORD 'your-password';
CREATE DATABASE loanlens OWNER loanlens;
CREATE DATABASE loanlens_test OWNER loanlens;
```

## Tests
```bash
docker compose exec web pytest -v     # in Docker
.venv/bin/pytest -v                   # local (Windows: .venv\Scripts\pytest -v)
```
The tests **erase** the database in `TEST_DATABASE_URL` and refuse any name not ending in `_test`.

| File | Verifies |
|---|---|
| test_auth.py | hashing, duplicate and invalid login, logout, protected routes, CSRF, isolation between users |
| test_loans.py | customer and loan operations, invalid money and dates, repayments, status changes, simultaneous payments |
| test_analytics.py | dashboard totals match the records |

## Screenshots
![Dashboard](docs/screenshots/dashboard.png)
![Loan detail](docs/screenshots/loan-detail.png)
![Mobile](docs/screenshots/mobile.png)

## Security
Salted password hashes, signed HttpOnly SameSite cookies, CSRF tokens, parameterised SQL,
server-side validation, ownership checks on every query, text-only DOM rendering, a Content
Security Policy, and secrets from environment variables.

## Current limitations
- No login rate limiting, password reset or email verification
- A copied session cookie stays valid until it expires, even after logout
- No HTTPS setup (put a TLS proxy in front and set `SESSION_COOKIE_SECURE=1`)
- No interest or EMI schedules, roles, pagination or audit log
- Defaulted loans are marked by hand; their balance counts as outstanding
- One currency (INR)

## Future improvements
Rate limiting, pagination, CSV export, overdue detection, audit log, and a repayment prediction
model trained on a suitable public dataset.

## Author
**Janani T**  
Sethu Institute of Technology  
Email: [tjanani149@gmail.com](mailto:tjanani149@gmail.com)
