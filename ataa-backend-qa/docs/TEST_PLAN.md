# Test Plan — Ataa Backend

## 1. Objectives
Show that the backend implements requirements FR-1…FR-5, NFR-3 and NFR-4 correctly, rejects invalid input safely, and keeps donation money consistent.

## 2. Scope
| In scope | Out of scope |
|----------|--------------|
| All REST endpoints (Tier 2), validation, RBAC, business rules | Frontend / UI (Tier 1) |
| Database constraints (Tier 3) | Real payment gateway (donations are confirmed manually by an admin) |
| Security basics: auth, authorisation, injection, password storage | Penetration testing, load testing |

## 3. Approach and test levels

| Level | File | Count | What it checks |
|-------|------|------:|----------------|
| Unit / API (original) | `tests/test_api.py` | 30 | Happy paths and main failures, TC-01…30 |
| Edge, validation, security, data layer | `tests/test_edge_cases.py` | 108 | Boundaries, bad types, role matrix, DB constraints, TC-31…110 |
| Workflow / acceptance | `tests/test_workflows.py` | 8 | Multi-step journeys, atomicity, money conservation |
| Known defects | `tests/test_defects.py` | 20 | Correct behaviour for open bugs (strict xfail) |

Tests call the real Flask app through its test client against a fresh **in-memory SQLite** database per test, so they are isolated, fast to set up and need no external services. Shared fixtures are in `tests/conftest.py`.

Techniques used: equivalence partitioning and boundary values (amounts, password length), negative testing, state-transition testing (donation lifecycle), role/permission matrix testing, error guessing (NaN, huge/odd JSON types), fault injection (forcing a commit failure to prove atomic rollback).

## 4. Environment
Python 3.10+, `pip install -r requirements-dev.txt`. No network or external database.

## 5. Entry / exit criteria
* **Entry:** application starts, `pytest --collect-only` succeeds.
* **Exit:** 0 unexpected failures; coverage ≥ 95 % (enforced in CI); no open High defect for a production release (3 are open today — see [QA_REPORT.md](QA_REPORT.md)).

## 6. How to run
```bash
python -m pytest -v                       # all tests
python -m pytest --cov --cov-report=html  # coverage report in htmlcov/
python -m pytest -m security              # one category
python -m pytest -m "not defect"          # regression set that must always pass
python -m pytest -k tc20                  # one test case
```
Markers: `edge`, `workflow`, `security`, `defect` (declared in `pytest.ini`).

## 7. Requirements traceability

| Requirement | Description | Test cases |
|-------------|-------------|------------|
| FR-1 | Register, login, logout, roles | TC-01–04, 07, 31–45, 97–98, wf01 |
| FR-2 | Browse, search, filter, details | TC-08–12, 46–54 |
| FR-3 | Submit donation, my donations | TC-13–16, 55–67, wf01, wf06 |
| FR-4 | Edit/cancel own donation, admin confirm | TC-17–23, 68–80, wf02, wf03 |
| FR-5 | Admin campaign CRUD, summary report | TC-24–28, 81–96, wf04 |
| NFR-3.1 | Passwords hashed and salted | TC-05, 44, 101 |
| NFR-3.2 | Admin routes restricted | TC-06, 56, 97–99 |
| NFR-3.3 | Donor edits only own donations | TC-19, wf06 |
| NFR-3.4 | SQL injection resistance | TC-11, 100 |
| NFR-4.1 | Confirm is atomic | TC-20, wf07 |
| NFR-4.2 | DB integrity (CHECK / FK / UNIQUE) | TC-29, 30, 102–106 |
| NFR-4.3 | No double confirmation | TC-21, 77, 78 |

Full per-test table: [TEST_CASES.md](../TEST_CASES.md).

## 8. Results (13 Dec 2026)

```
146 passed, 20 xfailed (known defects), 0 failed
coverage: auth 100 %, campaigns 100 %, donations 100 %, models 100 %, app 97 %
```

## 9. Risks and mitigations
| Risk | Mitigation |
|------|------------|
| Float rounding in money maths | DEF-08; tests compare with exact values only where safe, `pytest.approx` in the money-conservation test |
| Slow suite from password hashing | Acceptable (~1 min); could lower hash cost in `TESTING` mode |
| xfail tests hide real bugs if ignored | `strict=True` + CI prints `-ra` summary; defects tracked in the QA report |

## 10. Maintenance guidelines
* Every new endpoint needs: a happy-path test, a validation test, an auth test (anonymous / donor / admin) and an entry in the traceability table.
* When fixing a defect, delete its `xfail` decorator (strict mode will force this) and move the test to `test_edge_cases.py` with the next TC number.
* Keep the existing numbering: `test_tcNN_…` for unit cases, `test_wfNN_…` for workflows, `test_defNN_…` for defects.
