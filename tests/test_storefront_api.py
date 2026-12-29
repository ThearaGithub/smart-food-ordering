import json
from pathlib import Path

from app import config, db
from app.main import UPLOADS_DIR

OLD_PUBLIC_PATHS = (
    "/menu",
    "/shop",
    "/items/1",
    "/cart",
    "/favorites",
    "/payment",
    "/orders",
    "/orders/1",
    "/login",
    "/reset",
    "/staff/shop",
    "/staff/items/1",
    "/staff/cart",
    "/staff/payment",
    "/staff/orders",
    "/staff/login",
    "/staff/reset",
    "/staff/favorites",
)
ORDER = {
    "name": "Test Customer",
    "phone": "012 345 678",
    "address": "12 Street 271, Phnom Penh",
    "payment": "ABA KHQR",
}


def first_storefront_item(conn):
    return conn.execute(
        "SELECT * FROM items WHERE source = 'storefront' AND available = 1"
        " ORDER BY id LIMIT 1"
    ).fetchone()


def test_old_ordering_pages_are_gone(guest):
    for path in OLD_PUBLIC_PATHS:
        res = guest.get(path, follow_redirects=False)
        assert res.status_code == 404, path
        assert "Today&rsquo;s menu" not in res.text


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


def test_login_locks_after_five_wrong_tries(guest):
    for _ in range(5):
        res = guest.post(
            "/api/login",
            json={"username": config.admin_username(), "password": "wrongpass"},
        )
        assert res.status_code == 401
    locked = guest.post(
        "/api/login",
        json={"username": config.admin_username(), "password": "wrongpass"},
    )
    assert locked.status_code == 429


def test_logout_clears_the_dashboard_session(guest):
    guest.post(
        "/api/login",
        json={"username": config.admin_username(), "password": config.admin_password()},
    )
    assert guest.get("/admin").status_code == 200
    out = guest.post("/logout", follow_redirects=False)
    assert out.status_code == 303
    assert out.headers["location"] == "/#/profile"
    assert guest.get("/admin", follow_redirects=False).status_code == 303


def test_storefront_order_is_saved_with_a_discount(client, conn):
    item = first_storefront_item(conn)
    res = client.post(
        "/api/storefront/orders",
        json={
            **ORDER,
            "payment": "Cash",
            "discount_cents": 100,
            "promo_code": "save5",
            "lines": [{"dbId": item["id"], "qty": 2, "choices": {}}],
        },
    )
    assert res.status_code == 201, res.text
    order_id = res.json()["id"]
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    assert order["status"] == "placed"
    assert order["total_cents"] == item["price_cents"] * 2 - 100
    assert order["discount_cents"] == 100
    assert order["promo_code"] == "SAVE5"
    assert order["delivery_phone"] == "012345678"
    assert order["delivery_address"] == ORDER["address"]
    assert order["payment_method"] == "Cash"
    line = conn.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchone()
    assert line["item_id"] == item["id"]
    assert line["quantity"] == 2
    assert line["unit_price_cents"] == item["price_cents"]
    customer = conn.execute(
        "SELECT * FROM customers WHERE id = ?", (order["customer_id"],)
    ).fetchone()
    assert customer["name"] == ORDER["name"]


def test_storefront_order_prices_the_chosen_option(client, conn):
    item = None
    choices = {}
    extra = 0
    rows = conn.execute(
        "SELECT * FROM items WHERE source = 'storefront' AND available = 1 ORDER BY id"
    ).fetchall()
    for row in rows:
        for group in json.loads(row["options_json"] or "[]"):
            for choice in group.get("choices", []):
                price = int(choice.get("price") or 0)
                if price > 0:
                    item = row
                    choices = {str(group["id"]): str(choice["id"])}
                    extra = price
                    break
            if item:
                break
        if item:
            break
    assert item is not None, "the storefront seed has a priced option"
    res = client.post(
        "/api/storefront/orders",
        json={
            **ORDER,
            "lines": [{"dbId": item["id"], "qty": 1, "choices": choices}],
        },
    )
    assert res.status_code == 201, res.text
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ?", (res.json()["id"],)
    ).fetchone()
    assert order["total_cents"] == item["price_cents"] + extra
    line = conn.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order["id"],)
    ).fetchone()
    assert line["unit_price_cents"] == item["price_cents"] + extra


def test_storefront_recommendations_return_storefront_dishes_with_reasons(client, conn):
    items = conn.execute(
        "SELECT id FROM items WHERE source = 'storefront' AND available = 1 ORDER BY id LIMIT 2"
    ).fetchall()
    in_cart = [int(row["id"]) for row in items]
    res = client.get(
        "/api/storefront/recommendations",
        params={"limit": 4, "items": ",".join(str(i) for i in in_cart)},
    )
    assert res.status_code == 200
    picks = res.json()["items"]
    assert len(picks) == 4
    assert all(pick["reason"] for pick in picks)
    detail = conn.execute(
        "SELECT i.source, i.available FROM items i WHERE i.id = ?", (picks[0]["dbId"],)
    ).fetchone()
    assert detail["source"] == "storefront"
    assert detail["available"] == 1
    assert picks[0]["dbId"] not in in_cart
    assert picks[0]["storeId"] and picks[0]["itemId"]


def test_storefront_order_rejects_bad_input_and_unavailable_items(client, conn):
    item = first_storefront_item(conn)
    line = [{"dbId": item["id"], "qty": 1, "choices": {}}]
    assert client.post(
        "/api/storefront/orders", json={**ORDER, "phone": "12", "lines": line}
    ).status_code == 400
    assert client.post(
        "/api/storefront/orders", json={**ORDER, "address": "x", "lines": line}
    ).status_code == 400
    assert client.post(
        "/api/storefront/orders", json={**ORDER, "lines": []}
    ).status_code == 400
    assert client.post(
        "/api/storefront/orders",
        json={**ORDER, "lines": [{"dbId": item["id"], "qty": 99, "choices": {}}]},
    ).status_code == 201
    with db.session() as write_conn:
        write_conn.execute("UPDATE items SET available = 0 WHERE id = ?", (item["id"],))
    gone = client.post("/api/storefront/orders", json={**ORDER, "lines": line})
    assert gone.status_code == 409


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
