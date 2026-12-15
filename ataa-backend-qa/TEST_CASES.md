# Test Cases — Backend CRUD & Business Logic

Run with `python -m pytest -v` — **Result: 30 / 30 passed** (original suite, `tests/test_api.py`). The full suite now has 146 passing tests plus 20 tracked known defects — see the extended sections below and [docs/TEST_PLAN.md](docs/TEST_PLAN.md).

| TC | Requirement | Test | Input | Expected | Result |
|----|-------------|------|-------|----------|--------|
| TC-01 | FR-1 | Register a new donor | name, email, password | 201, role = DONOR | Pass |
| TC-02 | FR-1 | Register with a used email | existing email | 409 | Pass |
| TC-03 | FR-1 | Register with missing fields | email only | 400 | Pass |
| TC-04 | FR-1 | Login with wrong password | wrong password | 401 | Pass |
| TC-05 | NFR-3.1 | Password is hashed and salted | 2 users, same password | different hashes, not plain text | Pass |
| TC-06 | NFR-3.2 | Donor opens an admin endpoint | POST /admin/campaigns as donor | 403 | Pass |
| TC-07 | FR-1 | Donate without logging in | no session | 401 | Pass |
| TC-08 | FR-2 | Browse campaigns | GET /campaigns | list + remaining_amount | Pass |
| TC-09 | FR-2 | Search by title | q=School | only "School bags" | Pass |
| TC-10 | FR-2 | Filter by category | category=Medical | only Medical campaigns | Pass |
| TC-11 | NFR-3.4 | SQL injection in search | q=' OR '1'='1 | 200, empty list | Pass |
| TC-12 | FR-2 | Campaign that does not exist | id 999 | 404 | Pass |
| TC-13 | FR-3 | Submit a donation | amount 150 | 201, PENDING, collected not changed | Pass |
| TC-14 | FR-3 | Negative amount | amount -5 | 400 | Pass |
| TC-15 | FR-3 | Donate to a closed campaign | CLOSED campaign | 409 | Pass |
| TC-16 | FR-3 | View my donations | 2 donations | total 2, pending 2 | Pass |
| TC-17 | FR-4 | Edit my pending donation | amount 200 | 200, amount = 200 | Pass |
| TC-18 | FR-4 | Cancel my pending donation | status CANCELLED | status = CANCELLED | Pass |
| TC-19 | NFR-3.3 | Edit another donor's donation | other donor | 403, no change in DB | Pass |
| TC-20 | FR-4 | Admin confirms a donation | confirm 150 | collected 150, remaining 850 | Pass |
| TC-21 | NFR-4.3 | Confirm the same donation twice | confirm again | 409, money added once | Pass |
| TC-22 | FR-4 | Edit a confirmed donation | amount 1 | 409 | Pass |
| TC-23 | FR-4 | Admin lists pending donations | status=PENDING | 1 donation | Pass |
| TC-24 | FR-5 | Admin updates a campaign | new title + target | updated | Pass |
| TC-25 | FR-5 | Create campaign with target 0 | target_amount 0 | 400 | Pass |
| TC-26 | FR-5 | Delete a campaign with no donations | DELETE | 200, then 404 | Pass |
| TC-27 | FR-5 | Delete a campaign that has donations | DELETE | 409 | Pass |
| TC-28 | FR-5 | Summary report | 1 confirmed 250, 1 pending | target 1000, collected 250, remaining 750, pending 1 | Pass |
| TC-29 | NFR-4.2 | Database CHECK (amount > 0) | amount -10 directly in DB | IntegrityError | Pass |
| TC-30 | NFR-4.2 | Database FOREIGN KEY | campaign_id 999 | IntegrityError | Pass |

## Extended test cases (tests/test_edge_cases.py)

Added during the QA phase. Parametrised tests run several inputs under one TC number.

| TC | Requirement | Test | Result |
|----|-------------|------|--------|
| TC-31 | FR-1 | Register email without at sign | Pass |
| TC-32 | FR-1 | Register short password | Pass |
| TC-33 | FR-1 | Register password exactly 6 chars is accepted | Pass |
| TC-34 | FR-1 | Register cannot choose admin role | Pass |
| TC-35 | FR-1 | Register normalises email case and spaces | Pass |
| TC-36 | FR-1 | Login is case insensitive on email | Pass |
| TC-37 | FR-1 | Login unknown email same error as wrong password | Pass |
| TC-38 | FR-1 | Login empty body | Pass |
| TC-39 | FR-1 | Me returns current user without password hash | Pass |
| TC-40 | FR-1 | Me requires login | Pass |
| TC-41 | FR-1 | Logout ends session | Pass |
| TC-42 | FR-1 | Logout without session is harmless | Pass |
| TC-43 | FR-1 | New login replaces previous session | Pass |
| TC-44 | FR-1 | Register response never contains password hash | Pass |
| TC-45 | FR-1 | Stale session for deleted user is unauthenticated | Pass |
| TC-46 | FR-2 | Public list hides closed campaigns | Pass |
| TC-47 | FR-2 | Closed campaign still viewable by id | Pass |
| TC-48 | FR-2 | Search matches description | Pass |
| TC-49 | FR-2 | Search is case insensitive | Pass |
| TC-50 | FR-2 | Search and category combine | Pass |
| TC-51 | FR-2 | Search no match returns empty list | Pass |
| TC-52 | FR-2 | Newest campaign listed first | Pass |
| TC-53 | FR-2 | Campaign detail has derived fields | Pass |
| TC-54 | FR-2 | Non integer campaign id is 404 | Pass |
| TC-55 | FR-3 | Donate unknown campaign | Pass |
| TC-56 | FR-3 | Admin cannot donate | Pass |
| TC-57 | FR-3 | Donate rejects invalid amounts | Pass |
| TC-58 | FR-3 | Donate missing amount | Pass |
| TC-59 | FR-3 | Donate accepts numeric string | Pass |
| TC-60 | FR-3 | Donate rounds to two decimals | Pass |
| TC-61 | FR-3 | Note is trimmed and capped at 255 | Pass |
| TC-62 | FR-3 | Blank note is stored as null | Pass |
| TC-63 | FR-3 | Donation response includes campaign context | Pass |
| TC-64 | FR-3 | My donations only lists own | Pass |
| TC-65 | FR-3 | My donations total counts only confirmed | Pass |
| TC-66 | FR-3 | My donations empty | Pass |
| TC-67 | FR-3 | My donations requires login | Pass |
| TC-68 | FR-4 | Edit unknown donation | Pass |
| TC-69 | FR-4 | Edit note only | Pass |
| TC-70 | FR-4 | Cannot set status to confirmed | Pass |
| TC-71 | FR-4 | Cancel is case insensitive | Pass |
| TC-72 | FR-4 | Cancelled donation cannot be edited | Pass |
| TC-73 | FR-4 | Edit with invalid amount leaves donation unchanged | Pass |
| TC-74 | FR-4 | Edit requires login | Pass |
| TC-75 | FR-4 | Admin lists all donations and filters | Pass |
| TC-76 | FR-4 | Confirm unknown donation | Pass |
| TC-77 | FR-4 | Cannot confirm cancelled donation | Pass |
| TC-78 | FR-4 | Confirmations accumulate | Pass |
| TC-79 | FR-4 | Overfunded campaign remaining never negative | Pass |
| TC-80 | FR-4 | Confirm response returns updated campaign | Pass |
| TC-81 | FR-5 | Create campaign starts active with zero collected | Pass |
| TC-82 | FR-5 | Create campaign records creator | Pass |
| TC-83 | FR-5 | Create requires field | Pass |
| TC-84 | FR-5 | Create rejects bad target | Pass |
| TC-85 | FR-5 | Create cannot preset collected amount | Pass |
| TC-86 | FR-5 | Title is truncated to 150 | Pass |
| TC-87 | FR-5 | Partial update keeps other fields | Pass |
| TC-88 | FR-5 | Update rejects invalid fields | Pass |
| TC-89 | FR-5 | Update cannot overwrite collected amount | Pass |
| TC-90 | FR-5 | Close then reopen campaign | Pass |
| TC-91 | FR-5 | Update and delete unknown campaign | Pass |
| TC-92 | FR-5 | Admin list includes closed | Pass |
| TC-93 | FR-5 | Cancelled donation still blocks campaign delete | Pass |
| TC-94 | FR-5 | Summary report with no campaigns | Pass |
| TC-95 | FR-5 | Summary report includes closed campaigns | Pass |
| TC-96 | FR-5 | Summary overall progress percent | Pass |
| TC-97 | NFR-3 | Admin routes reject anonymous | Pass |
| TC-98 | NFR-3 | Admin routes reject donors | Pass |
| TC-99 | NFR-3 | Donor cannot confirm own donation | Pass |
| TC-100 | NFR-3 | Sql injection in login and category | Pass |
| TC-101 | NFR-3 | Stored hash is not the password | Pass |
| TC-102 | NFR-4.2 | Db rejects duplicate email | Pass |
| TC-103 | NFR-4.2 | Db rejects invalid role | Pass |
| TC-104 | NFR-4.2 | Db rejects invalid campaign | Pass |
| TC-105 | NFR-4.2 | Db rejects invalid donation status | Pass |
| TC-106 | NFR-4.2 | Db rejects donation for missing donor | Pass |
| TC-107 | System | Home route reports running | Pass |
| TC-108 | System | Exactly one seed admin exists | Pass |
| TC-109 | System | Unknown route is 404 | Pass |
| TC-110 | System | Wrong method is 405 | Pass |

## Workflow tests (tests/test_workflows.py)

| ID | Scenario | Result |
|----|----------|--------|
| WF-01 | Full donation lifecycle | Pass |
| WF-02 | Donor changes mind before confirmation | Pass |
| WF-03 | Amount edited before confirm is the amount collected | Pass |
| WF-04 | Campaign is closed after being funded | Pass |
| WF-05 | Pending donation survives campaign closing | Pass |
| WF-06 | Two donors are isolated from each other | Pass |
| WF-07 | Confirm is atomic when commit fails | Pass |
| WF-08 | Money conservation across many donations | Pass |

## Known-defect tests (tests/test_defects.py)

These assert the *correct* behaviour and are `xfail(strict=True)` until the defect is fixed. See [docs/QA_REPORT.md](docs/QA_REPORT.md).

| Defect | Test | Status |
|--------|------|--------|
| DEF-01 | tiny amount returns 400 | XFAIL (open) |
| DEF-02 | nan donation returns 400 | XFAIL (open) |
| DEF-03 | infinite donation returns 400 | XFAIL (open) |
| DEF-04 | non finite target returns 400 | XFAIL (open) |
| DEF-05 | wrong type in auth fields returns 4xx | XFAIL (open) |
| DEF-05 | wrong type in campaign or note returns 400 | XFAIL (open) |
| DEF-06 | non object json body returns 400 | XFAIL (open) |
| DEF-07 | malformed email rejected | XFAIL (open) |
| DEF-08 | collected amount is exact | XFAIL (open) |
| DEF-08 | target amount rounded to cents | XFAIL (open) |
| DEF-09 | secret key is not the public default | XFAIL (open) |
| DEF-10 | default admin password is not well known | XFAIL (open) |
| DEF-11 | login is rate limited | XFAIL (open) |
