import pytest
from fastapi.testclient import TestClient

from app import config, db
from app.main import app

DELIVERY = {"address": "12 Street 271, Phnom Penh", "phone": "012 345 678"}


def place_order(client, item_id, quantity=1):
    client.post("/cart/add", data={"item_id": item_id, "quantity": quantity})
    return client.post(
        "/checkout",
        data={"payment_method": "ACLEDA", **DELIVERY},
        follow_redirects=True,
    )


def latest_order_id():
    with db.session() as conn:
        row = conn.execute("SELECT id FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    return int(row["id"])


def login_as(username, password):
    """A TestClient already logged in with the given demo staff account."""
    staff = TestClient(app)
    staff.__enter__()
    page = staff.get("/")
    staff.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
    staff.post("/login", data={"phone": username, "password": password})
    return staff


@pytest.fixture()
def owner_client(client):
    """An owner client on the same freshly seeded database."""
    staff = login_as(config.owner_username(), config.owner_password())
    yield staff
    staff.__exit__(None, None, None)


@pytest.fixture()
def delivery_client(client):
    """A delivery client on the same freshly seeded database."""
    staff = login_as(config.delivery_username(), config.delivery_password())
    yield staff
    staff.__exit__(None, None, None)


def test_seeded_owner_and_delivery_accounts_and_restaurants():
    db.init_db(force=True)
    with db.session() as conn:
        roles = {
            row["username"]: row["role"]
            for row in conn.execute("SELECT username, role FROM users")
        }
        assert roles[config.owner_username()] == "owner"
        assert roles[config.delivery_username()] == "delivery"
        assert roles[config.admin_username()] == "admin"
        restaurants = conn.execute("SELECT COUNT(*) AS n FROM restaurants").fetchone()["n"]
        assert restaurants == 8
        unlinked = conn.execute(
            "SELECT COUNT(*) AS n FROM items WHERE restaurant_id IS NULL"
        ).fetchone()["n"]
        assert unlinked == 0
        kitchen = conn.execute(
            "SELECT * FROM restaurants WHERE name = ?", ("Khmer Kitchen",)
        ).fetchone()
        owner = db.get_user_by_username(conn, config.owner_username())
        assert kitchen["owner_user_id"] == owner["id"]


def test_migration_backfills_restaurant_links():
    db.init_db(force=True)
    with db.session() as conn:
        conn.execute("UPDATE items SET restaurant_id = NULL")
    db.init_db()
    with db.session() as conn:
        unlinked = conn.execute(
            "SELECT COUNT(*) AS n FROM items WHERE restaurant_id IS NULL"
        ).fetchone()["n"]
    assert unlinked == 0


def test_owner_page_shows_only_its_restaurant(owner_client, ids):
    page = owner_client.get("/owner")
    assert page.status_code == 200
    assert "Khmer Kitchen" in page.text
    assert "Fish Amok" in page.text
    assert "Papaya Salad" in page.text
    assert "Lok Lak Beef" not in page.text
    menu_nav = owner_client.get("/").text
    assert 'href="/owner"' in menu_nav
    assert 'href="/admin"' not in menu_nav


def test_owner_hides_and_shows_an_own_dish(owner_client, ids):
    fish = ids("Fish Amok")
    beef = ids("Lok Lak Beef")
    owner_client.post(f"/owner/items/{fish}/availability", data={"available": 0})
    assert "Fish Amok" not in owner_client.get("/").text
    owner_client.post(f"/owner/items/{fish}/availability", data={"available": 1})
    assert "Fish Amok" in owner_client.get("/").text
    assert owner_client.post(
        f"/owner/items/{beef}/availability", data={"available": 0}
    ).status_code == 404


def test_owner_changes_status_of_an_order_with_own_dish(client, owner_client, ids):
    place_order(client, ids("Fish Amok"))
    order_id = latest_order_id()
    page = owner_client.get("/owner")
    assert f"#{order_id}" in page.text
    assert "Fish Amok" in page.text
    done = owner_client.post(
        f"/owner/orders/{order_id}/status",
        data={"status": "preparing"},
        follow_redirects=True,
    )
    assert done.status_code == 200
    assert "preparing" in done.text
    assert "preparing" in client.get(f"/orders/{order_id}").text
    forbidden = owner_client.post(
        f"/owner/orders/{order_id}/status",
        data={"status": "delivered"},
        follow_redirects=True,
    )
    assert forbidden.status_code == 400
    assert "The restaurant can set preparing or on the way only." in forbidden.text


def test_owner_cannot_change_an_order_without_own_dish(client, owner_client, ids):
    place_order(client, ids("Lok Lak Beef"))
    order_id = latest_order_id()
    page = owner_client.post(
        f"/owner/orders/{order_id}/status",
        data={"status": "preparing"},
        follow_redirects=True,
    )
    assert page.status_code == 404
    missing = owner_client.post(
        "/owner/orders/9999/status",
        data={"status": "preparing"},
        follow_redirects=True,
    )
    assert missing.status_code == 404


def test_customer_and_guest_cannot_open_staff_pages(client):
    assert client.get("/owner").status_code == 403
    assert client.get("/delivery").status_code == 403
    assert client.post(
        "/delivery/orders/1/delivered", follow_redirects=False
    ).status_code == 403
    assert 'href="/owner"' not in client.get("/").text
    assert 'href="/delivery"' not in client.get("/").text
    with TestClient(app) as guest:
        page = guest.get("/owner", follow_redirects=False)
        assert page.status_code == 303
        assert page.headers["location"] == "/login"


def test_owner_and_delivery_cannot_open_each_other_pages(owner_client):
    delivery = login_as(config.delivery_username(), config.delivery_password())
    try:
        assert owner_client.get("/delivery").status_code == 403
        assert delivery.get("/owner").status_code == 403
        assert delivery.get("/admin").status_code == 403
        assert 'href="/delivery"' in delivery.get("/").text
        assert 'href="/owner"' in owner_client.get("/").text
    finally:
        delivery.__exit__(None, None, None)


def test_delivery_lists_and_delivers_on_the_way_orders(client, delivery_client, ids):
    place_order(client, ids("Fish Amok"))
    order_id = latest_order_id()
    empty = delivery_client.get("/delivery")
    assert "No orders are on the way right now." in empty.text
    with db.session() as conn:
        db.set_order_status(conn, order_id, "on the way")
    listed = delivery_client.get("/delivery")
    assert f"Order #{order_id}" in listed.text
    assert "Fish Amok" in listed.text
    assert "12 Street 271, Phnom Penh" in listed.text
    assert "012345678" in listed.text
    assert "Mark delivered" in listed.text
    done = delivery_client.post(
        f"/delivery/orders/{order_id}/delivered", follow_redirects=True
    )
    assert done.status_code == 200
    assert "No orders are on the way right now." in done.text
    assert "status <span class=\"status\">delivered</span>" in client.get(
        f"/orders/{order_id}"
    ).text
    again = delivery_client.post(
        f"/delivery/orders/{order_id}/delivered", follow_redirects=True
    )
    assert again.status_code == 400
    assert "This order is not on the way." in again.text
    missing = delivery_client.post(
        "/delivery/orders/9999/delivered", follow_redirects=True
    )
    assert missing.status_code == 404
