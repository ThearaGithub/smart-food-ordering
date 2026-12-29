import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app


def sign_in(test_client, phone: str, password: str = "secret123"):
    page = test_client.get("/staff/shop")
    test_client.headers["X-CSRF-Token"] = page.headers["X-CSRF-Token"]
    test_client.post("/staff/login", data={"username": phone, "password": password})


@pytest.fixture()
def reviewer():
    """A signed-in customer; the database is not re-seeded after login."""
    db.init_db(force=True)
    with db.session() as conn:
        db.create_user(conn, "012345678", "secret123")
    with TestClient(app) as test_client:
        sign_in(test_client, "012345678")
        yield test_client


def amok_id() -> int:
    with db.session() as conn:
        row = conn.execute("SELECT id FROM items WHERE name = 'Fish Amok'").fetchone()
    return int(row["id"])


def review(client, item_id, rating=5, comment="Very good"):
    return client.post(
        f"/staff/items/{item_id}/reviews",
        data={"rating": rating, "comment": comment},
        follow_redirects=True,
    )


def test_review_saves_and_updates_the_dish_rating(reviewer):
    amok = amok_id()
    page = review(reviewer, amok, 5, "Fresh and rich")
    assert page.status_code == 200
    assert "Fresh and rich" in page.text
    assert "1 review" in page.text
    assert "5.0" in page.text
    assert "Update your review" in page.text
    assert "5.0" in reviewer.get("/staff/shop").text


def test_review_needs_a_valid_rating(reviewer):
    amok = amok_id()
    page = review(reviewer, amok, 0, "Bad input")
    assert "Choose a star rating from 1 to 5." in page.text
    assert "No reviews yet" in page.text


def test_review_from_the_same_user_replaces_the_old_one(reviewer):
    amok = amok_id()
    review(reviewer, amok, 1, "Not for me")
    page = review(reviewer, amok, 4, "Better today")
    assert "Better today" in page.text
    assert "Not for me" not in page.text
    assert "1 review" in page.text
    assert "4.0" in page.text


def test_reviewer_name_is_masked(reviewer):
    page = review(reviewer, amok_id(), 5)
    assert "012345678" not in page.text
    assert "012***678" in page.text


def test_two_reviews_give_the_average_rating(reviewer):
    amok = amok_id()
    review(reviewer, amok, 5, "Great")
    with db.session() as conn:
        db.create_user(conn, "098765432", "secret123")
    with TestClient(app) as other:
        sign_in(other, "098765432")
        page = review(other, amok, 2, "Too salty")
    assert "2 reviews" in page.text
    assert "3.5" in page.text


def test_guests_are_asked_to_log_in_to_review(guest):
    amok = amok_id()
    page = guest.get(f"/staff/items/{amok}")
    assert "Log in</a> to write a review" in page.text
    assert "review-form" not in page.text
    sent = guest.post(
        f"/staff/items/{amok}/reviews",
        data={"rating": 5, "comment": "Hi"},
        follow_redirects=False,
    )
    assert sent.status_code == 303
    assert sent.headers["location"] == f"/staff/login?next=/staff/items/{amok}"


def test_admin_dashboard_lists_stats_and_removes_a_review(admin_client):
    with db.session() as conn:
        user_id = db.create_user(conn, "098765432", "secret123")
        amok = int(conn.execute("SELECT id FROM items WHERE name = 'Fish Amok'").fetchone()["id"])
        db.save_review(conn, amok, user_id, 1, "Rude review text")
        review_id = int(conn.execute("SELECT id FROM reviews WHERE item_id = ?", (amok,)).fetchone()["id"])
    page = admin_client.get("/admin")
    assert page.status_code == 200
    assert "Admin dashboard" in page.text
    assert "Top dishes" in page.text
    assert "Review moderation" in page.text
    assert "Rude review text" in page.text
    done = admin_client.post(f"/admin/reviews/{review_id}/delete", follow_redirects=True)
    assert done.status_code == 200
    assert "Rude review text" not in done.text
    missing = admin_client.post("/admin/reviews/9999/delete")
    assert missing.status_code == 404
    with db.session() as conn:
        rating = conn.execute("SELECT rating_tenths FROM items WHERE id = ?", (amok,)).fetchone()["rating_tenths"]
    assert rating == 45
