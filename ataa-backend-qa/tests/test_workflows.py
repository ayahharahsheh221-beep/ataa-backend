"""End-to-end user journeys that chain several endpoints (acceptance-level tests)."""
import pytest

from models import Donation, db
from tests.conftest import donate, login, make_admin, make_campaign, make_donor

pytestmark = pytest.mark.workflow


def test_wf01_full_donation_lifecycle(app):
    """UC-01 -> UC-10: register, browse, donate, admin confirms, report reflects it."""
    admin = make_admin(app)
    cid = make_campaign(admin, title="Winter blankets", category="Relief", target_amount=500)

    visitor = app.test_client()
    assert visitor.post("/auth/register", json={
        "full_name": "Lina", "email": "lina@test.com", "password": "secret1"}).status_code == 201
    assert login(visitor, "lina@test.com", "secret1").status_code == 200

    assert [c["campaign_id"] for c in visitor.get("/campaigns?q=blanket").get_json()] == [cid]

    did = donate(visitor, cid, 125, note="For my mother")
    assert visitor.get("/donations/mine").get_json()["pending_count"] == 1
    assert visitor.get(f"/campaigns/{cid}").get_json()["collected_amount"] == 0

    assert len(admin.get("/admin/donations?status=PENDING").get_json()) == 1
    assert admin.post(f"/admin/donations/{did}/confirm").status_code == 200

    mine = visitor.get("/donations/mine").get_json()
    assert mine["total_confirmed"] == 125 and mine["pending_count"] == 0
    camp = visitor.get(f"/campaigns/{cid}").get_json()
    assert (camp["collected_amount"], camp["remaining_amount"], camp["progress_percent"]) == (125, 375, 25)
    report = admin.get("/admin/reports/summary").get_json()
    assert report["total_collected"] == 125 and report["pending_donations_count"] == 0


def test_wf02_donor_changes_mind_before_confirmation(app):
    admin, donor = make_admin(app), make_donor(app)
    cid = make_campaign(admin)
    did = donate(donor, cid, 100)
    donor.put(f"/donations/{did}", json={"amount": 80, "note": "smaller"})
    donor.put(f"/donations/{did}", json={"status": "CANCELLED"})
    assert admin.post(f"/admin/donations/{did}/confirm").status_code == 409
    assert admin.get("/admin/reports/summary").get_json()["total_collected"] == 0
    assert donor.get("/donations/mine").get_json()["total_confirmed"] == 0


def test_wf03_amount_edited_before_confirm_is_the_amount_collected(app):
    admin, donor = make_admin(app), make_donor(app)
    cid = make_campaign(admin)
    did = donate(donor, cid, 100)
    donor.put(f"/donations/{did}", json={"amount": 60})
    admin.post(f"/admin/donations/{did}/confirm")
    assert admin.get(f"/campaigns/{cid}").get_json()["collected_amount"] == 60


def test_wf04_campaign_is_closed_after_being_funded(app):
    admin, donor = make_admin(app), make_donor(app)
    cid = make_campaign(admin, target_amount=100)
    admin.post(f"/admin/donations/{donate(donor, cid, 100)}/confirm")
    admin.put(f"/admin/campaigns/{cid}", json={"status": "CLOSED"})
    assert app.test_client().get("/campaigns").get_json() == []
    assert donor.post(f"/campaigns/{cid}/donate", json={"amount": 5}).status_code == 409
    assert admin.delete(f"/admin/campaigns/{cid}").status_code == 409


def test_wf05_pending_donation_survives_campaign_closing(app):
    """Documented behaviour: closing a campaign does not cancel its PENDING donations,
    and the admin can still confirm them. See QA_REPORT OBS-01."""
    admin, donor = make_admin(app), make_donor(app)
    cid = make_campaign(admin)
    did = donate(donor, cid, 40)
    admin.put(f"/admin/campaigns/{cid}", json={"status": "CLOSED"})
    assert admin.post(f"/admin/donations/{did}/confirm").status_code == 200


def test_wf06_two_donors_are_isolated_from_each_other(app):
    admin = make_admin(app)
    cid = make_campaign(admin)
    a, b = make_donor(app, "a@test.com", "A"), make_donor(app, "b@test.com", "B")
    da, db_ = donate(a, cid, 10), donate(b, cid, 20)
    assert a.put(f"/donations/{db_}", json={"amount": 1}).status_code == 403
    assert b.put(f"/donations/{da}", json={"status": "CANCELLED"}).status_code == 403
    for d in (da, db_):
        admin.post(f"/admin/donations/{d}/confirm")
    assert admin.get(f"/campaigns/{cid}").get_json()["collected_amount"] == 30
    assert a.get("/donations/mine").get_json()["total_confirmed"] == 10
    assert b.get("/donations/mine").get_json()["total_confirmed"] == 20


def test_wf07_confirm_is_atomic_when_commit_fails(app, monkeypatch):
    """NFR-4.1: if saving fails, neither the status nor the money may change."""
    admin, donor = make_admin(app), make_donor(app)
    cid = make_campaign(admin)
    did = donate(donor, cid, 100)

    def boom():
        raise RuntimeError("disk full")

    with monkeypatch.context() as m:
        m.setattr("sqlalchemy.orm.Session.commit", lambda self: boom())
        res = admin.post(f"/admin/donations/{did}/confirm")
    assert res.status_code == 500
    assert "Nothing was changed" in res.get_json()["error"]

    assert admin.get(f"/campaigns/{cid}").get_json()["collected_amount"] == 0
    with app.app_context():
        assert db.session.get(Donation, did).status == "PENDING"


def test_wf08_money_conservation_across_many_donations(app):
    """Sum of CONFIRMED donations must equal sum of collected_amount."""
    admin = make_admin(app)
    cids = [make_campaign(admin, title=f"C{i}", target_amount=10_000) for i in range(3)]
    donors = [make_donor(app, f"d{i}@test.com", f"D{i}") for i in range(3)]
    ids = [donate(d, c, 10 * (i + 1) + j)
           for i, d in enumerate(donors) for j, c in enumerate(cids)]
    for n, did in enumerate(ids):
        if n % 3 != 0:                       # leave a third PENDING
            admin.post(f"/admin/donations/{did}/confirm")
    with app.app_context():
        confirmed = sum(d.amount for d in Donation.query.filter_by(status="CONFIRMED"))
    report = admin.get("/admin/reports/summary").get_json()
    assert report["total_collected"] == pytest.approx(confirmed)
    assert report["pending_donations_count"] == 3
