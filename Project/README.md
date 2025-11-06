# Personal Finance Tracker (Django + FastAPI + Chart.js + Tailwind)

A clean, modern personal finance tracker built with Django (auth, templates, admin) and FastAPI (JSON API), visualized with Chart.js and styled with Tailwind CSS.

## Features
- User auth (signup, login, logout, password reset)
- Categories, Expenses, Budgets
- Dashboard: totals, spending by category, monthly trend, budget progress
- CSV import/export (auto-create missing categories)
- REST API via FastAPI with JWT auth
- Admin panel with quick metrics

## Directory Tree
```
.
├─ config/
│  ├─ __init__.py
│  ├─ asgi.py
│  ├─ settings.py
│  ├─ urls.py
│  └─ wsgi.py
├─ finance/
│  ├─ __init__.py
│  ├─ admin.py
│  ├─ api.py
│  ├─ apps.py
│  ├─ forms.py
│  ├─ management/
│  │  ├─ __init__.py
│  │  └─ commands/
│  │     └─ seed_data.py
│  ├─ models.py
│  ├─ urls.py
│  └─ views.py
├─ templates/
│  └─ finance/
│     ├─ base.html
│     ├─ budgets.html
│     ├─ dashboard.html
│     ├─ expenses.html
│     └─ signup.html
├─ .gitignore
├─ manage.py
├─ requirements.txt
└─ README.md
```

## Setup (Windows, PowerShell)

1) Create and activate a virtual environment
```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

2) Install dependencies
```powershell
pip install -r requirements.txt
```

3) Initialize database and create a superuser
```powershell
python manage.py migrate
python manage.py createsuperuser
```

4) (Optional) Seed demo data
```powershell
python manage.py seed_data
```

5) Run the ASGI server (serves both Django and FastAPI)
```powershell
uvicorn config.asgi:application --reload
```
Navigate to:
- Web app: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/
- API docs (FastAPI): http://127.0.0.1:8000/api/docs

## Using the API (JWT)

1) Obtain a token
```http
POST /api/token
Content-Type: application/json

{"username":"<your_user>","password":"<your_pass>"}
```

Response:
```json
{"access_token": "<JWT>", "token_type": "bearer"}
```

2) Call endpoints with Authorization header:
- GET /api/expenses
- POST /api/expenses
- PUT /api/expenses/{id}
- DELETE /api/expenses/{id}
- GET /api/budgets
- POST /api/budgets

Example (PowerShell with curl):
```powershell
$token = "<JWT>"
curl -H "Authorization: Bearer $token" http://127.0.0.1:8000/api/expenses
```

## CSV Format
- Headers: date, amount, category, description
- Example:
```
2025-10-01,12.50,Groceries,Milk & Bread
2025-10-02,30.00,Transport,Bus pass
```

## Styling
- Tailwind via CDN (no build step)
- Chart.js via CDN
- Minimal, modern cards and tables; responsive charts

## Admin Metrics
- Total users
- Expense totals and counts per user (top 10)

## Recommended Commit Breakdown
- chore: init repo, add .gitignore, requirements
- feat: add Django project, settings, ASGI
- feat: finance app models + admin
- feat: forms, views, URLs
- feat: templates with Tailwind + charts
- feat: FastAPI JWT + endpoints
- feat: CSV import/export
- feat: seed data command
- docs: README with setup, usage

## Troubleshooting
- If static files (admin) don’t show in dev, ensure DEBUG=True and you’re running via Uvicorn with config.asgi:application.
- For CSV dates, ISO (YYYY-MM-DD) is preferred; other formats are parsed best-effort.
- To change JWT expiry/algorithm, edit JWT_* in `config/settings.py`.
