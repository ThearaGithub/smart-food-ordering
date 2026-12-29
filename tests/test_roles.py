import pytest
from fastapi.testclient import TestClient

from app import config, db
from app.main import app

DELIVERY = {"address": "12 Street 271, Phnom Penh", "phone": "012 345 678"}
PROFILE = {
    "name": "Khmer Garden",
    "cuisine": "Khmer fusion",
    "image": "/static/img/dishes/papaya-salad.jpg",
    "delivery_mins": "25",
    "distance_km": "1.5",
}
DISH = {
    "name": "Fish Soup",
    "category": "Specials",
    "description": "Clear fish soup with herbs",
    "price": "3.75",
    "calories": "320",
    "tags": "Soup, Fish",
    "image": "/static/img/dishes/fish-amok.jpg",
    "delivery_mins": "20",
    "distance_km": "1.2",
}


def place_order(client, item_id, quantity=1):
    client.post("/staff/cart/add", data={"item_id": item_id, "quantity": quantity})
    return client.post(
        "/staff/checkout",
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
    page = staff.get("/staff/shop")
    staff.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
    staff.post("/staff/login", data={"username": username, "password": password})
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
        restaurants = conn.execute(
            "SELECT COUNT(*) AS n FROM restaurants WHERE source = 'shop'"
        ).fetchone()["n"]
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
            "SELECT COUNT(*) AS n FROM items"
            " WHERE restaurant_id IS NULL AND source = 'shop'"
        ).fetchone()["n"]
    assert unlinked == 0


def test_owner_page_shows_only_its_restaurant(owner_client, ids):
    page = owner_client.get("/owner")
    assert page.status_code == 200
    assert "Khmer Kitchen" in page.text
    assert "Fish Amok" in page.text
    assert "Papaya Salad" in page.text
    assert "Lok Lak Beef" not in page.text
    menu_nav = owner_client.get("/staff/shop").text
    assert 'href="/owner"' in menu_nav
    assert 'href="/admin"' not in menu_nav


def test_owner_hides_and_shows_an_own_dish(owner_client, ids):
    fish = ids("Fish Amok")
    beef = ids("Lok Lak Beef")
    owner_client.post(f"/owner/items/{fish}/availability", data={"available": 0})
    assert "Fish Amok" not in owner_client.get("/staff/shop").text
    owner_client.post(f"/owner/items/{fish}/availability", data={"available": 1})
    assert "Fish Amok" in owner_client.get("/staff/shop").text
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
    assert "Preparing" in done.text
    assert "Preparing" in client.get(f"/staff/orders/{order_id}").text
    forbidden = owner_client.post(
        f"/owner/orders/{order_id}/status",
        data={"status": "arrived"},
        follow_redirects=True,
    )
    assert forbidden.status_code == 400
    assert "The restaurant can set Preparing or Delivering only." in forbidden.text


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
        "/delivery/orders/1/arrived", follow_redirects=False
    ).status_code == 403
    assert client.get("/owner/items/new").status_code == 403
    assert client.post("/owner/profile", data=PROFILE).status_code == 403
    assert client.post("/owner/items/new", data=DISH).status_code == 403
    assert 'href="/owner"' not in client.get("/staff/shop").text
    assert 'href="/delivery"' not in client.get("/staff/shop").text
    with TestClient(app) as guest:
        page = guest.get("/owner", follow_redirects=False)
        assert page.status_code == 303
        assert page.headers["location"] == "/login"
        landing = guest.get("/login", follow_redirects=False)
        assert landing.status_code == 303
        assert landing.headers["location"] == "/#/profile"


def test_owner_and_delivery_cannot_open_each_other_pages(owner_client):
    delivery = login_as(config.delivery_username(), config.delivery_password())
    try:
        assert owner_client.get("/delivery").status_code == 403
        assert delivery.get("/owner").status_code == 403
        assert delivery.get("/owner/items/new").status_code == 403
        assert delivery.get("/admin").status_code == 403
        assert 'href="/delivery"' in delivery.get("/staff/shop").text
        assert 'href="/owner"' in owner_client.get("/staff/shop").text
    finally:
        delivery.__exit__(None, None, None)


def test_delivery_lists_and_delivers_delivering_orders(client, delivery_client, ids):
    place_order(client, ids("Fish Amok"))
    order_id = latest_order_id()
    empty = delivery_client.get("/delivery")
    assert "No orders are being delivered right now." in empty.text
    with db.session() as conn:
        db.set_order_status(conn, order_id, "delivering")
    listed = delivery_client.get("/delivery")
    assert f"Order #{order_id}" in listed.text
    assert "Fish Amok" in listed.text
    assert "12 Street 271, Phnom Penh" in listed.text
    assert "012345678" in listed.text
    assert "Mark arrived" in listed.text
    done = delivery_client.post(
        f"/delivery/orders/{order_id}/arrived", follow_redirects=True
    )
    assert done.status_code == 200
    assert "No orders are being delivered right now." in done.text
    assert "status <span class=\"status\">Arrived</span>" in client.get(
        f"/staff/orders/{order_id}"
    ).text
    again = delivery_client.post(
        f"/delivery/orders/{order_id}/arrived", follow_redirects=True
    )
    assert again.status_code == 400
    assert "This order is not being delivered yet." in again.text
    missing = delivery_client.post(
        "/delivery/orders/9999/arrived", follow_redirects=True
    )
    assert missing.status_code == 404


def test_owner_edits_restaurant_profile(owner_client):
    page = owner_client.get("/owner")
    assert 'action="/owner/profile"' in page.text
    assert 'value="Khmer Kitchen"' in page.text
    done = owner_client.post("/owner/profile", data=PROFILE, follow_redirects=True)
    assert done.status_code == 200
    assert "<h1>Khmer Garden</h1>" in done.text
    assert "Khmer fusion" in done.text
    assert "1.5 km" in done.text
    menu = owner_client.get("/staff/shop").text
    assert "Khmer Garden" in menu
    assert "Khmer Kitchen" not in menu
    assert "Khmer fusion" in menu
    db.init_db()
    with db.session() as conn:
        names = [
            row["name"]
            for row in conn.execute(
                "SELECT name FROM restaurants WHERE source = 'shop' ORDER BY id"
            )
        ]
    assert len(names) == 8
    assert "Khmer Garden" in names
    assert "Khmer Kitchen" not in names


def test_owner_rejects_bad_profile_input(owner_client):
    empty = owner_client.post("/owner/profile", data={**PROFILE, "name": ""})
    assert empty.status_code == 200
    assert "Enter a restaurant name." in empty.text
    taken = owner_client.post(
        "/owner/profile", data={**PROFILE, "name": "Lok Lak House"}
    )
    assert "Another restaurant already uses that name." in taken.text
    bad_mins = owner_client.post(
        "/owner/profile", data={**PROFILE, "delivery_mins": "0"}
    )
    assert "Enter delivery time from 1 to 240 minutes." in bad_mins.text
    bad_photo = owner_client.post(
        "/owner/profile", data={**PROFILE, "image": "https://evil.test/x.jpg"}
    )
    assert "Choose a profile photo from the list." in bad_photo.text
    with db.session() as conn:
        restaurant = conn.execute(
            "SELECT * FROM restaurants WHERE owner_user_id IS NOT NULL"
        ).fetchone()
    assert restaurant["name"] == "Khmer Kitchen"
    assert restaurant["delivery_mins"] == 20


def test_owner_adds_a_dish_for_sale(owner_client):
    form = owner_client.get("/owner/items/new")
    assert form.status_code == 200
    assert "Add a dish" in form.text
    done = owner_client.post("/owner/items/new", data=DISH, follow_redirects=True)
    assert done.status_code == 200
    assert "Fish Soup" in done.text
    menu = owner_client.get("/staff/shop").text
    assert "Fish Soup" in menu
    assert "Specials" in menu
    with db.session() as conn:
        row = conn.execute(
            "SELECT * FROM items WHERE name = ?", ("Fish Soup",)
        ).fetchone()
        kitchen = conn.execute(
            "SELECT id FROM restaurants WHERE name = ?", ("Khmer Kitchen",)
        ).fetchone()
    assert row["price_cents"] == 375
    assert row["calories"] == 320
    assert row["tags"] == "soup,fish"
    assert row["available"] == 1
    assert row["restaurant_id"] == kitchen["id"]
    assert owner_client.get(f"/staff/items/{row['id']}").status_code == 200


def test_owner_rejects_bad_dish_input(owner_client):
    bad_price = owner_client.post(
        "/owner/items/new", data={**DISH, "price": "abc"}
    )
    assert bad_price.status_code == 200
    assert "Enter a price between $0.01 and $1000." in bad_price.text
    missing = owner_client.post("/owner/items/new", data={**DISH, "name": ""})
    assert "Enter a dish name." in missing.text
    bad_image = owner_client.post(
        "/owner/items/new", data={**DISH, "image": "https://evil.test/x.jpg"}
    )
    assert "Choose a dish photo from the list." in bad_image.text
    with db.session() as conn:
        count = conn.execute(
            "SELECT COUNT(*) AS n FROM items WHERE name = ?", (DISH["name"],)
        ).fetchone()["n"]
    assert count == 0


def test_owner_edits_an_own_dish(owner_client, ids):
    fish = ids("Fish Amok")
    form = owner_client.get(f"/owner/items/{fish}/edit")
    assert form.status_code == 200
    assert "Edit Fish Amok" in form.text
    assert 'value="Fish Amok"' in form.text
    assert 'value="5.00"' in form.text
    updated = {
        **DISH,
        "name": "Fish Amok Special",
        "category": "Mains",
        "description": "New recipe",
        "price": "6.25",
        "calories": "480",
        "tags": "curry,fish",
        "image": "/static/img/dishes/fish-amok.jpg",
        "delivery_mins": "22",
        "distance_km": "1.4",
    }
    done = owner_client.post(
        f"/owner/items/{fish}/edit", data=updated, follow_redirects=True
    )
    assert done.status_code == 200
    assert "Fish Amok Special" in done.text
    assert "Fish Amok Special" in owner_client.get("/staff/shop").text
    with db.session() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (fish,)).fetchone()
    assert row["name"] == "Fish Amok Special"
    assert row["price_cents"] == 625
    assert row["calories"] == 480
    assert row["description"] == "New recipe"
    assert row["delivery_mins"] == 22
    assert row["distance_m"] == 1400
    bad = owner_client.post(
        f"/owner/items/{fish}/edit", data={**updated, "name": ""}
    )
    assert bad.status_code == 200
    assert "Enter a dish name." in bad.text
    with db.session() as conn:
        name = conn.execute(
            "SELECT name FROM items WHERE id = ?", (fish,)
        ).fetchone()["name"]
    assert name == "Fish Amok Special"


def test_owner_cannot_edit_another_restaurants_dish(owner_client, ids):
    beef = ids("Lok Lak Beef")
    assert owner_client.get(f"/owner/items/{beef}/edit").status_code == 404
    assert owner_client.post(
        f"/owner/items/{beef}/edit", data=DISH
    ).status_code == 404
    assert owner_client.get("/owner/items/9999/edit").status_code == 404
