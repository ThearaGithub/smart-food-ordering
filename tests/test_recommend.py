from app import recommend


def names(rows):
    return [row["name"] for row, _ in rows]


def test_co_occurrence_scores_from_seed_history(conn, ids):
    scores = recommend.co_occurrence_scores(conn, [ids("Lok Lak Beef")])
    # Dara and Sokha both ordered beef or chicken with iced green tea
    assert scores[ids("Iced Green Tea")] >= 1
    assert ids("Lok Lak Beef") not in scores


def test_no_cart_has_no_co_occurrence(conn):
    assert recommend.co_occurrence_scores(conn, []) == {}


def test_recommendations_are_explained(conn, ids):
    results = recommend.recommend(conn, cart_ids=[ids("Lok Lak Beef")])
    assert results
    assert results[0][1] == recommend.CART_MATCH


def test_cart_items_are_never_recommended(conn, ids):
    cart = [ids("Lok Lak Beef"), ids("Iced Green Tea")]
    for row, _ in recommend.recommend(conn, cart_ids=cart, limit=10):
        assert row["id"] not in cart


def test_limit_is_respected(conn, ids):
    assert len(recommend.recommend(conn, cart_ids=[ids("Lok Lak Beef")], limit=2)) == 2


def test_cold_start_falls_back_to_popularity(conn):
    results = recommend.recommend(conn, cart_ids=[], customer_id=None, limit=3)
    assert len(results) == 3
    assert all(reason == recommend.POPULAR for _, reason in results)


def test_history_signal_uses_customer_orders(conn):
    dara = conn.execute("SELECT id FROM customers WHERE name = 'Dara'").fetchone()["id"]
    scores = recommend.history_scores(conn, dara)
    assert scores  # Dara has orders, so tag overlap exists
    # Items Dara already ordered are not suggested again
    ordered = {
        row["item_id"]
        for row in conn.execute(
            "SELECT oi.item_id FROM order_items oi JOIN orders o ON o.id = oi.order_id"
            " WHERE o.customer_id = ?",
            (dara,),
        )
    }
    assert not ordered & set(scores)


def test_history_signal_needs_a_customer(conn):
    assert recommend.history_scores(conn, None) == {}


def test_customer_history_beats_popularity(conn):
    dara = conn.execute("SELECT id FROM customers WHERE name = 'Dara'").fetchone()["id"]
    results = recommend.recommend(conn, cart_ids=[], customer_id=dara, limit=4)
    assert results[0][1] == recommend.HISTORY_MATCH


def test_popularity_ignores_unavailable_items(conn, ids):
    item = ids("Iced Green Tea")
    conn.execute("UPDATE items SET available = 0 WHERE id = ?", (item,))
    conn.commit()
    scores = recommend.popularity_scores(conn)
    assert item not in scores


def test_unavailable_items_are_not_suggested(conn, ids):
    tea = ids("Iced Green Tea")
    conn.execute("UPDATE items SET available = 0 WHERE id = ?", (tea,))
    conn.commit()
    assert tea not in [row["id"] for row, _ in recommend.recommend(conn, cart_ids=[], limit=20)]
