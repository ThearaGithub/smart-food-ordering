import re

from app import db

CODE = re.compile(r"Demo mode code: <strong>(\d{6})</strong>")


def test_guest_can_browse_the_menu(guest):
    page = guest.get("/")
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


def test_password_login_creates_an_account_and_opens_the_menu(guest):
    page = guest.post(
        "/login",
        data={"phone": "012 345 678", "password": "secret123"},
        follow_redirects=True,
    )
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text
    assert "012345678" not in page.text


def test_password_login_rejects_a_wrong_password(guest):
    guest.post("/login", data={"phone": "012345678", "password": "secret123"})
    page = guest.post("/login", data={"phone": "012345678", "password": "wrong-one"})
    assert "Wrong phone number or password" in page.text


def test_password_login_rejects_a_short_password_for_a_new_phone(guest):
    page = guest.post("/login", data={"phone": "012345678", "password": "123"})
    assert "Password must be at least 6 characters" in page.text


def test_password_login_rejects_an_unknown_non_phone_identifier(guest):
    page = guest.post("/login", data={"phone": "nobody", "password": "secret123"})
    assert "Wrong phone number or password" in page.text


def test_admin_can_still_log_in_with_the_admin_username(guest):
    page = guest.post(
        "/login",
        data={"phone": "admin", "password": "admin123"},
        follow_redirects=True,
    )
    assert page.status_code == 200
    assert 'href="/admin"' in page.text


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


def test_logout_returns_to_login(guest):
    guest.post("/login", data={"phone": "012345678", "password": "secret123"})
    page = guest.get("/logout", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"] == "/login"
    # The menu stays public; buying does not.
    assert guest.get("/").status_code == 200
    assert guest.get("/cart", follow_redirects=False).status_code == 303


def test_customer_does_not_see_the_admin_link(client):
    page = client.get("/")
    assert 'href="/admin"' not in page.text


def test_customer_cannot_open_admin(client):
    page = client.get("/admin", follow_redirects=False)
    assert page.status_code == 403


def test_admin_sees_the_link_and_can_open_the_screen(admin_client):
    page = admin_client.get("/")
    assert 'href="/admin"' in page.text
    assert admin_client.get("/admin").status_code == 200
