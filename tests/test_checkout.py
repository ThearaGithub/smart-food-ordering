def order(client, item_id, quantity=1, name="Sophea"):
    client.post("/cart/add", data={"item_id": item_id, "quantity": quantity}, follow_redirects=True)
    return client.post("/checkout", data={"name": name}, follow_redirects=True)


def test_checkout_creates_order_and_clears_cart(client, ids):
    page = order(client, ids("Lok Lak Beef"))
    assert page.status_code == 200
    assert "placed" in page.text
    assert "Lok Lak Beef" in page.text
    assert "Your cart is empty" in client.get("/cart").text


def test_order_totals_are_computed_server_side(client, ids):
    page = order(client, ids("Lok Lak Beef"), 2)
    assert "$11.00 &middot; 1400 kcal" in page.text


def test_order_appears_in_history(client, ids):
    order(client, ids("Fish Amok"), 1, name="Sophea")
    page = client.get("/orders")
    assert "Fish Amok" not in page.text  # list shows totals, not lines
    assert "placed" in page.text
    assert "$5.00" in page.text


def test_history_is_per_account(client, ids):
    order(client, ids("Fish Amok"))
    other = client.__class__(client.app)  # fresh session, same database
    other.post(
        "/signup",
        data={"username": "someone-else", "password": "secret123", "confirm": "secret123"},
    )
    assert "No orders yet" in other.get("/orders").text


def test_orders_under_this_account_when_never_ordered(client):
    assert "No orders yet" in client.get("/orders").text


def test_empty_cart_cannot_be_checked_out(client):
    page = client.post("/checkout", data={"name": "Sophea"}, follow_redirects=True)
    assert "Your cart is empty" in page.text
    assert "No orders yet" in client.get("/orders").text


def test_checkout_without_a_typed_name_uses_the_account(client, ids):
    page = order(client, ids("Iced Green Tea"), 1, name="")
    assert "placed" in page.text


def test_unavailable_item_blocks_checkout(client, ids, conn):
    beef = ids("Lok Lak Beef")
    client.post("/cart/add", data={"item_id": beef, "quantity": 1}, follow_redirects=True)
    conn.execute("UPDATE items SET available = 0 WHERE id = ?", (beef,))
    conn.commit()
    response = client.post("/checkout", data={"name": "Sophea"}, follow_redirects=False)
    assert response.status_code == 409


def test_unknown_order_returns_404(client):
    assert client.get("/orders/9999").status_code == 404


def test_admin_lists_orders_and_toggles_availability(admin_client, ids):
    order(admin_client, ids("Mango Sticky Rice"), 1, name="Dara")
    admin = admin_client.get("/admin")
    assert admin.status_code == 200
    assert "Dara" in admin.text

    mango = ids("Mango Sticky Rice")
    admin_client.post(f"/admin/items/{mango}/availability", data={"available": 0}, follow_redirects=True)
    assert "Mango Sticky Rice" not in admin_client.get("/").text

    admin_client.post(f"/admin/items/{mango}/availability", data={"available": 1}, follow_redirects=True)
    assert "Mango Sticky Rice" in admin_client.get("/").text
