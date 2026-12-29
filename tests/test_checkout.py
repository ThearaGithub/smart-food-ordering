from fastapi.testclient import TestClient

from app import db
from app.main import app

DELIVERY = {"address": "12 Street 271, Phnom Penh", "phone": "012 345 678"}


def order(client, item_id, quantity=1, payment_method="ACLEDA", **delivery):
    data = {**DELIVERY, **delivery}
    client.post("/staff/cart/add", data={"item_id": item_id, "quantity": quantity}, follow_redirects=True)
    return client.post(
        "/staff/checkout",
        data={"payment_method": payment_method, **data},
        follow_redirects=True,
    )


def test_checkout_creates_order_and_clears_cart(client, ids):
    page = order(client, ids("Lok Lak Beef"))
    assert page.status_code == 200
    assert "placed" in page.text
    assert "Lok Lak Beef" in page.text
    assert "Your cart is empty" in client.get("/staff/cart").text


def test_order_shows_the_delivery_details(client, ids):
    page = order(client, ids("Lok Lak Beef"))
    assert "12 Street 271, Phnom Penh" in page.text
    assert "012345678" in page.text


def test_cart_asks_no_name(client, ids):
    client.post("/staff/cart/add", data={"item_id": ids("Lok Lak Beef"), "quantity": 1}, follow_redirects=True)
    page = client.get("/staff/cart")
    assert "Your name" not in page.text
    assert 'name="name"' not in page.text
    assert 'action="/staff/payment"' in page.text


def test_payment_page_lists_methods(client, ids):
    client.post("/staff/cart/add", data={"item_id": ids("Lok Lak Beef"), "quantity": 1}, follow_redirects=True)
    page = client.get("/staff/payment")
    assert page.status_code == 200
    assert "Payment method" in page.text
    assert 'name="payment_method"' in page.text
    assert "ACLEDA" in page.text
    assert "ABA KHQR" in page.text
    assert "$5.50" in page.text
    assert page.text.count('class="pay-icon') == 5
    assert "/static/img/icons/ACLEDA.png" in page.text
    assert 'name="address"' in page.text
    assert 'name="phone"' in page.text


def test_payment_page_has_demo_qr_without_a_pay_now_link(client, ids):
    client.post("/staff/cart/add", data={"item_id": ids("Lok Lak Beef"), "quantity": 1}, follow_redirects=True)
    page = client.get("/staff/payment")
    assert "/static/img/pay-qr.png" in page.text
    assert 'id="payDemoBtn"' not in page.text
    assert "youtube.com" not in page.text
    assert "Pay now" not in page.text
    assert "Continue and place order" in page.text


def test_payment_page_with_empty_cart_goes_to_cart(client):
    page = client.get("/staff/payment", follow_redirects=True)
    assert "Your cart is empty" in page.text


def test_checkout_needs_a_delivery_address(client, ids):
    client.post("/staff/cart/add", data={"item_id": ids("Lok Lak Beef"), "quantity": 1}, follow_redirects=True)
    page = client.post(
        "/staff/checkout",
        data={"payment_method": "ACLEDA", "address": " ", "phone": "012345678"},
        follow_redirects=True,
    )
    assert "Enter a delivery address." in page.text
    assert "No orders yet" in client.get("/staff/orders").text
    assert "Lok Lak Beef" in client.get("/staff/cart").text


def test_checkout_needs_a_valid_phone(client, ids):
    client.post("/staff/cart/add", data={"item_id": ids("Lok Lak Beef"), "quantity": 1}, follow_redirects=True)
    page = client.post(
        "/staff/checkout",
        data={"payment_method": "ACLEDA", "address": "12 Street 271", "phone": "12"},
        follow_redirects=True,
    )
    assert "Enter a valid phone number." in page.text
    assert "No orders yet" in client.get("/staff/orders").text


def test_order_saves_and_shows_payment_method(client, ids):
    page = order(client, ids("Lok Lak Beef"), 1, payment_method="ABA KHQR")
    assert "payment ABA KHQR" in page.text


def test_checkout_needs_a_known_payment_method(client, ids):
    client.post("/staff/cart/add", data={"item_id": ids("Lok Lak Beef"), "quantity": 1}, follow_redirects=True)
    page = client.post(
        "/staff/checkout",
        data={"payment_method": "Barter", **DELIVERY},
        follow_redirects=True,
    )
    assert "Choose a payment method." in page.text
    assert "No orders yet" in client.get("/staff/orders").text
    assert "Lok Lak Beef" in client.get("/staff/cart").text


def test_order_totals_are_computed_server_side(client, ids):
    page = order(client, ids("Lok Lak Beef"), 2)
    assert "$11.00 &middot; 1400 kcal" in page.text


def test_order_appears_in_history(client, ids):
    order(client, ids("Fish Amok"), 1)
    page = client.get("/staff/orders")
    assert "Fish Amok" not in page.text  # list shows totals, not lines
    assert "placed" in page.text
    assert "$5.00" in page.text


def test_history_is_per_account(client, ids):
    order(client, ids("Fish Amok"))
    with db.session() as conn:
        db.create_user(conn, "098765432", "secret123")
    with TestClient(app) as other:
        page = other.get("/staff/shop")
        other.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
        other.post(
            "/staff/login",
            data={"username": "098765432", "password": "secret123"},
        )
        assert "No orders yet" in other.get("/staff/orders").text


def test_orders_under_this_account_when_never_ordered(client):
    assert "No orders yet" in client.get("/staff/orders").text


def test_empty_cart_cannot_be_checked_out(client):
    page = client.post("/staff/checkout", data={"payment_method": "ACLEDA"}, follow_redirects=True)
    assert "Your cart is empty" in page.text
    assert "No orders yet" in client.get("/staff/orders").text


def test_unavailable_item_blocks_checkout(client, ids, conn):
    beef = ids("Lok Lak Beef")
    client.post("/staff/cart/add", data={"item_id": beef, "quantity": 1}, follow_redirects=True)
    conn.execute("UPDATE items SET available = 0 WHERE id = ?", (beef,))
    conn.commit()
    response = client.post(
        "/staff/checkout",
        data={"payment_method": "ACLEDA", **DELIVERY},
        follow_redirects=False,
    )
    assert response.status_code == 409


def test_unknown_order_returns_404(client):
    page = client.get("/staff/orders/9999")
    assert page.status_code == 404
    assert "Page not found" in page.text
    assert "text/html" in page.headers["content-type"]
    assert "Back to menu" in page.text


def test_another_customer_cannot_open_my_order(client, ids):
    order(client, ids("Fish Amok"))
    with db.session() as conn:
        row = conn.execute("SELECT id FROM orders ORDER BY id DESC LIMIT 1").fetchone()
        db.create_user(conn, "098765432", "secret123")
    with TestClient(app) as other:
        page = other.get("/staff/shop")
        other.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
        other.post("/staff/login", data={"username": "098765432", "password": "secret123"})
        page = other.get(f"/staff/orders/{row['id']}")
        assert page.status_code == 404
        assert "Fish Amok" not in page.text
        page = other.post(f"/staff/orders/{row['id']}/reorder", follow_redirects=False)
        assert page.status_code == 404


def test_admin_can_open_any_order(admin_client, client, ids):
    page = order(client, ids("Fish Amok"))
    with db.session() as conn:
        row = conn.execute("SELECT id FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    admin_page = admin_client.get(f"/staff/orders/{row['id']}")
    assert admin_page.status_code == 200
    assert "Fish Amok" in admin_page.text


def test_order_again_puts_the_lines_back_in_the_cart(client, ids):
    beef = ids("Lok Lak Beef")
    client.post("/staff/cart/add", data={"item_id": beef, "quantity": 2}, follow_redirects=True)
    placed = client.post(
        "/staff/checkout",
        data={"payment_method": "ACLEDA", **DELIVERY},
        follow_redirects=False,
    )
    order_url = placed.headers["location"]
    assert client.get(order_url).status_code == 200
    assert "Order again" in client.get(order_url).text
    page = client.post(f"{order_url}/reorder", follow_redirects=True)
    assert "Lok Lak Beef" in page.text
    assert "2 items" in page.text
    assert "$11.00" in page.text


def test_order_again_skips_unavailable_items(client, ids, conn):
    beef = ids("Lok Lak Beef")
    tea = ids("Iced Green Tea")
    client.post("/staff/cart/add", data={"item_id": beef, "quantity": 1}, follow_redirects=True)
    client.post("/staff/cart/add", data={"item_id": tea, "quantity": 1}, follow_redirects=True)
    placed = client.post(
        "/staff/checkout",
        data={"payment_method": "ACLEDA", **DELIVERY},
        follow_redirects=False,
    )
    order_url = placed.headers["location"]
    conn.execute("UPDATE items SET available = 0 WHERE id = ?", (beef,))
    conn.commit()
    page = client.post(f"{order_url}/reorder", follow_redirects=True)
    assert "Iced Green Tea" in page.text
    assert "Lok Lak Beef" not in page.text


def test_admin_lists_orders_and_toggles_availability(admin_client, ids):
    order(admin_client, ids("Mango Sticky Rice"), 1)
    admin = admin_client.get("/admin")
    assert admin.status_code == 200
    assert "admin" in admin.text

    mango = ids("Mango Sticky Rice")
    admin_client.post(f"/admin/items/{mango}/availability", data={"available": 0}, follow_redirects=True)
    assert "Mango Sticky Rice" not in admin_client.get("/staff/shop").text

    admin_client.post(f"/admin/items/{mango}/availability", data={"available": 1}, follow_redirects=True)
    assert "Mango Sticky Rice" in admin_client.get("/staff/shop").text


def test_promo_code_lowers_the_total(client, ids):
    beef = ids("Lok Lak Beef")
    client.post("/staff/cart/add", data={"item_id": beef, "quantity": 1}, follow_redirects=True)
    page = client.post("/staff/payment/promo", data={"code": "save5"}, follow_redirects=True)
    assert "$0.50 off" in page.text
    assert "$5.00" in page.text
    placed = client.post(
        "/staff/checkout",
        data={"payment_method": "ACLEDA", **DELIVERY},
        follow_redirects=True,
    )
    assert "Promo <strong>SAVE5</strong> saved $0.50" in placed.text
    assert "$5.00 &middot;" in placed.text


def test_percent_promo_unknown_code_and_removal(client, ids):
    beef = ids("Lok Lak Beef")
    client.post("/staff/cart/add", data={"item_id": beef, "quantity": 1}, follow_redirects=True)
    page = client.post("/staff/payment/promo", data={"code": "SAVE10"}, follow_redirects=True)
    assert "10% off" in page.text
    assert "$4.95" in page.text
    bad = client.post("/staff/payment/promo", data={"code": "NOPE"}, follow_redirects=True)
    assert "That promo code is not valid." in bad.text
    cleared = client.post("/staff/payment/promo", data={"code": ""}, follow_redirects=True)
    assert "$5.50" in cleared.text
    assert "10% off" not in cleared.text


def test_order_status_changes_only_by_admin(admin_client, client, ids):
    order(client, ids("Fish Amok"))
    with db.session() as conn:
        row = conn.execute("SELECT id FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    url = f"/staff/orders/{row['id']}"
    assert client.post(
        f"/admin/orders/{row['id']}/status",
        data={"status": "preparing", "next": url},
        follow_redirects=False,
    ).status_code == 403
    done = admin_client.post(
        f"/admin/orders/{row['id']}/status",
        data={"status": "delivering", "next": url},
        follow_redirects=True,
    )
    assert "status <span class=\"status\">Delivering</span>" in done.text
    assert "Delivering" in client.get(url).text
    assert "Delivering" in client.get("/staff/orders").text
    arrived = admin_client.post(
        f"/admin/orders/{row['id']}/status",
        data={"status": "arrived", "next": url},
        follow_redirects=True,
    )
    assert "status <span class=\"status\">Arrived</span>" in arrived.text


def test_order_status_rejects_unknown_status(admin_client, client, ids):
    order(client, ids("Fish Amok"))
    with db.session() as conn:
        row = conn.execute("SELECT id FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    page = admin_client.post(
        f"/admin/orders/{row['id']}/status",
        data={"status": "lost in space", "next": "/admin"},
        follow_redirects=True,
    )
    assert page.status_code == 400
    assert "Choose a valid order status." in page.text
    missing = admin_client.post(
        "/admin/orders/9999/status",
        data={"status": "preparing", "next": "/admin"},
        follow_redirects=True,
    )
    assert missing.status_code == 404


def test_order_page_lists_status_steps(client, ids):
    page = order(client, ids("Fish Amok"))
    assert "status-steps" in page.text
    for step in ("Order placed", "Preparing", "Delivering", "Arrived"):
        assert step in page.text
