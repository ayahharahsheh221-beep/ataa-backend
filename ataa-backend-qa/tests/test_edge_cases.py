"""Extended unit tests: validation, boundaries, negative paths and data-model rules.
Complements tests/test_api.py (TC-01..TC-30). IDs continue as TC-31...
"""
import pytest
from sqlalchemy.exc import IntegrityError

from models import Campaign, Donation, User, db
from tests.conftest import donate, login, make_admin, make_campaign, make_donor

pytestmark = pytest.mark.edge


# ============================ FR-1: Auth ============================

def test_tc31_register_email_without_at_sign(app):
    res = app.test_client().post("/auth/register", json={
        "full_name": "A", "email": "not-an-email", "password": "123456"})
    assert res.status_code == 400


def test_tc32_register_short_password(app):
    res = app.test_client().post("/auth/register", json={
        "full_name": "A", "email": "a@test.com", "password": "12345"})
    assert res.status_code == 400


def test_tc33_register_password_exactly_6_chars_is_accepted(app):
    res = app.test_client().post("/auth/register", json={
        "full_name": "A", "email": "a@test.com", "password": "123456"})
    assert res.status_code == 201


def test_tc34_register_cannot_choose_admin_role(app):
    """Mass-assignment guard: a 'role' field in the body must be ignored."""
    res = app.test_client().post("/auth/register", json={
        "full_name": "Evil", "email": "evil@test.com", "password": "123456",
        "role": "ADMIN"})
    assert res.status_code == 201
    assert res.get_json()["user"]["role"] == "DONOR"


def test_tc35_register_normalises_email_case_and_spaces(app):
    c = app.test_client()
    c.post("/auth/register", json={"full_name": "A", "email": "  Ahmad@Test.COM ",
                                   "password": "123456"})
    res = c.post("/auth/register", json={"full_name": "B", "email": "ahmad@test.com",
                                         "password": "123456"})
    assert res.status_code == 409


def test_tc36_login_is_case_insensitive_on_email(app, donor):
    res = login(app.test_client(), "AHMAD@TEST.COM", "123456")
    assert res.status_code == 200


def test_tc37_login_unknown_email_same_error_as_wrong_password(app, donor):
    """No user enumeration: both failures must look identical."""
    c = app.test_client()
    unknown = login(c, "nobody@test.com", "123456")
    wrong = login(c, "ahmad@test.com", "wrong-password")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.get_json() == wrong.get_json()


def test_tc38_login_empty_body(app):
    res = app.test_client().post("/auth/login", json={})
    assert res.status_code == 401


def test_tc39_me_returns_current_user_without_password_hash(app, donor):
    res = donor.get("/auth/me")
    assert res.status_code == 200
    body = res.get_json()
    assert body["email"] == "ahmad@test.com"
    assert "password_hash" not in body and "password" not in body


def test_tc40_me_requires_login(app):
    assert app.test_client().get("/auth/me").status_code == 401


def test_tc41_logout_ends_session(app, donor):
    assert donor.post("/auth/logout").status_code == 200
    assert donor.get("/auth/me").status_code == 401


def test_tc42_logout_without_session_is_harmless(app):
    assert app.test_client().post("/auth/logout").status_code == 200


def test_tc43_new_login_replaces_previous_session(app, donor):
    """Logging in as someone else on the same client must not keep the old identity."""
    make_donor(app, email="second@test.com", name="Second")
    login(donor, "admin@ataa.com", "admin123")
    assert donor.get("/auth/me").get_json()["role"] == "ADMIN"


def test_tc44_register_response_never_contains_password_hash(app):
    res = app.test_client().post("/auth/register", json={
        "full_name": "A", "email": "a@test.com", "password": "123456"})
    assert "password" not in str(res.get_json()).lower()


def test_tc45_stale_session_for_deleted_user_is_unauthenticated(app, donor):
    with app.app_context():
        User.query.filter_by(email="ahmad@test.com").delete()
        db.session.commit()
    assert donor.get("/auth/me").status_code == 401


# ============================ FR-2: Browse ============================

def test_tc46_public_list_hides_closed_campaigns(app, admin, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"status": "CLOSED"})
    assert app.test_client().get("/campaigns").get_json() == []


def test_tc47_closed_campaign_still_viewable_by_id(app, admin, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"status": "CLOSED"})
    res = app.test_client().get(f"/campaigns/{campaign_id}")
    assert res.status_code == 200 and res.get_json()["status"] == "CLOSED"


def test_tc48_search_matches_description(app, admin):
    make_campaign(admin, title="Winter", description="Warm blankets for families")
    make_campaign(admin, title="Other", description="Nothing here")
    res = app.test_client().get("/campaigns?q=blankets").get_json()
    assert [c["title"] for c in res] == ["Winter"]


def test_tc49_search_is_case_insensitive(app, admin):
    make_campaign(admin, title="School Bags")
    assert len(app.test_client().get("/campaigns?q=school").get_json()) == 1


def test_tc50_search_and_category_combine(app, admin):
    make_campaign(admin, title="School bags", category="Education")
    make_campaign(admin, title="School meals", category="Food")
    res = app.test_client().get("/campaigns?q=school&category=Food").get_json()
    assert [c["title"] for c in res] == ["School meals"]


def test_tc51_search_no_match_returns_empty_list(app, campaign_id):
    res = app.test_client().get("/campaigns?q=zzzzzz")
    assert res.status_code == 200 and res.get_json() == []


def test_tc52_newest_campaign_listed_first(app, admin):
    make_campaign(admin, title="First")
    make_campaign(admin, title="Second")
    titles = [c["title"] for c in app.test_client().get("/campaigns").get_json()]
    assert titles[0] == "Second"


def test_tc53_campaign_detail_has_derived_fields(app, campaign_id):
    body = app.test_client().get(f"/campaigns/{campaign_id}").get_json()
    assert body["remaining_amount"] == 1000 and body["progress_percent"] == 0


def test_tc54_non_integer_campaign_id_is_404(app):
    assert app.test_client().get("/campaigns/abc").status_code == 404


# ============================ FR-3: Donate ============================

def test_tc55_donate_unknown_campaign(app, donor):
    assert donor.post("/campaigns/999/donate", json={"amount": 5}).status_code == 404


def test_tc56_admin_cannot_donate(app, admin, campaign_id):
    res = admin.post(f"/campaigns/{campaign_id}/donate", json={"amount": 5})
    assert res.status_code == 403


@pytest.mark.parametrize("bad", [0, -1, "abc", "", None])
def test_tc57_donate_rejects_invalid_amounts(app, donor, campaign_id, bad):
    res = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": bad})
    assert res.status_code == 400


def test_tc58_donate_missing_amount(app, donor, campaign_id):
    assert donor.post(f"/campaigns/{campaign_id}/donate", json={}).status_code == 400


def test_tc59_donate_accepts_numeric_string(app, donor, campaign_id):
    res = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": "25.5"})
    assert res.status_code == 201 and res.get_json()["donation"]["amount"] == 25.5


def test_tc60_donate_rounds_to_two_decimals(app, donor, campaign_id):
    res = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 10.456})
    assert res.get_json()["donation"]["amount"] == 10.46


def test_tc61_note_is_trimmed_and_capped_at_255(app, donor, campaign_id):
    res = donor.post(f"/campaigns/{campaign_id}/donate",
                     json={"amount": 5, "note": "  " + "x" * 400 + "  "})
    assert len(res.get_json()["donation"]["note"]) == 255


def test_tc62_blank_note_is_stored_as_null(app, donor, campaign_id):
    res = donor.post(f"/campaigns/{campaign_id}/donate",
                     json={"amount": 5, "note": "   "})
    assert res.get_json()["donation"]["note"] is None


def test_tc63_donation_response_includes_campaign_context(app, donor, campaign_id):
    d = donor.post(f"/campaigns/{campaign_id}/donate", json={"amount": 5}).get_json()["donation"]
    assert d["campaign_title"] == "Food baskets" and d["donor_name"] == "Ahmad Ali"


def test_tc64_my_donations_only_lists_own(app, admin, campaign_id):
    a, b = make_donor(app, "a@test.com", "A"), make_donor(app, "b@test.com", "B")
    donate(a, campaign_id, 10)
    donate(b, campaign_id, 20)
    body = a.get("/donations/mine").get_json()
    assert body["total_count"] == 1 and body["donations"][0]["amount"] == 10


def test_tc65_my_donations_total_counts_only_confirmed(app, admin, donor, campaign_id):
    d1, _ = donate(donor, campaign_id, 100), donate(donor, campaign_id, 50)
    admin.post(f"/admin/donations/{d1}/confirm")
    body = donor.get("/donations/mine").get_json()
    assert body["total_confirmed"] == 100 and body["pending_count"] == 1


def test_tc66_my_donations_empty(app, donor):
    body = donor.get("/donations/mine").get_json()
    assert body == {"total_confirmed": 0, "pending_count": 0,
                    "total_count": 0, "donations": []}


def test_tc67_my_donations_requires_login(app):
    assert app.test_client().get("/donations/mine").status_code == 401


# ============================ FR-4: Edit / confirm ============================

def test_tc68_edit_unknown_donation(app, donor):
    assert donor.put("/donations/999", json={"amount": 5}).status_code == 404


def test_tc69_edit_note_only(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    res = donor.put(f"/donations/{did}", json={"note": "new note"})
    d = res.get_json()["donation"]
    assert d["note"] == "new note" and d["amount"] == 10


def test_tc70_cannot_set_status_to_confirmed(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    res = donor.put(f"/donations/{did}", json={"status": "CONFIRMED"})
    assert res.status_code == 400


def test_tc71_cancel_is_case_insensitive(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    res = donor.put(f"/donations/{did}", json={"status": "cancelled"})
    assert res.get_json()["donation"]["status"] == "CANCELLED"


def test_tc72_cancelled_donation_cannot_be_edited(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    donor.put(f"/donations/{did}", json={"status": "CANCELLED"})
    assert donor.put(f"/donations/{did}", json={"amount": 99}).status_code == 409


def test_tc73_edit_with_invalid_amount_leaves_donation_unchanged(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    assert donor.put(f"/donations/{did}",
                     json={"status": "CANCELLED", "amount": -1}).status_code == 400
    d = donor.get("/donations/mine").get_json()["donations"][0]
    assert d["status"] == "PENDING" and d["amount"] == 10


def test_tc74_edit_requires_login(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    assert app.test_client().put(f"/donations/{did}", json={"amount": 5}).status_code == 401


def test_tc75_admin_lists_all_donations_and_filters(app, admin, donor, campaign_id):
    d1 = donate(donor, campaign_id, 10)
    donate(donor, campaign_id, 20)
    admin.post(f"/admin/donations/{d1}/confirm")
    assert len(admin.get("/admin/donations").get_json()) == 2
    assert len(admin.get("/admin/donations?status=confirmed").get_json()) == 1
    assert len(admin.get("/admin/donations?status=PENDING").get_json()) == 1


def test_tc76_confirm_unknown_donation(app, admin):
    assert admin.post("/admin/donations/999/confirm").status_code == 404


def test_tc77_cannot_confirm_cancelled_donation(app, admin, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    donor.put(f"/donations/{did}", json={"status": "CANCELLED"})
    assert admin.post(f"/admin/donations/{did}/confirm").status_code == 409
    assert admin.get(f"/campaigns/{campaign_id}").get_json()["collected_amount"] == 0


def test_tc78_confirmations_accumulate(app, admin, donor, campaign_id):
    for amount in (100, 250, 50):
        admin.post(f"/admin/donations/{donate(donor, campaign_id, amount)}/confirm")
    c = admin.get(f"/campaigns/{campaign_id}").get_json()
    assert c["collected_amount"] == 400 and c["remaining_amount"] == 600
    assert c["progress_percent"] == 40


def test_tc79_overfunded_campaign_remaining_never_negative(app, admin, donor, campaign_id):
    admin.post(f"/admin/donations/{donate(donor, campaign_id, 1500)}/confirm")
    c = admin.get(f"/campaigns/{campaign_id}").get_json()
    assert c["remaining_amount"] == 0 and c["progress_percent"] == 150


def test_tc80_confirm_response_returns_updated_campaign(app, admin, donor, campaign_id):
    res = admin.post(f"/admin/donations/{donate(donor, campaign_id, 100)}/confirm")
    body = res.get_json()
    assert body["donation"]["status"] == "CONFIRMED"
    assert body["campaign"]["collected_amount"] == 100


# ============================ FR-5: Admin campaigns ============================

def test_tc81_create_campaign_starts_active_with_zero_collected(app, admin):
    cid = make_campaign(admin)
    c = admin.get(f"/campaigns/{cid}").get_json()
    assert c["status"] == "ACTIVE" and c["collected_amount"] == 0


def test_tc82_create_campaign_records_creator(app, admin):
    cid = make_campaign(admin)
    assert admin.get(f"/campaigns/{cid}").get_json()["created_by"] == 1


@pytest.mark.parametrize("field", ["title", "category", "target_amount"])
def test_tc83_create_requires_field(app, admin, field):
    body = {"title": "T", "category": "C", "target_amount": 10}
    del body[field]
    assert admin.post("/admin/campaigns", json=body).status_code == 400


@pytest.mark.parametrize("bad", [-5, 0, "abc", None])
def test_tc84_create_rejects_bad_target(app, admin, bad):
    res = admin.post("/admin/campaigns", json={"title": "T", "category": "C",
                                               "target_amount": bad})
    assert res.status_code == 400


def test_tc85_create_cannot_preset_collected_amount(app, admin):
    res = admin.post("/admin/campaigns", json={"title": "T", "category": "C",
                                               "target_amount": 10,
                                               "collected_amount": 9999})
    assert res.get_json()["campaign"]["collected_amount"] == 0


def test_tc86_title_is_truncated_to_150(app, admin):
    res = admin.post("/admin/campaigns", json={"title": "t" * 300, "category": "C",
                                               "target_amount": 10})
    assert len(res.get_json()["campaign"]["title"]) == 150


def test_tc87_partial_update_keeps_other_fields(app, admin, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"title": "Renamed"})
    c = admin.get(f"/campaigns/{campaign_id}").get_json()
    assert c["title"] == "Renamed" and c["target_amount"] == 1000 and c["category"] == "Food"


@pytest.mark.parametrize("body", [{"title": " "}, {"category": ""},
                                  {"target_amount": 0}, {"target_amount": "x"},
                                  {"status": "ARCHIVED"}])
def test_tc88_update_rejects_invalid_fields(app, admin, campaign_id, body):
    assert admin.put(f"/admin/campaigns/{campaign_id}", json=body).status_code == 400


def test_tc89_update_cannot_overwrite_collected_amount(app, admin, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"collected_amount": 5000})
    assert admin.get(f"/campaigns/{campaign_id}").get_json()["collected_amount"] == 0


def test_tc90_close_then_reopen_campaign(app, admin, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"status": "closed"})
    assert admin.get(f"/campaigns/{campaign_id}").get_json()["status"] == "CLOSED"
    admin.put(f"/admin/campaigns/{campaign_id}", json={"status": "ACTIVE"})
    assert len(app.test_client().get("/campaigns").get_json()) == 1


def test_tc91_update_and_delete_unknown_campaign(app, admin):
    assert admin.put("/admin/campaigns/999", json={"title": "x"}).status_code == 404
    assert admin.delete("/admin/campaigns/999").status_code == 404


def test_tc92_admin_list_includes_closed(app, admin, campaign_id):
    admin.put(f"/admin/campaigns/{campaign_id}", json={"status": "CLOSED"})
    assert len(admin.get("/admin/campaigns").get_json()) == 1


def test_tc93_cancelled_donation_still_blocks_campaign_delete(app, admin, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    donor.put(f"/donations/{did}", json={"status": "CANCELLED"})
    assert admin.delete(f"/admin/campaigns/{campaign_id}").status_code == 409


def test_tc94_summary_report_with_no_campaigns(app, admin):
    body = admin.get("/admin/reports/summary").get_json()
    assert body["total_target"] == 0 and body["overall_progress_percent"] == 0
    assert body["campaigns"] == []


def test_tc95_summary_report_includes_closed_campaigns(app, admin):
    c1, c2 = make_campaign(admin, target_amount=100), make_campaign(admin, target_amount=300)
    admin.put(f"/admin/campaigns/{c2}", json={"status": "CLOSED"})
    body = admin.get("/admin/reports/summary").get_json()
    assert body["total_target"] == 400 and len(body["campaigns"]) == 2


def test_tc96_summary_overall_progress_percent(app, admin, donor):
    cid = make_campaign(admin, target_amount=200)
    admin.post(f"/admin/donations/{donate(donor, cid, 50)}/confirm")
    assert admin.get("/admin/reports/summary").get_json()["overall_progress_percent"] == 25


# ============================ Security: access control ============================

ADMIN_ROUTES = [
    ("get", "/admin/campaigns"), ("post", "/admin/campaigns"),
    ("put", "/admin/campaigns/1"), ("delete", "/admin/campaigns/1"),
    ("get", "/admin/donations"), ("post", "/admin/donations/1/confirm"),
    ("get", "/admin/reports/summary"),
]


@pytest.mark.security
@pytest.mark.parametrize("method,url", ADMIN_ROUTES)
def test_tc97_admin_routes_reject_anonymous(app, method, url):
    assert getattr(app.test_client(), method)(url, json={}).status_code == 401


@pytest.mark.security
@pytest.mark.parametrize("method,url", ADMIN_ROUTES)
def test_tc98_admin_routes_reject_donors(app, donor, method, url):
    assert getattr(donor, method)(url, json={}).status_code == 403


@pytest.mark.security
def test_tc99_donor_cannot_confirm_own_donation(app, donor, campaign_id):
    did = donate(donor, campaign_id, 10)
    assert donor.post(f"/admin/donations/{did}/confirm").status_code == 403
    assert donor.get(f"/campaigns/{campaign_id}").get_json()["collected_amount"] == 0


@pytest.mark.security
def test_tc100_sql_injection_in_login_and_category(app, donor):
    c = app.test_client()
    assert login(c, "' OR 1=1 --", "x").status_code == 401
    assert c.get("/campaigns?category=' OR '1'='1").get_json() == []


@pytest.mark.security
def test_tc101_stored_hash_is_not_the_password(app, donor):
    with app.app_context():
        u = User.query.filter_by(email="ahmad@test.com").one()
        assert u.password_hash != "123456" and u.password_hash.count("$") >= 2


# ============================ Data layer (NFR-4.2) ============================

def test_tc102_db_rejects_duplicate_email(app):
    with app.app_context():
        db.session.add(User(full_name="x", email="admin@ataa.com", password_hash="h"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_tc103_db_rejects_invalid_role(app):
    with app.app_context():
        db.session.add(User(full_name="x", email="r@t.com", password_hash="h", role="ROOT"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


@pytest.mark.parametrize("kwargs", [{"target_amount": 0}, {"target_amount": -1},
                                    {"collected_amount": -1}, {"status": "DONE"}])
def test_tc104_db_rejects_invalid_campaign(app, kwargs):
    base = dict(created_by=1, title="t", category="c", target_amount=10)
    base.update(kwargs)
    with app.app_context():
        db.session.add(Campaign(**base))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_tc105_db_rejects_invalid_donation_status(app, admin, donor, campaign_id):
    with app.app_context():
        db.session.add(Donation(donor_id=2, campaign_id=campaign_id, amount=5, status="PAID"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_tc106_db_rejects_donation_for_missing_donor(app, campaign_id):
    with app.app_context():
        db.session.add(Donation(donor_id=999, campaign_id=campaign_id, amount=5))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


# ============================ App bootstrap ============================

def test_tc107_home_route_reports_running(app):
    res = app.test_client().get("/")
    assert res.status_code == 200 and "running" in res.get_json()["message"]


def test_tc108_exactly_one_seed_admin_exists(app):
    with app.app_context():
        assert User.query.filter_by(role="ADMIN").count() == 1


def test_tc109_unknown_route_is_404(app):
    assert app.test_client().get("/nope").status_code == 404


def test_tc110_wrong_method_is_405(app):
    assert app.test_client().delete("/campaigns").status_code == 405
