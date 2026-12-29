from pathlib import Path

from app import config
from app.main import UPLOADS_DIR


def test_old_menu_redirects_to_the_storefront(guest):
    page = guest.get("/menu", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"] == "/#/home"


def test_old_public_paths_redirect_to_the_storefront(guest):
    redirects = {
        "/shop": "/#/home",
        "/items/1": "/#/home",
        "/cart": "/#/cart",
        "/favorites": "/#/favorites",
        "/payment": "/#/checkout",
        "/orders": "/#/orders",
        "/orders/1": "/#/orders",
        "/login": "/#/profile",
        "/reset": "/#/profile",
    }
    for path, target in redirects.items():
        page = guest.get(path, follow_redirects=False)
        assert page.status_code == 303, path
        assert page.headers["location"] == target, path
        assert "Today&rsquo;s menu" not in page.text


def test_storefront_login_returns_the_admin_role_and_session(guest):
    res = guest.post(
        "/api/login",
        json={"username": config.admin_username(), "password": config.admin_password()},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["role"] == "admin"
    assert data["username"] == config.admin_username()
    admin_page = guest.get("/admin")
    assert admin_page.status_code == 200
    assert 'href="/#/home"' in admin_page.text
    assert 'href="/staff/shop"' not in admin_page.text


def test_storefront_login_rejects_a_wrong_password(guest):
    res = guest.post(
        "/api/login",
        json={"username": config.admin_username(), "password": "not-the-password"},
    )
    assert res.status_code == 401
    assert "Wrong" in res.json()["error"]


def test_storefront_login_creates_an_unknown_customer_account(guest):
    res = guest.post(
        "/api/login",
        json={"username": "newstorefrontuser", "password": "secret123"},
    )
    assert res.status_code == 200
    assert res.json()["role"] == "customer"


def test_upload_payment_screenshot_saves_and_serves_the_image(guest):
    res = guest.post(
        "/api/payment-screenshots",
        files={"file": ("paid.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert res.status_code == 200
    url = res.json()["url"]
    assert url.startswith("/static/img/payments/") and url.endswith(".png")
    path = Path(UPLOADS_DIR) / url.rsplit("/", 1)[1]
    try:
        assert path.read_bytes() == b"\x89PNG\r\n\x1a\nfake"
        assert guest.get(url).status_code == 200
    finally:
        path.unlink(missing_ok=True)


def test_upload_payment_screenshot_rejects_wrong_type_and_empty_or_large_file(guest):
    wrong = guest.post(
        "/api/payment-screenshots",
        files={"file": ("paid.txt", b"hello", "text/plain")},
    )
    assert wrong.status_code == 400

    empty = guest.post(
        "/api/payment-screenshots",
        files={"file": ("paid.png", b"", "image/png")},
    )
    assert empty.status_code == 400

    big = guest.post(
        "/api/payment-screenshots",
        files={"file": ("paid.png", b"x" * (5 * 1024 * 1024 + 1), "image/png")},
    )
    assert big.status_code == 413
