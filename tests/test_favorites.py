def test_favorite_button_shows_on_each_menu_card(client):
    page = client.get("/staff/shop")
    assert page.status_code == 200
    assert page.text.count('action="/staff/favorites/toggle"') == 16
    assert "fav-btn" in page.text


def test_toggle_adds_and_removes_a_favorite(client):
    client.post("/staff/favorites/toggle", data={"item_id": 1, "next": "/"}, follow_redirects=True)
    menu = client.get("/staff/shop").text
    assert 'class="topbar-icon is-active"' in menu
    assert 'icon-pill">1<' in menu
    assert 'class="fav-btn is-active"' in menu

    favs = client.get("/staff/favorites")
    assert favs.status_code == 200
    assert 'action="/staff/favorites/toggle"' in favs.text
    assert "Your favorites" in favs.text

    client.post("/staff/favorites/toggle", data={"item_id": 1, "next": "/"}, follow_redirects=True)
    assert 'icon-pill">1<' not in client.get("/staff/shop").text
    assert "No favorites yet" in client.get("/staff/favorites").text


def test_favorites_page_is_empty_at_start(client):
    page = client.get("/staff/favorites")
    assert page.status_code == 200
    assert "No favorites yet" in page.text


def test_toggle_with_fetch_header_returns_json_and_keeps_page(client):
    res = client.post(
        "/staff/favorites/toggle",
        data={"item_id": 2, "next": "/"},
        headers={"X-Requested-With": "fetch"},
        follow_redirects=False,
    )
    assert res.status_code == 200
    assert res.json() == {"active": True, "count": 1}
    again = client.post(
        "/staff/favorites/toggle",
        data={"item_id": 2},
        headers={"X-Requested-With": "fetch"},
        follow_redirects=False,
    )
    assert again.json() == {"active": False, "count": 0}
    assert "/static/js/favorites.js" in client.get("/staff/shop").text


def test_toggle_unknown_item_returns_404(client):
    page = client.post("/staff/favorites/toggle", data={"item_id": 9999}, follow_redirects=False)
    assert page.status_code == 404
    assert "Page not found" in page.text
