# QA Report — Ataa Backend

| | |
|---|---|
| **Date** | 13 December 2026 |
| **Build under test** | `main` @ 2 commits (Flask 3 / Flask-SQLAlchemy / SQLite, Python 3.12) |
| **Scope** | All 16 endpoints, 3 database tables, requirements FR-1…FR-5 and NFR-3, NFR-4 |
| **Method** | Automated tests (pytest), exploratory probing of invalid inputs, code review, impact verification of each defect |
| **Verdict** | **Functionally complete and correct on valid input. Not ready for production** until the 3 High defects are fixed. Fine for a course demo / local use. |

## 1. Summary

| Metric | Result |
|--------|--------|
| Automated tests | **146 pass**, 20 expected-failures (open defects), 0 unexpected failures |
| Original suite | 30 (TC-01…TC-30) |
| Added in this QA pass | 80 edge-case/security tests (TC-31…TC-110, 108 executions with parametrisation), 8 workflow tests, 20 defect tests |
| Code coverage of application code | **100 %** of `auth.py`, `campaigns.py`, `donations.py`, `models.py`; 97 % of `app.py` (only the `__main__` launcher line) — was 87–94 % |
| Requirements coverage | FR-1…FR-5, NFR-3.1–3.4, NFR-4.1–4.3 all covered (see traceability in [TEST_PLAN.md](TEST_PLAN.md)) |
| Defects found | **11** — 3 High, 6 Medium, 2 Low |
| Design observations | 5 (not defects; decisions the team should confirm) |

**What works well:** every business rule in the README holds — donations start PENDING; confirm is atomic and idempotent (second confirm → 409); ownership and role checks are enforced on every route; SQL injection attempts return nothing; passwords are salted hashes and never returned; the database independently rejects bad data via CHECK/FOREIGN KEY constraints; no user enumeration on login.

## 2. Defects

Severity: **High** = security hole or data/availability damage reachable by normal users · **Medium** = unhandled error or wrong result on bad input · **Low** = weak validation / hardening.
Every defect has an automated test in `tests/test_defects.py` (strict xfail — it will start "failing loudly" the moment the bug is fixed, telling you to remove the marker).

| ID | Sev | Title | Area |
|----|-----|-------|------|
| DEF-03 | **High** | `"inf"` accepted as donation amount; once confirmed it breaks every campaign endpoint | donations |
| DEF-09 | **High** | Public default `SECRET_KEY` lets anyone forge an admin session | app/security |
| DEF-10 | **High** | Seeded admin `admin@ataa.com` / `admin123` is published in the README and cannot be changed | app/security |
| DEF-01 | Medium | Amount such as `0.001` passes validation, rounds to `0.00`, DB rejects it → HTTP 500 | donations |
| DEF-02 | Medium | Amount `"nan"` passes validation → HTTP 500 | donations |
| DEF-04 | Medium | Campaign `target_amount` `"inf"` accepted, `"nan"` → HTTP 500 | campaigns |
| DEF-05 | Medium | Non-string JSON values (`{"full_name": 123}`, `{"note": 5}`, `{"title": 5}`) → HTTP 500 | all POST/PUT |
| DEF-06 | Medium | JSON body that is a list/number instead of an object → HTTP 500 | all POST/PUT |
| DEF-08 | Medium | Money kept as binary floats (0.1 ×3 → `0.30000000000000004`); target not rounded to cents | models |
| DEF-11 | Low | No rate limiting on `/auth/login` (brute force) | auth |
| DEF-07 | Low | Email check is only `"@" in email` (`a@`, `@b`, `a b@c.com` accepted) | auth |

### DEF-03 — infinite amount poisons the system (High)
**Steps:** donor `POST /campaigns/1/donate {"amount": "inf"}` → `201`. Admin confirms it → `500`, but the commit has already happened: `collected_amount` is now `inf`.
**Impact (verified):** afterwards `GET /campaigns`, `GET /campaigns/1` and `/admin/reports/summary` all return `500` for **everybody** — `progress_percent` does `round(inf)` which raises. Responses before that contain `Infinity`, which is not valid JSON, so frontends also break. One malicious or careless donor can take the public site down.
**Cause:** `read_amount` checks only `amount <= 0`; `float("inf") <= 0` is false, and `nan` also slips through every comparison.
**Fix:** reject non-finite numbers in both `read_amount` and `read_campaign_fields`:
```python
import math
if not math.isfinite(amount) or amount <= 0: ...
```
Also cap the maximum (the columns are `NUMERIC(10,2)`, i.e. < 100 000 000, but SQLite does not enforce that).

### DEF-09 — forgeable sessions (High)
**Cause:** `app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")` — the fallback is in a public repo.
**Impact (verified):** with only the default key an attacker builds a cookie `{"user_id": 1}` offline; the server answers `/auth/me` with the ADMIN user. Any deployment that forgets the env var is fully compromised.
**Fix:** fail fast instead of falling back:
```python
key = os.environ.get("SECRET_KEY")
if not key and not (test_config or {}).get("TESTING"):
    raise RuntimeError("Set the SECRET_KEY environment variable")
```
Also set `SESSION_COOKIE_HTTPONLY=True` (Flask default), `SESSION_COOKIE_SAMESITE="Lax"` and `SESSION_COOKIE_SECURE=True` behind HTTPS.

### DEF-10 — well-known admin credentials (High)
**Cause:** `app.py` seeds `admin123` and the README prints it.
**Fix:** read the initial password from an env var (`ATAA_ADMIN_PASSWORD`) or generate a random one and print it once at first start; document how to rotate it. Consider adding `POST /auth/change-password`.

### DEF-01 / 02 / 04 — numeric validation holes (Medium)
`0.001` → 500 because `round(0.001, 2) == 0.0` violates `ck_donation_amount` *after* validation. **Fix:** validate the **rounded** value (`amount = round(float(v), 2); if amount <= 0`). Together with the `isfinite` check from DEF-03 this closes DEF-01/02/04. Apply the same rounding to `target_amount` (DEF-08b).

### DEF-05 / 06 — wrong JSON types → 500 (Medium)
`(data.get("full_name") or "").strip()` raises `AttributeError` when the value is a number/list; `data.get` raises when the body is a list.
**Fix:** one helper used everywhere:
```python
def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}

def text(data, key):
    v = data.get(key)
    return v.strip() if isinstance(v, str) else ""
```
Optionally register a global `@app.errorhandler(Exception)` that returns `{"error": "Internal server error"}` as JSON (right now Flask returns an HTML 500 page, which is inconsistent with the documented error format).

### DEF-08 — floating-point money (Medium)
`Numeric(10, 2, asdecimal=False)` returns Python floats, so sums drift (`0.1+0.1+0.1`). Totals shown to donors/admins can be off by fractions of a cent, and `==` comparisons are unsafe. **Fix:** use `asdecimal=True` (`Decimal`) and serialise as string or via `float(round(x, 2))` at the edge; or store integer cents/fils.

### DEF-11 — no login throttling (Low)
50 consecutive wrong passwords are all processed at full speed. **Fix:** `Flask-Limiter` (e.g. `5/minute` on `/auth/login`).

### DEF-07 — weak email validation (Low)
**Fix:** a simple regex `^[^@\s]+@[^@\s]+\.[^@\s]+$` or the `email-validator` package.

### Other hardening items (no automated test)
* `app.py` ends with `create_app().run(debug=True)`. Debug mode exposes the Werkzeug interactive debugger (remote code execution if reachable). Use `debug=os.environ.get("FLASK_DEBUG") == "1"` and a real WSGI server (gunicorn/waitress) in production.
* The database file `ataa.db` is created in Flask's `instance/` folder by default and `*.db` was not in `.gitignore` — fixed in this change set.
* There is no CORS configuration; a browser frontend on another origin will need `flask-cors`.
* Cookie sessions without CSRF tokens: acceptable while the API only accepts `application/json` (browsers cannot send that cross-site without a CORS preflight), but revisit if CORS is opened up.

## 3. Design observations (confirm with the team)

| ID | Observation | Current behaviour | Suggested decision |
|----|-------------|-------------------|--------------------|
| OBS-01 | Closing a campaign leaves its PENDING donations open | Admin can still confirm them (test `wf05`) | Probably fine (money already transferred); document, or auto-flag them |
| OBS-02 | Lowering `target_amount` below `collected_amount` | Allowed; `remaining` shows 0, `progress_percent` > 100 | Allow, or reject with 409 |
| OBS-03 | Over-funding | Confirm is accepted past the target; progress can read 150 % | Intended? Cap or auto-close at 100 % |
| OBS-04 | `GET /admin/donations?status=BOGUS` | Returns `[]` with 200 | Return 400 for unknown status |
| OBS-05 | Search `q=%` or `q=_` | LIKE wildcards are not escaped, so `%` matches everything | Escape `%`/`_` (cosmetic, not a security issue) |

## 4. Non-functional notes

* **Performance:** the suite takes ~60 s almost entirely because each registration/login computes a scrypt password hash (a security feature, ~0.15 s each). Endpoint logic itself is trivial. List endpoints (`/campaigns`, `/admin/donations`, `/donations/mine`) have **no pagination**; add `limit/offset` before the data grows.
* **Concurrency:** confirm checks `status == PENDING` then updates; SQLite serialises writers so double-confirm is safe in a single-process deployment (tested sequentially). With PostgreSQL or several workers, use `SELECT … FOR UPDATE` or a conditional `UPDATE … WHERE status='PENDING'` and check the row count.
* **Compatibility:** CI runs Python 3.10–3.12.

## 5. Recommended fix order

1. DEF-09, DEF-10 (config + seed — a few lines each)
2. DEF-03 + DEF-01/02/04 (one shared `parse_money()` helper)
3. DEF-05/06 (one `json_body()`/`text()` helper + JSON 500 handler)
4. DEF-08 (Decimal money), DEF-11, DEF-07
5. Remove the matching `xfail` markers; the CI gate then protects the fixes.

## 6. Reproducing this report

```bash
pip install -r requirements-dev.txt
python -m pytest -v --cov                 # whole suite
python -m pytest -m defect -rx            # only the open defects
python -m pytest -m "not defect"          # everything that must stay green
```
