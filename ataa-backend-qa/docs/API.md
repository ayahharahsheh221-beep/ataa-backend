# Ataa Backend — API Reference

Base URL (development): `http://127.0.0.1:5000`
Format: JSON requests and responses (`Content-Type: application/json`).

## Conventions

**Authentication.** Cookie-based session. `POST /auth/login` sets a signed session cookie; send it on later requests (browsers and `curl -c/-b` do this automatically). There are two roles: `DONOR` (default for every registered account) and `ADMIN` (seeded by the system only).

**Errors.** Every error body has the same shape: `{"error": "<human readable message>"}`.

| Code | Meaning | Typical cause |
|------|---------|---------------|
| 200 | OK | Successful read / update / delete |
| 201 | Created | Resource created |
| 400 | Bad input | Missing/invalid field |
| 401 | Not logged in | No valid session (also: wrong email or password) |
| 403 | Not allowed | Logged in but wrong role, or someone else's resource |
| 404 | Not found | Unknown id / route |
| 405 | Method not allowed | Wrong HTTP verb |
| 409 | Conflict | Duplicate email, closed campaign, wrong donation state, campaign has donations |
| 500 | Server error | Unexpected failure. Confirm rolls back on error. Some invalid inputs currently reach this — see [QA report](QA_REPORT.md) DEF-01…06 |

**Money.** Amounts are JSON numbers (numeric strings such as `"25.5"` are also accepted). Donation amounts are rounded to 2 decimals. `remaining_amount` and `progress_percent` are calculated on read, never stored.

**Status values.** Campaign: `ACTIVE`, `CLOSED`. Donation: `PENDING` → `CONFIRMED` or `CANCELLED` (both final).

---

## Objects

### User
```json
{"user_id": 2, "full_name": "Ahmad Ali", "email": "ahmad@test.com",
 "role": "DONOR", "created_at": "2026-12-13T14:15:38.100000"}
```
`password_hash` is never returned.

### Campaign
```json
{"campaign_id": 1, "created_by": 1, "title": "Food baskets", "description": "Monthly food",
 "category": "Food", "target_amount": 1000.0, "collected_amount": 250.0,
 "remaining_amount": 750.0, "progress_percent": 25, "status": "ACTIVE",
 "created_at": "2026-12-13T14:15:38.100000"}
```
`remaining_amount = max(target − collected, 0)`; `progress_percent` is rounded and can exceed 100 if over-funded.

### Donation
```json
{"donation_id": 7, "donor_id": 2, "donor_name": "Ahmad Ali", "campaign_id": 1,
 "campaign_title": "Food baskets", "campaign_category": "Food", "amount": 150.0,
 "status": "PENDING", "note": "For my father",
 "created_at": "...", "updated_at": "..."}
```

---

## Authentication (FR-1)

### `POST /auth/register` — public
| Field | Type | Rules |
|-------|------|-------|
| `full_name` | string | required |
| `email` | string | required, must contain `@`; trimmed and lower-cased; unique |
| `password` | string | required, ≥ 6 characters; stored as a salted hash |

`201` → `{"message": "Account created", "user": {…}}` (role is always `DONOR`; a `role` field in the body is ignored)
`400` missing/invalid field · `409` email already registered

### `POST /auth/login` — public
Body: `{"email": "...", "password": "..."}` (email is case-insensitive)
`200` → `{"message": "Logged in", "user": {…}}` and sets the session cookie
`401` wrong email **or** password (same message for both, to prevent account enumeration)

### `POST /auth/logout` — public
`200` → `{"message": "Logged out"}`. Safe to call without a session.

### `GET /auth/me` — logged in
`200` → the current User object · `401` not logged in

---

## Campaigns (FR-2, FR-5)

### `GET /campaigns` — public
Lists **ACTIVE** campaigns, newest first.
Query parameters: `q` — case-insensitive substring match on title or description; `category` — exact match. They combine with AND.
`200` → array of Campaign (empty array when nothing matches)

### `GET /campaigns/<id>` — public
`200` → Campaign (also returned for CLOSED campaigns) · `404`

### `GET /admin/campaigns` — admin
All campaigns including CLOSED, newest first. `200` → array.

### `POST /admin/campaigns` — admin
| Field | Type | Rules |
|-------|------|-------|
| `title` | string | required, truncated to 150 chars |
| `category` | string | required, truncated to 50 chars |
| `target_amount` | number | required, > 0 |
| `description` | string | optional |

New campaigns are `ACTIVE` with `collected_amount = 0`; `collected_amount`/`status` in the body are ignored on create.
`201` → `{"message": "Campaign created", "campaign": {…}}` · `400`

### `PUT /admin/campaigns/<id>` — admin
Partial update: send only the fields to change (`title`, `category`, `target_amount`, `description`, `status`). `status` must be `ACTIVE` or `CLOSED` (case-insensitive) — use it to close or reopen. `collected_amount` cannot be set.
`200` → `{"message": "Campaign updated", "campaign": {…}}` · `400` · `404`

### `DELETE /admin/campaigns/<id>` — admin
`200` → `{"message": "Campaign deleted"}` · `404` · `409` if the campaign has **any** donation (including cancelled) — close it instead.

### `GET /admin/reports/summary` — admin
```json
{"total_target": 1400.0, "total_collected": 250.0, "total_remaining": 1150.0,
 "pending_donations_count": 3, "overall_progress_percent": 18, "campaigns": [ …Campaign… ]}
```
Covers all campaigns, ACTIVE and CLOSED.

---

## Donations (FR-3, FR-4)

### `POST /campaigns/<id>/donate` — donor
| Field | Type | Rules |
|-------|------|-------|
| `amount` | number | required, > 0, rounded to 2 decimals |
| `note` | string | optional, trimmed, max 255 chars, blank → `null` |

The donation starts as `PENDING`; the campaign's `collected_amount` does **not** change until an admin confirms.
`201` → `{"message": "Donation submitted and waiting for confirmation", "donation": {…}}`
`400` bad amount · `401` · `403` admins cannot donate · `404` · `409` campaign closed

### `GET /donations/mine` — logged in
```json
{"total_confirmed": 100.0, "pending_count": 1, "total_count": 2, "donations": [ …Donation, newest first… ]}
```
Only the caller's own donations. `total_confirmed` sums CONFIRMED only.

### `PUT /donations/<id>` — donor (own PENDING donation only)
Any of: `amount` (> 0), `note`, `status` (only the value `CANCELLED` is allowed, case-insensitive).
`200` → `{"message": "Donation updated", "donation": {…}}`
`400` invalid value / status other than CANCELLED · `401` · `403` not your donation · `404` · `409` donation is not PENDING

### `GET /admin/donations?status=` — admin
Optional `status` filter (case-insensitive: `PENDING`, `CONFIRMED`, `CANCELLED`). An unknown status returns an empty list. Newest first.

### `POST /admin/donations/<id>/confirm` — admin
Atomically sets the donation to `CONFIRMED` **and** adds its amount to the campaign's `collected_amount` — both or neither.
`200` → `{"message": "Donation confirmed", "donation": {…}, "campaign": {…}}`
`404` · `409` donation is not PENDING (prevents double-counting) · `500` + rollback if saving fails

---

## Quick start with curl

```bash
# log in as the seeded admin (stores the session cookie in admin.txt)
curl -c admin.txt -H "Content-Type: application/json" \
     -d '{"email":"admin@ataa.com","password":"admin123"}' http://127.0.0.1:5000/auth/login

# create a campaign
curl -b admin.txt -H "Content-Type: application/json" \
     -d '{"title":"Food baskets","category":"Food","target_amount":1000}' \
     http://127.0.0.1:5000/admin/campaigns

# register + log in as a donor, then donate
curl -H "Content-Type: application/json" \
     -d '{"full_name":"Ahmad Ali","email":"ahmad@test.com","password":"123456"}' \
     http://127.0.0.1:5000/auth/register
curl -c donor.txt -H "Content-Type: application/json" \
     -d '{"email":"ahmad@test.com","password":"123456"}' http://127.0.0.1:5000/auth/login
curl -b donor.txt -H "Content-Type: application/json" \
     -d '{"amount":150,"note":"For my father"}' http://127.0.0.1:5000/campaigns/1/donate

# admin confirms the donation
curl -b admin.txt -X POST http://127.0.0.1:5000/admin/donations/1/confirm
```

## Permission matrix

| Endpoint group | Anonymous | Donor | Admin |
|----------------|:---------:|:-----:|:-----:|
| register, login, logout, `GET /campaigns[/id]` | ✅ | ✅ | ✅ |
| `GET /auth/me`, `GET /donations/mine` | 401 | ✅ | ✅ |
| `POST /campaigns/<id>/donate` | 401 | ✅ | 403 |
| `PUT /donations/<id>` | 401 | ✅ own only | 403 (not owner) |
| `/admin/*` | 401 | 403 | ✅ |
