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


def test_login_page_has_login_and_sign_up_tabs(guest):
    page = guest.get("/login")
    assert page.status_code == 200
    assert "Log in" in page.text
    assert "Sign up" in page.text
    assert "Create an account" in page.text  # the option below the login form


def test_sign_up_creates_an_account_and_opens_the_menu(guest):
    page = guest.post(
        "/signup",
        data={"username": "sophea", "password": "secret123", "confirm": "secret123"},
        follow_redirects=True,
    )
    assert page.status_code == 200
    assert "Today&rsquo;s menu" in page.text
    assert "sophea" in page.text


def test_sign_up_rejects_a_taken_username(guest):
    guest.post(
        "/signup",
        data={"username": "sophea", "password": "secret123", "confirm": "secret123"},
    )
    page = guest.post(
        "/signup",
        data={"username": "sophea", "password": "secret123", "confirm": "secret123"},
    )
    assert "already taken" in page.text


def test_sign_up_rejects_mismatched_passwords(guest):
    page = guest.post(
        "/signup",
        data={"username": "sophea", "password": "secret123", "confirm": "different1"},
    )
    assert "do not match" in page.text


def test_login_rejects_a_wrong_password(guest):
    page = guest.post("/login", data={"username": "admin", "password": "wrong"})
    assert "Wrong username or password" in page.text


def test_logout_returns_to_login(guest):
    guest.post(
        "/signup",
        data={"username": "sophea", "password": "secret123", "confirm": "secret123"},
    )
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
