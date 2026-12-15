"""Shared fixtures for the extended test suites (edge cases, workflows, defects)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from models import db  # noqa: E402


def _build_app(testing):
    app = create_app({"TESTING": testing,
                      "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    return app


@pytest.fixture
def app():
    """Fresh in-memory database. TESTING=True: unhandled errors propagate."""
    app = _build_app(True)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def app_prod():
    """Like production: unhandled errors become HTTP 500 instead of raising.
    Used to observe what a real client would see."""
    app = _build_app(False)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


def login(client, email, password):
    return client.post("/auth/login", json={"email": email, "password": password})


def make_admin(app):
    client = app.test_client()
    login(client, "admin@ataa.com", "admin123")
    return client


def make_donor(app, email="ahmad@test.com", name="Ahmad Ali"):
    client = app.test_client()
    client.post("/auth/register", json={"full_name": name, "email": email,
                                        "password": "123456"})
    login(client, email, "123456")
    return client


def make_campaign(admin_client, **overrides):
    body = {"title": "Food baskets", "category": "Food", "target_amount": 1000,
            "description": "Monthly food"}
    body.update(overrides)
    res = admin_client.post("/admin/campaigns", json=body)
    return res.get_json()["campaign"]["campaign_id"]


def donate(donor_client, campaign_id, amount=100, **extra):
    res = donor_client.post(f"/campaigns/{campaign_id}/donate",
                            json={"amount": amount, **extra})
    return res.get_json()["donation"]["donation_id"]


@pytest.fixture
def admin(app):
    return make_admin(app)


@pytest.fixture
def donor(app):
    return make_donor(app)


@pytest.fixture
def campaign_id(admin):
    return make_campaign(admin)
