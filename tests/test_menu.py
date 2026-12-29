import re

def test_restaurant_bar_sits_between_banner_and_food(client):
    home = client.get("/")
    assert home.status_code == 200
    assert "Smart Food" in home.text and "js/app.js" in home.text and 'href="/menu"' not in home.text
    page = client.get("/staff/shop")
    text = page.text
    assert "restaurant-strip" in text
    assert text.count('class="restaurant-card') == 8
    assert text.index('class="hero"') < text.index('class="restaurants"') < text.index('class="menu-layout"')


def test_each_card_shows_amount_sold(client):
    page = client.get("/staff/shop")
    assert len(re.findall(r'class="sold">\d+0\+ sold</p>', page.text)) == 16
    assert re.search(r'class="sold">\d+0\+ sold</p>', client.get("/staff/items/1").text)


def test_menu_lists_seeded_items(client):
    page = client.get("/staff/shop")
    assert page.status_code == 200
    assert "Lok Lak Beef" in page.text
    assert "Fish Amok" in page.text
    assert "kcal" in page.text


def test_menu_has_the_3d_banner_beside_a_real_photo(client):
    page = client.get("/staff/shop")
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
    assert "/static/js/reveal.js" in client.get("/staff/shop").text
    assert "reveal.js" not in client.get("/staff/items/1").text


def test_three_js_is_only_loaded_on_the_menu(client):
    for path in ("/staff/items/1", "/staff/cart", "/staff/orders"):
        assert "banner3d.js" not in client.get(path).text, path


def test_every_seeded_item_has_a_dish_photo(client):
    page = client.get("/staff/shop")
    photos = set(re.findall(r'src="(/static/img/dishes/[^"]+\.jpg)"', page.text))
    assert len(photos) == 16, "one photo per seeded dish"
    for src in sorted(photos):
        assert client.get(src).status_code == 200, src


def test_search_filters_by_name(client):
    page = client.get("/staff/shop", params={"q": "amok"})
    assert "Fish Amok" in page.text
    assert "Lok Lak Beef" not in page.text


def test_search_matches_tags(client):
    page = client.get("/staff/shop", params={"q": "spicy"})
    assert "Papaya Salad" in page.text
    assert "Beef Skewers" in page.text


def test_search_without_matches_says_so(client):
    page = client.get("/staff/shop", params={"q": "pizza"})
    assert "Nothing matches that search" in page.text


def test_category_filter(client):
    page = client.get("/staff/shop", params={"category": "Drinks"})
    assert "Iced Green Tea" in page.text
    assert "Fish Amok" not in page.text


def _first_card_name(page_text: str) -> str:
    match = re.search(r'<h2><a href="/staff/items/\d+">([^<]+)</a></h2>', page_text)
    assert match is not None
    return match.group(1)


def test_sort_control_lists_the_four_options(client):
    page = client.get("/staff/shop")
    assert 'type="radio" name="sort"' in page.text
    for label in ("Relevance", "Fastest delivery", "Distance", "Top rated"):
        assert label in page.text


def test_active_sort_is_ticked(client):
    page = client.get("/staff/shop", params={"sort": "distance"})
    assert re.search(r'value="distance"\s+checked', page.text)
    assert re.search(r'value="fastest"\s+checked', page.text) is None


def test_sort_by_fastest_delivery(client):
    page = client.get("/staff/shop", params={"sort": "fastest"})
    assert _first_card_name(page.text) == "Cambodian Iced Coffee"  # 8 min


def test_sort_by_distance(client):
    page = client.get("/staff/shop", params={"sort": "distance"})
    assert _first_card_name(page.text) == "Cambodian Iced Coffee"  # 300 m


def test_sort_by_top_rated(client):
    page = client.get("/staff/shop", params={"sort": "top_rated"})
    # 4.9-rated items first, tie broken by name.
    assert _first_card_name(page.text) == "Cambodian Iced Coffee"


def test_unknown_sort_falls_back_to_relevance(client):
    expected = _first_card_name(client.get("/staff/shop").text)
    assert _first_card_name(client.get("/staff/shop", params={"sort": "bogus"}).text) == expected


def test_hiding_the_last_item_of_a_category_refreshes_the_nav(admin_client, conn, ids):
    assert "Drinks" in admin_client.get("/staff/shop").text
    for name in ("Cambodian Iced Coffee", "Iced Green Tea", "Coconut Water"):
        admin_client.post(f"/admin/items/{ids(name)}/availability", data={"available": 0})
    page = admin_client.get("/staff/shop")
    assert "Iced Green Tea" not in page.text
    # The cached category list must be dropped, or the nav keeps an empty link.
    assert 'category=Drinks' not in page.text


def test_item_detail_shows_calories(client, ids):
    page = client.get(f"/staff/items/{ids('Fish Amok')}")
    assert page.status_code == 200
    assert "450 kcal" in page.text
    assert "Goes well with" in page.text


def test_unknown_item_returns_404(client):
    assert client.get("/staff/items/9999").status_code == 404


def test_recommended_row_shows_for_signed_in_user(client):
    page = client.get("/staff/shop")
    assert "Recommended for you" in page.text
    assert "popular right now" in page.text
    assert page.text.index('class="for-you"') < page.text.index('class="menu-layout"')
    filtered = client.get("/staff/shop", params={"q": "amok"})
    assert "Recommended for you" not in filtered.text


def test_guest_does_not_see_recommended_row(guest):
    page = guest.get("/staff/shop")
    assert "Recommended for you" not in page.text


def test_photo_category_tiles_render_and_filter(client):
    page = client.get("/staff/shop")
    photos = set(re.findall(r'src="(/static/img/All_Dishes/[^"]+)"', page.text))
    assert len(photos) == 9, "one photo per category tile"
    for src in sorted(photos):
        assert client.get(src).status_code == 200, src
    assert 'class="cat-tile active"' not in client.get("/staff/shop").text

    snack = client.get("/staff/shop", params={"category": "Snacks", "tile": "snack"})
    assert "Papaya Salad" in snack.text
    assert "Fish Amok" not in snack.text
    assert 'class="cat-tile active" href="/staff/shop?category=Snacks&amp;tile=snack"' in snack.text

    coffee = client.get("/staff/shop", params={"q": "coffee", "tile": "coffee"})
    assert "Cambodian Iced Coffee" in coffee.text
    assert "Fish Amok" not in coffee.text
