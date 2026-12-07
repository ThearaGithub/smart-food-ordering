import re

def test_menu_lists_seeded_items(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Lok Lak Beef" in page.text
    assert "Fish Amok" in page.text
    assert "kcal" in page.text


def test_menu_has_the_3d_banner_beside_a_real_photo(client):
    page = client.get("/")
    assert "data-hero3d" in page.text
    assert "/static/js/banner3d.js" in page.text
    assert "three.module.min.js" in page.text
    # The real dish photo ships in the HTML beside the canvas, so the banner is
    # never an empty box even before (or without) JavaScript.
    assert 'class="hero3d-photo"' in page.text
    assert "data-hero3d-photo" in page.text
    assert "/static/img/dishes/grilled-chicken-rice.jpg" in page.text
    # Left/right controls for the carousel, not just the dots.
    assert "data-hero3d-prev" in page.text
    assert "data-hero3d-next" in page.text


def test_scroll_reveal_loads_on_the_menu_only(client):
    assert "/static/js/reveal.js" in client.get("/").text
    assert "reveal.js" not in client.get("/items/1").text


def test_three_js_is_only_loaded_on_the_menu(client):
    for path in ("/items/1", "/cart", "/orders"):
        assert "banner3d.js" not in client.get(path).text, path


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
