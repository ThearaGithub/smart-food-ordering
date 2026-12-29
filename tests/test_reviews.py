from app import db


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
