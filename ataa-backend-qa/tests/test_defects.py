"""Known defects found during QA (see docs/QA_REPORT.md).

Each test asserts the CORRECT behaviour and is marked xfail(strict=True):
  * today the test is reported as XFAIL (expected failure) and the suite stays green;
  * when the defect is fixed the test XPASSes, strict mode turns that into a failure,
    which reminds the team to delete the xfail marker.

These tests use the `app_prod` fixture so unhandled exceptions surface as HTTP 500,
exactly as a real client would see them.
"""
import pytest

from tests.conftest import login, make_admin, make_campaign, make_donor

pytestmark = pytest.mark.defect


def defect(ident, title):
    return pytest.mark.xfail(strict=True, reason=f"{ident}: {title}")


@pytest.fixture
def ctx(app_prod):
    admin = make_admin(app_prod)
    donor = make_donor(app_prod)
    return app_prod, admin, donor, make_campaign(admin)


# ---------- DEF-01 .. DEF-04: numeric input handling ----------

@defect("DEF-01", "amount that rounds to 0.00 passes validation and crashes on the DB CHECK (500)")
def test_def01_tiny_amount_returns_400(ctx):
    _, _, donor, cid = ctx
    assert donor.post(f"/campaigns/{cid}/donate", json={"amount": 0.001}).status_code == 400


@defect("DEF-02", "amount 'nan' passes validation and crashes (500)")
def test_def02_nan_donation_returns_400(ctx):
    _, _, donor, cid = ctx
    assert donor.post(f"/campaigns/{cid}/donate", json={"amount": "nan"}).status_code == 400


@defect("DEF-03", "amount 'inf' is accepted and stored; confirming it would corrupt collected_amount")
def test_def03_infinite_donation_returns_400(ctx):
    _, _, donor, cid = ctx
    assert donor.post(f"/campaigns/{cid}/donate", json={"amount": "inf"}).status_code == 400


@defect("DEF-04", "campaign target_amount 'inf' accepted / 'nan' crashes (500)")
@pytest.mark.parametrize("bad", ["inf", "nan"])
def test_def04_non_finite_target_returns_400(ctx, bad):
    _, admin, _, _ = ctx
    res = admin.post("/admin/campaigns", json={"title": "T", "category": "C",
                                               "target_amount": bad})
    assert res.status_code == 400


# ---------- DEF-05 / DEF-06: wrong JSON types -> 500 instead of 400 ----------

@defect("DEF-05", "non-string JSON values (numbers, lists) in text fields crash with 500")
@pytest.mark.parametrize("path,body", [
    ("/auth/register", {"full_name": 123, "email": "x@t.com", "password": "123456"}),
    ("/auth/register", {"full_name": "x", "email": "x@t.com", "password": 123456}),
    ("/auth/login", {"email": 123, "password": "x"}),
])
def test_def05_wrong_type_in_auth_fields_returns_4xx(ctx, path, body):
    app, *_ = ctx
    assert app.test_client().post(path, json=body).status_code in (400, 401)


@defect("DEF-05", "non-string title / note crash with 500")
def test_def05b_wrong_type_in_campaign_or_note_returns_400(ctx):
    _, admin, donor, cid = ctx
    assert admin.post("/admin/campaigns", json={"title": 5, "category": "C",
                                                "target_amount": 5}).status_code == 400
    assert donor.post(f"/campaigns/{cid}/donate",
                      json={"amount": 5, "note": 123}).status_code == 400


@defect("DEF-06", "JSON body that is not an object (e.g. a list) crashes with 500")
@pytest.mark.parametrize("path", ["/auth/register", "/auth/login"])
def test_def06_non_object_json_body_returns_400(ctx, path):
    app, *_ = ctx
    assert app.test_client().post(path, json=[1, 2]).status_code in (400, 401)


# ---------- DEF-07: weak email validation ----------

@defect("DEF-07", "email validation only checks for '@' ('a@' is accepted)")
@pytest.mark.parametrize("bad", ["a@", "@b", "a@b", "a b@c.com"])
def test_def07_malformed_email_rejected(ctx, bad):
    app, *_ = ctx
    res = app.test_client().post("/auth/register", json={
        "full_name": "x", "email": bad, "password": "123456"})
    assert res.status_code == 400


# ---------- DEF-08: float money arithmetic ----------

@defect("DEF-08", "money stored as binary floats: 0.1 + 0.1 + 0.1 gives 0.30000000000000004")
def test_def08_collected_amount_is_exact(ctx):
    app, admin, donor, _ = ctx
    cid = make_campaign(admin, title="Precision", target_amount=10)
    for _ in range(3):
        did = donor.post(f"/campaigns/{cid}/donate", json={"amount": 0.1}).get_json()["donation"]["donation_id"]
        admin.post(f"/admin/donations/{did}/confirm")
    assert admin.get(f"/campaigns/{cid}").get_json()["collected_amount"] == 0.3


@defect("DEF-08", "campaign target_amount is not rounded to 2 decimals like donations are")
def test_def08b_target_amount_rounded_to_cents(ctx):
    _, admin, _, _ = ctx
    res = admin.post("/admin/campaigns", json={"title": "T", "category": "C",
                                               "target_amount": 100.555})
    assert res.get_json()["campaign"]["target_amount"] == 100.56


# ---------- DEF-09: insecure defaults ----------

@defect("DEF-09", "SECRET_KEY falls back to a public hard-coded value when the env var is unset")
def test_def09_secret_key_is_not_the_public_default(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    from app import create_app
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    assert app.config["SECRET_KEY"] != "change-this-secret-key"


@defect("DEF-10", "seeded admin uses the well-known password 'admin123' with no way to change it")
def test_def10_default_admin_password_is_not_well_known(app_prod):
    assert login(app_prod.test_client(), "admin@ataa.com", "admin123").status_code != 200


@defect("DEF-11", "login has no rate limiting / lockout: 50 bad guesses are all processed")
def test_def11_login_is_rate_limited(app_prod):
    c = app_prod.test_client()
    codes = {login(c, "admin@ataa.com", f"guess{i}").status_code for i in range(50)}
    assert 429 in codes
