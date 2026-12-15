# Ataa Backend — Architecture & Design

## Overview

A three-tier design implemented as one Flask application (Tiers 2 and 3; the client is Tier 1 and lives outside this repository).

```mermaid
flowchart LR
    C[Tier 1: Client / frontend] -- JSON over HTTP + session cookie --> R
    subgraph T2[Tier 2: Flask application]
        R[Routing / blueprints] --> A[auth.py<br/>Auth & RBAC]
        R --> CS[campaigns.py<br/>Campaign service]
        R --> D[donations.py<br/>Donation service]
    end
    A --> M
    CS --> M
    D --> M
    subgraph T3[Tier 3: Data access]
        M[models.py<br/>SQLAlchemy ORM] --> DB[(SQLite<br/>ataa.db)]
    end
```

## Modules

| File | Responsibility | Key functions |
|------|----------------|---------------|
| `app.py` | Application factory `create_app(test_config)`, registers blueprints, enables SQLite foreign keys, creates tables, seeds the first admin | `create_app`, `enable_foreign_keys` |
| `auth.py` | Registration, login/logout, session lookup, access-control decorators | `login_required`, `admin_required`, `current_user` |
| `campaigns.py` | Public browse/search, admin CRUD, summary report, input validation for campaigns | `read_campaign_fields` |
| `donations.py` | Submit/list/edit/cancel donations, admin list and atomic confirm | `read_amount`, `confirm_donation` |
| `models.py` | The three tables, CHECK constraints, derived values, serialisation | `User`, `Campaign`, `Donation` |
| `database/schema.sql` | Reference SQL equivalent of `models.py` | — |

## Data model

```mermaid
erDiagram
    USERS ||--o{ CAMPAIGNS : creates
    USERS ||--o{ DONATIONS : makes
    CAMPAIGNS ||--o{ DONATIONS : receives
    USERS {
        int user_id PK
        string full_name
        string email UK
        string password_hash
        string role "DONOR | ADMIN"
        datetime created_at
    }
    CAMPAIGNS {
        int campaign_id PK
        int created_by FK
        string title
        text description
        string category
        numeric target_amount "> 0"
        numeric collected_amount ">= 0"
        string status "ACTIVE | CLOSED"
        datetime created_at
    }
    DONATIONS {
        int donation_id PK
        int donor_id FK
        int campaign_id FK
        numeric amount "> 0"
        string status "PENDING | CONFIRMED | CANCELLED"
        string note
        datetime created_at
        datetime updated_at
    }
```

Integrity is enforced twice: in application code (validation returns 400/409) and in the database (CHECK, UNIQUE and FOREIGN KEY constraints; `PRAGMA foreign_keys=ON` is switched on for every connection).

## Donation state machine

```mermaid
stateDiagram-v2
    [*] --> PENDING: donor submits (POST /campaigns/id/donate)
    PENDING --> PENDING: donor edits amount / note
    PENDING --> CANCELLED: donor cancels
    PENDING --> CONFIRMED: admin confirms (adds amount to campaign)
    CANCELLED --> [*]
    CONFIRMED --> [*]
```
`CONFIRMED` and `CANCELLED` are terminal: further edits or confirms return `409`.

## Confirm sequence (the money-critical path)

```mermaid
sequenceDiagram
    participant Admin
    participant API as donations.py
    participant DB as SQLite
    Admin->>API: POST /admin/donations/7/confirm
    API->>API: admin_required (401/403)
    API->>DB: load donation 7
    alt not found
        API-->>Admin: 404
    else status != PENDING
        API-->>Admin: 409 (no double counting)
    else PENDING
        API->>DB: donation.status = CONFIRMED
        API->>DB: campaign.collected_amount += amount
        API->>DB: COMMIT (single transaction)
        alt commit fails
            API->>DB: ROLLBACK
            API-->>Admin: 500 "Nothing was changed"
        else ok
            API-->>Admin: 200 donation + campaign
        end
    end
```

## Security model

| Concern | Mechanism | Where |
|---------|-----------|-------|
| Password storage (NFR-3.1) | Werkzeug salted hash; plain password never stored or returned | `auth.py` |
| Role-based access (NFR-3.2) | `@admin_required` → 401 / 403 | `auth.py` |
| Ownership (NFR-3.3) | donor id compared with session user before any change | `donations.py` |
| SQL injection (NFR-3.4) | ORM parameter binding; no string-built SQL | all services |
| Privilege escalation | role is forced to `DONOR` on register; admin seeded by system | `auth.py`, `app.py` |
| Account enumeration | identical 401 for unknown email and wrong password | `auth.py` |
| Session | Flask signed cookie, `session.clear()` on login/logout | `auth.py` |

Known gaps (secret-key default, seeded admin password, no rate limiting, no CSRF protection) are listed in [QA_REPORT.md](QA_REPORT.md).

## Configuration

| Setting | Source | Default |
|---------|--------|---------|
| `SECRET_KEY` | environment variable | `change-this-secret-key` (**development only**) |
| `SQLALCHEMY_DATABASE_URI` | `create_app(test_config)` | `sqlite:///ataa.db` |
| Overrides for tests | `create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})` | — |

## Design decisions worth knowing

* **Two-step donations.** A donation counts toward a campaign only after an admin confirms it — this models bank-transfer / cash verification.
* **Derived values are computed.** `remaining_amount` and `progress_percent` are not columns, so they cannot go out of sync.
* **Campaigns with donations cannot be deleted** (409) so history is preserved; admins close them instead.
* **Closed campaigns** disappear from the public list but stay reachable by id; they reject new donations but their existing PENDING donations can still be confirmed.
