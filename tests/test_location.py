def test_topbar_has_location_menu(client):
    page = client.get("/staff/shop")
    assert page.status_code == 200
    assert "data-location-menu" in page.text
    assert "Use your location" in page.text
    assert "Select your location" in page.text
    assert "/static/js/location.js" in page.text
    assert "data-loc-map" in page.text
    assert "leaflet" in page.text
