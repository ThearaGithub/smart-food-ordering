"""Storefront catalogue in the database and admin dish CRUD."""

from __future__ import annotations

from app import db

DISH = {
    "name": "Admin Test Noodles",
    "description": "Fresh noodles added from the admin dashboard.",
    "category": "Mains",
    "price": "4.25",
    "calories": "520",
    "tags": "noodles,new",
    "image": "/static/img/dishes/grilled-chicken-rice.jpg",
    "delivery_mins": "18",
    "distance_km": "1.2",
    "is_new": "1",
    "available": "1",
}


def _storefront_store_id(conn) -> int:
    row = conn.execute(
        "SELECT id FROM restaurants WHERE source = 'storefront' ORDER BY id LIMIT 1"
    ).fetchone()
    return int(row["id"])


def test_storefront_catalogue_is_seeded_in_the_database(guest):
    res = guest.get("/api/storefront/catalogue")
    assert res.status_code == 200
    stores = res.json()["stores"]
    assert len(stores) == 14
    assert sum(len(store["items"]) for store in stores) == 80
    new_items = [item for store in stores for item in store["items"] if item["isNew"]]
    assert len(new_items) == 3
    with db.session() as conn:
        assert conn.execute(
            "SELECT COUNT(*) AS n FROM items WHERE source = 'storefront'"
        ).fetchone()["n"] == 80
        assert conn.execute(
            "SELECT COUNT(*) AS n FROM restaurants WHERE source = 'storefront'"
        ).fetchone()["n"] == 14


def test_storefront_shell_defaults_to_light_and_has_new_tab(guest):
    html = guest.get("/").text
    assert 'if (saved.theme === "dark")' in html
    assert "prefers-color-scheme" not in html.split("</script>", 1)[0]
    js = guest.get("/js/app.js").text
    assert 'data-filter="dishes"' in js
    assert 'api/storefront/catalogue' in js
    assert 'class="upload-box"' in js
    assert 'class="item-open" href="#/product/${store.id}/${item.id}"' in js
    assert 'dishes.slice(0, 8)' not in js


def test_admin_added_dish_appears_in_new_section(admin_client, conn):
    store_id = _storefront_store_id(conn)
    page = admin_client.get("/admin/items/new")
    assert page.status_code == 200
    assert 'action="/admin/items/new"' in page.text
    done = admin_client.post(
        "/admin/items/new",
        data={**DISH, "restaurant_id": str(store_id)},
        follow_redirects=False,
    )
    assert done.status_code == 303
    with db.session() as conn:
        row = conn.execute(
            "SELECT * FROM items WHERE name = ?", (DISH["name"],)
        ).fetchone()
        assert row["source"] == "storefront"
        assert row["is_new"] == 1
        assert row["price_cents"] == 425
        assert row["calories"] == 520
        item_id = int(row["id"])

    catalogue = admin_client.get("/api/storefront/catalogue").json()["stores"]
    found = [
        item
        for store in catalogue
        for item in store["items"]
        if item["name"] == DISH["name"]
    ]
    assert len(found) == 1
    assert found[0]["isNew"] is True
    assert found[0]["price"] == 425
    assert found[0]["calories"] == 520


def test_admin_edits_and_deletes_a_dish(admin_client, conn):
    store_id = _storefront_store_id(conn)
    admin_client.post("/admin/items/new", data={**DISH, "restaurant_id": str(store_id)})
    row = conn.execute("SELECT id FROM items WHERE name = ?", (DISH["name"],)).fetchone()
    item_id = int(row["id"])

    edit_page = admin_client.get(f"/admin/items/{item_id}/edit")
    assert edit_page.status_code == 200
    assert DISH["name"] in edit_page.text
    updated = {
        **DISH,
        "name": "Renamed Noodles",
        "price": "5.50",
        "calories": "610",
        "is_new": "",
        "available": "1",
        "restaurant_id": str(store_id),
    }
    done = admin_client.post(
        f"/admin/items/{item_id}/edit", data=updated, follow_redirects=False
    )
    assert done.status_code == 303
    with db.session() as conn:
        after = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    assert after["name"] == "Renamed Noodles"
    assert after["price_cents"] == 550
    assert after["calories"] == 610
    assert after["is_new"] == 0

    removed = admin_client.post(
        f"/admin/items/{item_id}/delete", follow_redirects=False
    )
    assert removed.status_code == 303
    with db.session() as conn:
        assert db.get_item(conn, item_id) is None


def test_admin_delete_keeps_a_dish_with_order_history_hidden(admin_client, conn):
    with db.session() as conn:
        user_id = db.create_user(conn, "history-buyer", "secret123")
        customer_id = db.get_or_create_customer(conn, "history-buyer")
        order_id = db.create_order(
            conn,
            customer_id,
            [(int(conn.execute(
                "SELECT id FROM items WHERE name = 'Fish Amok'"
            ).fetchone()["id"]), 1)],
            delivery_address="Street 1",
            delivery_phone="012345678",
        )
        assert order_id > 0 and user_id > 0
        item_id = int(conn.execute(
            "SELECT id FROM items WHERE name = 'Fish Amok'"
        ).fetchone()["id"])
    res = admin_client.post(
        f"/admin/items/{item_id}/delete", follow_redirects=False
    )
    assert res.status_code == 303
    assert res.headers["location"] == "/admin?error=history"
    with db.session() as conn:
        row = db.get_item(conn, item_id)
        assert row is not None
        assert row["available"] == 0


def test_admin_item_pages_require_admin_and_validate_input(client, admin_client, conn):
    assert client.get("/admin/items/new").status_code == 403
    assert client.post("/admin/items/new", data=DISH).status_code == 403
    store_id = _storefront_store_id(conn)
    bad = admin_client.post(
        "/admin/items/new",
        data={**DISH, "name": "", "restaurant_id": str(store_id)},
    )
    assert bad.status_code == 200
    assert "Enter a dish name." in bad.text
    missing_store = admin_client.post(
        "/admin/items/new", data={**DISH, "restaurant_id": "999999"}
    )
    assert missing_store.status_code == 200
    assert "Choose a store for the dish." in missing_store.text
    assert admin_client.get("/admin/items/999999/edit").status_code == 404
    assert admin_client.post("/admin/items/999999/edit", data=DISH).status_code == 404


def test_admin_dashboard_has_charts_and_crud_controls(admin_client):
    page = admin_client.get("/admin")
    assert page.status_code == 200
    assert "Orders by status" in page.text
    assert "Revenue, last 7 days" in page.text
    assert "Top dishes by quantity" in page.text
    assert 'href="/admin/items/new"' in page.text
    assert 'action="/admin/items/' in page.text
    with db.session() as conn:
        item_id = int(conn.execute("SELECT id FROM items LIMIT 1").fetchone()["id"])
    assert f'href="/admin/items/{item_id}/edit"' in page.text


def test_admin_dashboard_charts_reflect_orders(admin_client, conn):
    with db.session() as conn:
        customer = conn.execute(
            "INSERT INTO customers (name) VALUES (?) RETURNING id", ("chart-buyer",)
        ).fetchone()
        item_id = int(conn.execute(
            "SELECT id FROM items WHERE name = 'Fish Amok'"
        ).fetchone()["id"])
        db.create_order(
            conn,
            int(customer["id"]),
            [(item_id, 2)],
            delivery_address="Street 1",
            delivery_phone="012345678",
        )
    page = admin_client.get("/admin")
    assert "Fish Amok" in page.text
    with db.session() as conn:
        days = db.admin_revenue_days(conn)
    assert len(days) == 7
    assert sum(day["orders"] for day in days) >= 1
    assert sum(day["revenue_cents"] for day in days) > 0
