import re

def test_menu_lists_seeded_items(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Lok Lak Beef" in page.text
    assert "Fish Amok" in page.text
    assert "kcal" in page.text


def test_every_seeded_item_has_a_dish_photo(client):
    page = client.get("/")
    photos = set(re.findall(r'src="(/static/img/dishes/[^"]+\.jpg)"', page.text))
    assert len(photos) == 16, "one photo per seeded dish"
    for src in sorted(photos):
        assert client.get(src).status_code == 200, src


def test_search_filters_by_name(client):
    page = client.get("/", params={"q": "amok"})
    assert "Fish Amok" in page.text
    assert "Lok Lak Beef" not in page.text


def test_search_matches_tags(client):
    page = client.get("/", params={"q": "spicy"})
    assert "Papaya Salad" in page.text
    assert "Beef Skewers" in page.text


def test_search_without_matches_says_so(client):
    page = client.get("/", params={"q": "pizza"})
    assert "Nothing matches that search" in page.text


def test_category_filter(client):
    page = client.get("/", params={"category": "Drinks"})
    assert "Iced Green Tea" in page.text
    assert "Fish Amok" not in page.text


def test_hiding_the_last_item_of_a_category_refreshes_the_nav(client, conn, ids):
    assert "Drinks" in client.get("/").text
    for name in ("Cambodian Iced Coffee", "Iced Green Tea", "Coconut Water"):
        client.post(f"/admin/items/{ids(name)}/availability", data={"available": 0})
    page = client.get("/")
    assert "Iced Green Tea" not in page.text
    # The cached category list must be dropped, or the nav keeps an empty link.
    assert 'category=Drinks' not in page.text


def test_item_detail_shows_calories(client, ids):
    page = client.get(f"/items/{ids('Fish Amok')}")
    assert page.status_code == 200
    assert "450 kcal" in page.text
    assert "Goes well with" in page.text


def test_unknown_item_returns_404(client):
    assert client.get("/items/9999").status_code == 404
