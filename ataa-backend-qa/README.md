# Ataa Backend — Donation & Needy Family Sponsorship System

**Course:** Software Engineering (901341) — Team: The Engineers 3
**Role:** Backend CRUD & Business Logic — Aya Omar Mohammad Al-Harahsheh (2100908106)

Tier 2 (Flask) + Tier 3 (SQLAlchemy over SQLite), following the team's
System Architecture & Data Design document.

## Files

| File | What it does |
|------|--------------|
| `models.py` | The 3 tables: USERS, CAMPAIGNS, DONATIONS (with CHECK and FOREIGN KEY constraints) |
| `auth.py` | Auth & RBAC module: register, login, logout, `login_required`, `admin_required` |
| `campaigns.py` | Campaign service: browse/search, admin CRUD, summary report |
| `donations.py` | Donation service: donate, my donations, edit/cancel, admin confirm (atomic) |
| `app.py` | Starts the app, creates the database and the first admin account |
| `tests/test_api.py` | 30 unit tests (FR-1 to FR-5, NFR-3, NFR-4) |

## How to run

```
pip install -r requirements.txt
python app.py
```

The server runs on http://127.0.0.1:5000

Default admin account: `admin@ataa.com` / `admin123`

## How to run the tests

```
pip install -r requirements-dev.txt
python -m pytest -v                  # 146 pass + 20 known-defect xfails
python -m pytest --cov               # coverage (100% of service/model code)
```

## Documentation

| Document | Contents |
|----------|----------|
| [docs/API.md](docs/API.md) | Every endpoint: fields, rules, status codes, curl examples, permission matrix |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Tiers, modules, ER diagram, donation state machine, security model |
| [docs/TEST_PLAN.md](docs/TEST_PLAN.md) | Strategy, how to run, requirements traceability |
| [TEST_CASES.md](TEST_CASES.md) | Per-test table (TC-01 … TC-110, workflows, defects) |
| [docs/QA_REPORT.md](docs/QA_REPORT.md) | Findings: 11 defects with severity, impact and fixes |

> **Before deploying:** set the `SECRET_KEY` environment variable and change the seeded admin password — see the QA report (DEF-09, DEF-10).

## API Endpoints

| FR | Method | Endpoint | Who |
|----|--------|----------|-----|
| FR-1 | POST | `/auth/register` | Anyone |
| FR-1 | POST | `/auth/login` | Anyone |
| FR-1 | POST | `/auth/logout` | Logged in |
| FR-1 | GET | `/auth/me` | Logged in |
| FR-2 | GET | `/campaigns?q=&category=` | Anyone |
| FR-2 | GET | `/campaigns/<id>` | Anyone |
| FR-3 | POST | `/campaigns/<id>/donate` | Donor |
| FR-3 | GET | `/donations/mine` | Logged in |
| FR-4 | PUT | `/donations/<id>` | Donor (own PENDING only) |
| FR-4 | GET | `/admin/donations?status=PENDING` | Admin |
| FR-4 | POST | `/admin/donations/<id>/confirm` | Admin |
| FR-5 | GET | `/admin/campaigns` | Admin |
| FR-5 | POST | `/admin/campaigns` | Admin |
| FR-5 | PUT | `/admin/campaigns/<id>` | Admin |
| FR-5 | DELETE | `/admin/campaigns/<id>` | Admin |
| FR-5 | GET | `/admin/reports/summary` | Admin |

### Request examples (JSON)

- Register: `{"full_name": "Ahmad Ali", "email": "ahmad@test.com", "password": "123456"}`
- Create campaign: `{"title": "Food baskets", "category": "Food", "target_amount": 1000, "description": "..."}`
- Close campaign: `PUT /admin/campaigns/1` with `{"status": "CLOSED"}`
- Donate: `{"amount": 150, "note": "For my father"}`
- Edit donation: `{"amount": 200}` — Cancel donation: `{"status": "CANCELLED"}`

## Business rules

- New donations start as **PENDING**; `collected_amount` only grows when the admin confirms.
- Confirming updates the donation status and `collected_amount` in one transaction (NFR-4.1).
- Confirming a donation twice returns **409** (NFR-4.3).
- Donors can edit or cancel only their own PENDING donations (NFR-3.3).
- `remaining_amount = target_amount - collected_amount` is calculated, not stored.
- A campaign that already has donations cannot be deleted (returns 409); the admin closes it instead.
- New accounts are always DONOR; admin accounts are created by the system.

## Status codes

`200` OK · `201` Created · `400` Bad input · `401` Not logged in · `403` Not allowed · `404` Not found · `409` Conflict
