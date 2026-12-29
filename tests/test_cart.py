def add(client, item_id, quantity=1, follow=True):
    return client.post(
        "/staff/cart/add", data={"item_id": item_id, "quantity": quantity}, follow_redirects=follow
    )


def test_add_to_cart_shows_count_and_totals(client, ids):
    add(client, ids("Lok Lak Beef"), 2)
    page = client.get("/staff/cart")
    assert page.status_code == 200
    assert "Lok Lak Beef" in page.text
    assert "1400 kcal" in page.text  # 700 kcal x 2
    assert "$11.00" in page.text  # $5.50 x 2


def test_add_with_fetch_header_returns_count_json(client, ids):
    beef = ids("Lok Lak Beef")
    res = client.post(
        "/staff/cart/add",
        data={"item_id": beef, "quantity": 2},
        headers={"X-Requested-With": "fetch"},
        follow_redirects=False,
    )
    assert res.status_code == 200
    assert res.json() == {"count": 2, "item_id": beef}
    assert "/static/js/cart.js" in client.get("/staff/shop").text


def test_cart_suggestion_cards_show_a_picture(client, ids):
    add(client, ids("Lok Lak Beef"))
    page = client.get("/staff/cart")
    assert "Suggested for this order" in page.text
    assert page.text.count('class="suggest-thumb"') >= 1


def test_cart_line_shows_small_dish_picture(client, ids):
    add(client, ids("Lok Lak Beef"))
    page = client.get("/staff/cart")
    assert page.text.count('class="cart-thumb"') == 1
    assert '/static/img/dishes/lok-lak-beef.jpg' in page.text


def test_add_same_item_twice_accumulates(client, ids):
    tea = ids("Iced Green Tea")
    add(client, tea)
    add(client, tea, 2)
    page = client.get("/staff/cart")
    assert "3 items" in page.text
    assert "180 kcal" in page.text


def test_update_quantity(client, ids):
    tea = ids("Iced Green Tea")
    add(client, tea)
    client.post("/staff/cart/update", data={"item_id": tea, "quantity": 4}, follow_redirects=True)
    assert "240 kcal" in client.get("/staff/cart").text


def test_update_to_zero_removes_item(client, ids):
    tea = ids("Iced Green Tea")
    add(client, tea)
    client.post("/staff/cart/update", data={"item_id": tea, "quantity": 0}, follow_redirects=True)
    assert "Your cart is empty" in client.get("/staff/cart").text


def test_remove_item(client, ids):
    tea = ids("Iced Green Tea")
    add(client, tea)
    client.post("/staff/cart/remove", data={"item_id": tea}, follow_redirects=True)
    assert "Your cart is empty" in client.get("/staff/cart").text


def test_quantity_is_capped(client, ids):
    tea = ids("Iced Green Tea")
    add(client, tea, 99)
    client.post("/staff/cart/update", data={"item_id": tea, "quantity": 99}, follow_redirects=True)
    assert "1200 kcal" in client.get("/staff/cart").text  # capped at 20 x 60 kcal


def test_calorie_target_can_be_changed(client, ids):
    add(client, ids("Lok Lak Beef"))
    client.post("/staff/cart/target", data={"target": 1500}, follow_redirects=True)
    page = client.get("/staff/cart")
    assert "800 kcal left of your 1500 kcal target" in page.text


def test_target_is_clamped(client, ids):
    add(client, ids("Iced Green Tea"))
    client.post("/staff/cart/target", data={"target": 50}, follow_redirects=True)
    assert "of your 500 kcal target" in client.get("/staff/cart").text


def test_over_target_is_reported(client, ids):
    add(client, ids("Lok Lak Beef"))
    add(client, ids("Grilled Chicken Rice"))
    client.post("/staff/cart/target", data={"target": 1000}, follow_redirects=True)
    assert "350 kcal over your 1000 kcal target" in client.get("/staff/cart").text


def test_cart_suggests_items_from_the_cart(client, ids):
    add(client, ids("Lok Lak Beef"))
    page = client.get("/staff/cart")
    assert "Suggested for this order" in page.text
    assert "ordered with your cart" in page.text


def test_unavailable_item_cannot_be_added(client, ids, conn):
    item = ids("Fish Amok")
    conn.execute("UPDATE items SET available = 0 WHERE id = ?", (item,))
    conn.commit()
    assert add(client, item, follow=False).status_code == 404


def test_empty_cart_page(client):
    assert "Your cart is empty" in client.get("/staff/cart").text


def test_calorie_presets_and_meal_tip(client, ids):
    add(client, ids("Lok Lak Beef"))
    page = client.get("/staff/cart")
    assert "Light 1500" in page.text
    assert "Normal 2000" in page.text
    assert "High 2500" in page.text
    assert "You have 1300 kcal left." in page.text
    client.post("/staff/cart/target", data={"target": 1500}, follow_redirects=True)
    page = client.get("/staff/cart")
    assert "800 kcal left of your 1500 kcal target" in page.text
    assert "You have 800 kcal left." in page.text
    assert "ghost is-active" in page.text


def test_meal_tip_warns_when_over_target(client, ids):
    add(client, ids("Lok Lak Beef"))
    add(client, ids("Grilled Chicken Rice"))
    client.post("/staff/cart/target", data={"target": 1000}, follow_redirects=True)
    page = client.get("/staff/cart")
    assert "You are 350 kcal over your 1000 kcal target." in page.text
    assert "meal-tip over" in page.text


def test_sticky_cart_bar_shows_count_and_total(client, ids):
    assert 'class="cart-bar"' not in client.get("/staff/shop").text
    add(client, ids("Lok Lak Beef"))
    page = client.get("/staff/shop")
    assert 'class="cart-bar"' in page.text
    assert "1 item" in page.text
    assert "$5.50" in page.text
