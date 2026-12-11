"""
Unit tests for the backend (Stage 3: Test Cases / Unit Testing)
Run:  python -m pytest -v
Each test uses a fresh in-memory database.
"""
import os
import sys

import pytest
from sqlalchemy.exc import IntegrityError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from models import Campaign, Donation, User, db  # noqa: E402


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def admin(app):
    client = app.test_client()
    client.post("/auth/login", json={"email": "admin@ataa.com", "password": "admin123"})
    return client


def make_donor(app, email="ahmad@test.com"):
    client = app.test_client()
    client.post("/auth/register", json={"full_name": "Ahmad Ali", "email": email,
                                        "password": "123456"})
    client.post("/auth/login", json={"email": email, "password": "123456"})
    return client


@pytest.fixture
def donor(app):
    return make_donor(app)


@pytest.fixture
def campaign_id(admin):
    res = admin.post("/admin/campaigns", json={"title": "Food baskets", "category": "Food",
                                                "target_amount": 1000,
                                                "description": "Monthly food"})
    return res.get_json()["campaign"]["campaign_id"]


# ===================== FR-1: Authentication & Roles =====================

def test_tc01_register_success(app):
    res = app.test_client().post("/auth/register", json={
        "full_name": "Sara", "email": "sara@test.com", "password": "123456"})
    assert res.status_code == 201
    assert res.get_json()["user"]["role"] == "DONOR"


def test_tc02_register_duplicate_email(app, donor):
    res = app.test_client().post("/auth/register", json={
        "full_name": "Other", "email": "ahmad@test.com", "password": "123456"})
    assert res.status_code == 409


def test_tc03_register_missing_fields(app):
    res = app.test_client().post("/auth/register", json={"email": "x@test.com"})
    assert res.status_code == 400


def test_tc04_login_wrong_password(app, donor):
    res = app.test_client().post("/auth/login", json={"email": "ahmad@test.com",
                                                      "password": "wrong"})
    assert res.status_code == 401


def test_tc05_password_is_hashed_and_salted(app):
    client = app.test_client()
    client.post("/auth/register", json={"full_name": "A", "email": "a@t.com", "password": "same123"})
    client.post("/auth/register", json={"full_name": "B", "email": "b@t.com", "password": "same123"})
    with app.app_context():
        a = User.query.filter_by(email="a@t.com").first()
        b = User.query.filter_by(email="b@t.com").first()
        assert a.password_hash != "same123"           # NFR-3.1: not plain text
        assert a.password_hash != b.password_hash      # NFR-3.1: salted


def test_tc06_donor_blocked_from_admin(donor):
    res = donor.post("/admin/campaigns", json={"title": "X", "category": "Food",
                                               "target_amount": 5})
    assert res.status_code == 403                      # NFR-3.2


def test_tc07_not_logged_in(app, campaign_id):
    res = app.test_client().post(f"/campaigns/{campaign_id}/donate", json={"amount": 10})
    assert res.status_code == 401


# ===================== FR-2: Browse & Search =====================

def test_tc08_browse_and_remaining_amount(donor, campaign_id):
    data = donor.get("/campaigns").get_json()
    assert len(data) == 1
    assert data[0]["remaining_amount"] == 1000


def test_tc09_search_by_title(admin, donor, campaign_id):
    admin.post("/admin/campaigns", json={"title": "School bags", "category": "Education",
                                         "target_amount": 500})
    data = donor.get("/campaigns?q=School").get_json()
    assert [c["title"] for c in data] == ["School bags"]


def test_tc10_filter_by_category(admin, donor, campaign_id):
    admin.post("/admin/campaigns", json={"title": "Medicine", "category": "Medical",
                                         "target_amount": 500})
    data = donor.get("/campaigns?category=Medical").get_json()
    assert [c["title"] for c in data] == ["Medicine"]


def test_tc11_sql_injection_in_search(donor, campaign_id):
    res = donor.get("/campaigns?q=' OR '1'='1")
    assert res.status_code == 200
    assert res.get_json() == []                        # NFR-3.4


def test_tc12_campaign_not_found(donor):
    assert donor.get("/campaigns/999").status_code == 404


# ===================== FR-3: Create Donation =====================

def test_tc13_donate_is_pending(app, donor, campaign_id):
    res = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 150, "note": "For my father"})
    assert res.status_code == 201
    assert res.get_json()["donation"]["status"] == "PENDING"
    with app.app_context():
        assert db.session.get(Campaign, campaign_id).collected_amount == 0   # not added yet


def test_tc14_donate_negative_amount(donor, campaign_id):
    res = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": -5})
    assert res.status_code == 400


def test_tc15_donate_to_closed_campaign(admin, donor, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"status": "CLOSED"})
    res = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 50})
    assert res.status_code == 409


def test_tc16_my_donations(donor, campaign_id):
    donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 100})
    donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 50})
    data = donor.get("/donations/mine").get_json()
    assert data["total_count"] == 2
    assert data["pending_count"] == 2


# ===================== FR-4: Modify / Confirm =====================

def test_tc17_edit_my_pending_donation(donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 100}).get_json()["donation"]["donation_id"]
    res = donor.put(f"/donations/{did}", json={"amount": 200})
    assert res.status_code == 200
    assert res.get_json()["donation"]["amount"] == 200


def test_tc18_cancel_my_pending_donation(donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 100}).get_json()["donation"]["donation_id"]
    res = donor.put(f"/donations/{did}", json={"status": "CANCELLED"})
    assert res.get_json()["donation"]["status"] == "CANCELLED"


def test_tc19_cannot_edit_other_donor_donation(app, donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 100}).get_json()["donation"]["donation_id"]
    other = make_donor(app, "other@test.com")
    res = other.put(f"/donations/{did}", json={"amount": 1})
    assert res.status_code == 403                      # NFR-3.3
    with app.app_context():
        assert db.session.get(Donation, did).amount == 100   # zero changes


def test_tc20_admin_confirm_adds_to_collected(app, admin, donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 150}).get_json()["donation"]["donation_id"]
    res = admin.post(f"/admin/donations/{did}/confirm")
    assert res.status_code == 200
    camp = res.get_json()["campaign"]
    assert camp["collected_amount"] == 150
    assert camp["remaining_amount"] == 850


def test_tc21_confirm_twice_is_rejected(admin, donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 150}).get_json()["donation"]["donation_id"]
    admin.post(f"/admin/donations/{did}/confirm")
    res = admin.post(f"/admin/donations/{did}/confirm")
    assert res.status_code == 409                      # NFR-4.3
    data = admin.get(f"/campaigns/{campaign_id}").get_json()
    assert data["collected_amount"] == 150             # added once only


def test_tc22_cannot_edit_confirmed_donation(admin, donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 150}).get_json()["donation"]["donation_id"]
    admin.post(f"/admin/donations/{did}/confirm")
    res = donor.put(f"/donations/{did}", json={"amount": 1})
    assert res.status_code == 409


def test_tc23_admin_list_pending(admin, donor, campaign_id):
    donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 10})
    data = admin.get("/admin/donations?status=PENDING").get_json()
    assert len(data) == 1


# ===================== FR-5: Manage & Reports =====================

def test_tc24_admin_update_campaign(admin, campaign_id):
    res = admin.put(f"/admin/campaigns/{campaign_id}", json={"title": "New title", "target_amount": 2000})
    assert res.get_json()["campaign"]["title"] == "New title"


def test_tc25_create_campaign_invalid_target(admin):
    res = admin.post("/admin/campaigns", json={"title": "X", "category": "Food", "target_amount": 0})
    assert res.status_code == 400


def test_tc26_delete_empty_campaign(admin, campaign_id):
    assert admin.delete(f"/admin/campaigns/{campaign_id}").status_code == 200
    assert admin.get(f"/campaigns/{campaign_id}").status_code == 404


def test_tc27_cannot_delete_campaign_with_donations(admin, donor, campaign_id):
    donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 10})
    assert admin.delete(f"/admin/campaigns/{campaign_id}").status_code == 409


def test_tc28_summary_report(admin, donor, campaign_id):
    did = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 250}).get_json()["donation"]["donation_id"]
    donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 30})
    admin.post(f"/admin/donations/{did}/confirm")
    data = admin.get("/admin/reports/summary").get_json()
    assert data["total_target"] == 1000
    assert data["total_collected"] == 250
    assert data["total_remaining"] == 750
    assert data["pending_donations_count"] == 1


# ===================== NFR-4: Database integrity =====================

def test_tc29_database_rejects_negative_amount(app, donor, campaign_id):
    with app.app_context():
        db.session.add(Donation(donor_id=2, campaign_id=campaign_id, amount=-10))
        with pytest.raises(IntegrityError):            # NFR-4.2 CHECK
            db.session.commit()
        db.session.rollback()


def test_tc30_database_rejects_missing_campaign(app, donor):
    with app.app_context():
        db.session.add(Donation(donor_id=2, campaign_id=999, amount=10))
        with pytest.raises(IntegrityError):            # NFR-4.2 FOREIGN KEY
            db.session.commit()
        db.session.rollback()
