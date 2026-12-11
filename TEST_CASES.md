# Test Cases — Backend CRUD & Business Logic

Run with `python -m pytest -v` — **Result: 30 / 30 passed**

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
