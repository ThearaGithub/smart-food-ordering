"""The optional 3D viewer page: it renders, it degrades, and it is linked."""

import pytest


@pytest.mark.parametrize("item_id", [1, 9, 16])
def test_3d_page_renders_the_viewer(client, item_id):
    page = client.get(f"/items/{item_id}/3d")
    assert page.status_code == 200
    assert "data-dish3d" in page.text
    assert "/static/js/dish3d.js" in page.text
    assert "three.module.min.js" in page.text
    # The photo fallback must ship with the page, not be created by JS.
    assert "/static/img/dishes/" in page.text
    assert "Loading the 3D view" in page.text


def test_3d_page_rejects_an_unknown_item(client):
    assert client.get("/items/9999/3d").status_code == 404


def test_item_page_links_to_the_viewer(client):
    page = client.get("/items/1")
    assert 'href="/items/1/3d"' in page.text
    assert "View this dish in 3D" in page.text
