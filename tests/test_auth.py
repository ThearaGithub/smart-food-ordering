import re

from fastapi.testclient import TestClient

from app import db
from app.main import app

CODE = re.compile(r"Demo mode code: <strong>(\d{6})</strong>")


def make_account(phone="012345678", password="secret123"):
    with db.session() as conn:
        db.create_user(conn, phone, password)


def test_guest_can_browse_the_menu(guest):
    page = guest.get("/menu")
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert guest.get("/items/1").status_code == 200


def test_buying_requires_login(guest):
    cart = guest.get("/cart", follow_redirects=False)
    assert cart.status_code == 303
    assert cart.headers["location"] == "/login"

    add = guest.post("/cart/add", data={"item_id": 1}, follow_redirects=False)
    assert add.status_code == 303
    assert add.headers["location"] == "/login"

    checkout = guest.post("/checkout", data={}, follow_redirects=False)
    assert checkout.status_code == 303
    assert checkout.headers["location"] == "/login"

    orders = guest.get("/orders", follow_redirects=False)
    assert orders.status_code == 303
    assert orders.headers["location"] == "/login"


def test_login_page_has_sms_and_password_tabs(guest):
    page = guest.get("/login")
    assert page.status_code == 200
    assert "Log in by SMS" in page.text
    assert "Log in by password" in page.text
    assert "Send code" in page.text


def test_password_login_opens_the_menu_for_an_existing_account(guest):
    make_account()
    page = guest.post(
        "/login",
        data={"phone": "012 345 678", "password": "secret123"},
        follow_redirects=True,
    )
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text
    assert "012345678" not in page.text


def test_password_login_does_not_create_an_account_for_an_unknown_phone(guest):
    page = guest.post(
        "/login",
        data={"phone": "012345678", "password": "secret123"},
        follow_redirects=True,
    )
    assert "Wrong phone or username, or wrong password" in page.text
    page = guest.get("/cart", follow_redirects=False)
    assert page.status_code == 303


def test_password_login_rejects_a_wrong_password(guest):
    make_account()
    page = guest.post("/login", data={"phone": "012345678", "password": "wrong-one"})
    assert "Wrong phone or username, or wrong password" in page.text


def test_password_login_rejects_an_unknown_non_phone_identifier(guest):
    page = guest.post("/login", data={"phone": "nobody", "password": "secret123"})
    assert "Wrong phone or username, or wrong password" in page.text


def test_password_login_locks_after_five_wrong_tries(guest):
    make_account()
    for _ in range(5):
        guest.post("/login", data={"phone": "012345678", "password": "wrong-one"})
    page = guest.post("/login", data={"phone": "012345678", "password": "secret123"})
    assert "Too many attempts" in page.text


def test_admin_can_still_log_in_with_the_admin_username(guest):
    page = guest.post(
        "/login",
        data={"phone": "admin", "password": "admin123"},
        follow_redirects=True,
    )
    assert page.status_code == 200
    assert 'href="/admin"' in page.text


def test_login_form_needs_the_session_csrf_token(guest):
    with TestClient(app) as other:
        page = other.post(
            "/login",
            data={"phone": "admin", "password": "admin123"},
            follow_redirects=False,
        )
    assert page.status_code == 400
    assert "Form problem" in page.text
    assert 'href="/admin"' not in page.text


def test_post_with_a_bad_csrf_token_is_rejected(guest):
    page = guest.post(
        "/favorites/toggle",
        data={"item_id": 1},
        headers={"X-CSRF-Token": "not-the-session-token"},
    )
    assert page.status_code == 400
    assert "Form problem" in page.text


def test_sms_login_creates_an_account_after_code_verification(guest):
    page = guest.post("/login/sms/request", data={"phone": "098 765 432"})
    match = CODE.search(page.text)
    assert match is not None
    assert "Enter your code" in page.text

    page = guest.post(
        "/login/sms/verify",
        data={"phone": "098765432", "code": match.group(1)},
        follow_redirects=True,
    )
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text
    assert "098765432" not in page.text


def test_sms_login_rejects_a_wrong_code(guest):
    page = guest.post("/login/sms/request", data={"phone": "098765432"})
    code = CODE.search(page.text).group(1)
    wrong = "000000" if code != "000000" else "111111"
    page = guest.post(
        "/login/sms/verify",
        data={"phone": "098765432", "code": wrong},
    )
    assert "Wrong or expired code" in page.text


def test_sms_code_drops_after_five_wrong_guesses(guest):
    page = guest.post("/login/sms/request", data={"phone": "098765432"})
    code = CODE.search(page.text).group(1)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        guest.post("/login/sms/verify", data={"phone": "098765432", "code": wrong})
    page = guest.post("/login/sms/verify", data={"phone": "098765432", "code": code})
    assert "Wrong or expired code" in page.text


def test_sms_requests_are_rate_limited(guest):
    first = guest.post("/login/sms/request", data={"phone": "098765432"})
    assert CODE.search(first.text) is not None
    second = guest.post("/login/sms/request", data={"phone": "098765432"})
    assert "Please wait a moment before asking for another code" in second.text


def test_sms_login_rejects_an_invalid_phone(guest):
    page = guest.post("/login/sms/request", data={"phone": "12"})
    assert "Enter a valid phone number" in page.text


def test_sms_login_reports_a_provider_failure(guest, monkeypatch):
    def fail(phone, code):
        raise RuntimeError("provider down")

    monkeypatch.setattr("app.sms.send_code", fail)
    page = guest.post("/login/sms/request", data={"phone": "098765432"})
    assert "Could not send the SMS" in page.text


def test_expired_sms_code_is_rejected(guest, conn):
    db.save_sms_code(conn, "098765432", "123456", ttl_seconds=-1)
    page = guest.post(
        "/login/sms/verify",
        data={"phone": "098765432", "code": "123456"},
    )
    assert "Wrong or expired code" in page.text


def _reset_code(page):
    match = CODE.search(page.text)
    assert match is not None
    return match.group(1)


def test_reset_creates_a_password_login_for_a_new_phone(guest):
    page = guest.post("/reset/request", data={"phone": "098765432"})
    assert "Set a password" in page.text
    code = _reset_code(page)
    page = guest.post(
        "/reset/verify",
        data={
            "phone": "098765432",
            "code": code,
            "password": "newsecret",
            "confirm": "newsecret",
        },
    )
    assert "Account created" in page.text
    page = guest.post(
        "/login",
        data={"phone": "098765432", "password": "newsecret"},
        follow_redirects=True,
    )
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text


def test_reset_replaces_a_forgotten_password(guest):
    make_account()
    page = guest.post("/reset/request", data={"phone": "012345678"})
    code = _reset_code(page)
    page = guest.post(
        "/reset/verify",
        data={
            "phone": "012345678",
            "code": code,
            "password": "changed123",
            "confirm": "changed123",
        },
    )
    assert "Password saved" in page.text
    old = guest.post("/login", data={"phone": "012345678", "password": "secret123"})
    assert "Wrong phone or username, or wrong password" in old.text
    page = guest.post(
        "/login",
        data={"phone": "012345678", "password": "changed123"},
        follow_redirects=True,
    )
    assert "Log out" in page.text


def test_reset_checks_the_password_rules(guest):
    page = guest.post("/reset/request", data={"phone": "012345678"})
    code = _reset_code(page)
    page = guest.post(
        "/reset/verify",
        data={"phone": "012345678", "code": code, "password": "123", "confirm": "123"},
    )
    assert "Password must be at least 6 characters" in page.text
    page = guest.post(
        "/reset/verify",
        data={
            "phone": "012345678",
            "code": code,
            "password": "secret123",
            "confirm": "secret124",
        },
    )
    assert "The two passwords do not match" in page.text


def test_reset_rejects_a_wrong_code(guest):
    page = guest.post("/reset/request", data={"phone": "012345678"})
    code = _reset_code(page)
    wrong = "000000" if code != "000000" else "111111"
    page = guest.post(
        "/reset/verify",
        data={
            "phone": "012345678",
            "code": wrong,
            "password": "secret123",
            "confirm": "secret123",
        },
    )
    assert "Wrong or expired code" in page.text


def test_logout_returns_to_login(guest):
    make_account()
    guest.post("/login", data={"phone": "012345678", "password": "secret123"})
    page = guest.post("/logout", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"] == "/login"
    # The menu stays public; buying does not.
    assert guest.get("/menu").status_code == 200
    assert guest.get("/cart", follow_redirects=False).status_code == 303


def test_favorites_follow_the_account_across_sessions(client):
    client.post("/favorites/toggle", data={"item_id": 1})
    client.post("/logout")
    with TestClient(app) as fresh:
        page = fresh.get("/menu")
        fresh.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
        fresh.post("/login", data={"phone": "012345678", "password": "secret123"})
        menu = fresh.get("/menu").text
        assert 'icon-pill">1<' in menu
        assert "Lok Lak Chicken" in fresh.get("/favorites").text


def test_guest_favorites_move_to_the_account_on_login(guest):
    make_account()
    guest.post("/favorites/toggle", data={"item_id": 2})
    guest.post("/login", data={"phone": "012345678", "password": "secret123"})
    assert "Lok Lak Beef" in guest.get("/favorites").text
    with db.session() as conn:
        user = conn.execute("SELECT id FROM users WHERE username = ?", ("012345678",)).fetchone()
        assert db.favorite_ids(conn, int(user["id"])) == [2]


def test_customer_does_not_see_the_admin_link(client):
    page = client.get("/menu")
    assert 'href="/admin"' not in page.text


def test_customer_cannot_open_admin(client):
    page = client.get("/admin", follow_redirects=False)
    assert page.status_code == 403


def test_admin_sees_the_link_and_can_open_the_screen(admin_client):
    page = admin_client.get("/menu")
    assert 'href="/admin"' in page.text
    assert admin_client.get("/admin").status_code == 200
