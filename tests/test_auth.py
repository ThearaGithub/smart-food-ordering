from fastapi.testclient import TestClient

from app import accounts, db
from app.main import app


def make_account(username="012345678", password="secret123"):
    with db.session() as conn:
        db.create_user(conn, username, password)


def login(client, username, password, follow=True):
    return client.post(
        "/staff/login",
        data={"username": username, "password": password},
        follow_redirects=follow,
    )


def test_guest_can_browse_the_menu(guest):
    page = guest.get("/staff/shop")
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert guest.get("/staff/items/1").status_code == 200


def test_buying_requires_login(guest):
    cart = guest.get("/staff/cart", follow_redirects=False)
    assert cart.status_code == 303
    assert cart.headers["location"] == "/staff/login?next=/staff/cart"

    add = guest.post("/staff/cart/add", data={"item_id": 1}, follow_redirects=False)
    assert add.status_code == 303
    assert add.headers["location"] == "/staff/login?next=/staff/cart/add"

    checkout = guest.post("/staff/checkout", data={}, follow_redirects=False)
    assert checkout.status_code == 303
    assert checkout.headers["location"] == "/staff/login?next=/staff/checkout"

    orders = guest.get("/staff/orders", follow_redirects=False)
    assert orders.status_code == 303
    assert orders.headers["location"] == "/staff/login?next=/staff/orders"

def test_login_page_has_username_and_password_only(guest):
    page = guest.get("/staff/login")
    assert page.status_code == 200
    assert 'name="username"' in page.text
    assert 'name="password"' in page.text
    assert "SMS" not in page.text
    assert "Send code" not in page.text


def test_a_new_username_creates_an_account_at_once(guest):
    page = login(guest, "sok.dara", "secret123")
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text
    with db.session() as conn:
        assert db.get_user_by_username(conn, "sok.dara") is not None


def test_an_email_creates_an_account_and_is_stored_lower_case(guest):
    page = login(guest, "Dara.Sok@Example.com", "secret123")
    assert "Log out" in page.text
    with db.session() as conn:
        assert db.get_user_by_username(conn, "dara.sok@example.com") is not None
    guest.post("/logout")
    again = login(guest, "DARA.SOK@example.com", "secret123")
    assert "Log out" in again.text


def test_password_login_opens_the_menu_for_an_existing_account(guest):
    make_account()
    page = login(guest, "012 345 678", "secret123")
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text
    assert "012345678" not in page.text


def test_password_login_rejects_a_wrong_password(guest):
    make_account("dara@example.com")
    page = login(guest, "dara@example.com", "wrong-one")
    assert "Wrong username or password." in page.text
    assert guest.get("/staff/cart", follow_redirects=False).status_code == 303


def test_password_login_rejects_an_invalid_username(guest):
    page = login(guest, "no body", "secret123")
    assert accounts.INVALID_USERNAME in page.text
    page = login(guest, "x", "secret123")
    assert accounts.INVALID_USERNAME in page.text


def test_password_login_rejects_a_short_password(guest):
    page = login(guest, "dara", "12345")
    assert "Password must be at least 6 characters." in page.text


def test_password_login_locks_after_five_wrong_tries(guest):
    make_account()
    for _ in range(5):
        login(guest, "012345678", "wrong-one", follow=False)
    page = login(guest, "012345678", "secret123")
    assert "Too many attempts" in page.text


def test_admin_can_still_log_in_with_the_admin_username(guest):
    page = login(guest, "admin", "admin123")
    assert page.status_code == 200
    assert 'href="/admin"' in page.text


def test_login_form_needs_the_session_csrf_token(guest):
    with TestClient(app) as other:
        page = other.post(
            "/staff/login",
            data={"username": "admin", "password": "admin123"},
            follow_redirects=False,
        )
    assert page.status_code == 400
    assert "Form problem" in page.text
    assert 'href="/admin"' not in page.text


def test_post_with_a_bad_csrf_token_is_rejected(guest):
    page = guest.post(
        "/staff/favorites/toggle",
        data={"item_id": 1},
        headers={"X-CSRF-Token": "not-the-session-token"},
    )
    assert page.status_code == 400
    assert "Form problem" in page.text


def test_reset_creates_a_password_login_for_a_new_username(guest):
    page = guest.post(
        "/staff/reset",
        data={"username": "new.user", "password": "newsecret", "confirm": "newsecret"},
    )
    assert "Account created" in page.text
    page = login(guest, "new.user", "newsecret")
    assert "Today&rsquo;s menu" in page.text
    assert "Log out" in page.text


def test_reset_replaces_a_forgotten_password(guest):
    make_account("dara@example.com")
    page = guest.post(
        "/staff/reset",
        data={
            "username": "dara@example.com",
            "password": "changed123",
            "confirm": "changed123",
        },
    )
    assert "Password saved" in page.text
    old = login(guest, "dara@example.com", "secret123")
    assert "Wrong username or password." in old.text
    page = login(guest, "dara@example.com", "changed123")
    assert "Log out" in page.text


def test_reset_checks_the_username_and_password_rules(guest):
    page = guest.post(
        "/staff/reset",
        data={"username": "no body", "password": "secret123", "confirm": "secret123"},
    )
    assert accounts.INVALID_USERNAME in page.text
    page = guest.post(
        "/staff/reset",
        data={"username": "dara", "password": "123", "confirm": "123"},
    )
    assert "Password must be at least 6 characters." in page.text
    page = guest.post(
        "/staff/reset",
        data={"username": "dara", "password": "secret123", "confirm": "secret124"},
    )
    assert "The two passwords do not match" in page.text


def test_reset_page_shows_no_sms_step(guest):
    page = guest.get("/staff/reset")
    assert page.status_code == 200
    assert 'name="username"' in page.text
    assert 'name="confirm"' in page.text
    assert "SMS" not in page.text
    assert "verification code" not in page.text.lower()


def test_logout_returns_to_login(guest):
    make_account()
    login(guest, "012345678", "secret123")
    page = guest.post("/logout", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"] == "/#/profile"
    # The menu stays public; buying does not.
    assert guest.get("/staff/shop").status_code == 200
    assert guest.get("/staff/cart", follow_redirects=False).status_code == 303


def test_favorites_follow_the_account_across_sessions(client):
    client.post("/staff/favorites/toggle", data={"item_id": 1})
    client.post("/logout")
    with TestClient(app) as fresh:
        page = fresh.get("/staff/shop")
        fresh.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
        fresh.post("/staff/login", data={"username": "012345678", "password": "secret123"})
        menu = fresh.get("/staff/shop").text
        assert 'icon-pill">1<' in menu
        assert "Lok Lak Chicken" in fresh.get("/staff/favorites").text


def test_guest_favorites_move_to_the_account_on_login(guest):
    make_account()
    guest.post("/staff/favorites/toggle", data={"item_id": 2})
    guest.post("/staff/login", data={"username": "012345678", "password": "secret123"})
    assert "Lok Lak Beef" in guest.get("/staff/favorites").text
    with db.session() as conn:
        user = conn.execute("SELECT id FROM users WHERE username = ?", ("012345678",)).fetchone()
        assert db.favorite_ids(conn, int(user["id"])) == [2]


def test_customer_does_not_see_the_admin_link(client):
    page = client.get("/staff/shop")
    assert 'href="/admin"' not in page.text


def test_customer_cannot_open_admin(client):
    page = client.get("/admin", follow_redirects=False)
    assert page.status_code == 403


def test_admin_sees_the_link_and_can_open_the_screen(admin_client):
    page = admin_client.get("/staff/shop")
    assert 'href="/admin"' in page.text
    assert admin_client.get("/admin").status_code == 200
