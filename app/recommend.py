"""Personalised recommendations.

Two signals, in order:

1. **Co-occurrence** — items that other customers ordered in the *same order* as
   something already in the cart. This is the "customers who ordered this also
   ordered" signal and needs no model, only the order history.
2. **History tags** — for a signed-in customer with past orders, items sharing
   tags with what they bought before.

Cold start (no history, empty cart) falls back to **popularity**, so the page is
never empty.

Every returned item carries the reason it was suggested, which the UI shows as a
badge — recommendations that cannot be explained are hard to demo or grade.
"""

from __future__ import annotations

import sqlite3

CART_MATCH = "ordered with your cart"
HISTORY_MATCH = "from your history"
POPULAR = "popular right now"


def _placeholders(values: list[int]) -> str:
    return ", ".join("?" for _ in values)


def co_occurrence_scores(
    conn: sqlite3.Connection, item_ids: list[int]
) -> dict[int, int]:
    """How many orders contained one of ``item_ids`` together with each candidate."""
    if not item_ids:
        return {}
    sql = f"""
        SELECT other.item_id AS item_id, COUNT(DISTINCT mine.order_id) AS score
        FROM order_items mine
        JOIN order_items other ON other.order_id = mine.order_id
        WHERE mine.item_id IN ({_placeholders(item_ids)})
          AND other.item_id NOT IN ({_placeholders(item_ids)})
        GROUP BY other.item_id
    """
    rows = conn.execute(sql, [*item_ids, *item_ids]).fetchall()
    return {int(row["item_id"]): int(row["score"]) for row in rows}


def history_scores(conn: sqlite3.Connection, customer_id: int | None) -> dict[int, int]:
    """Tag overlap between the customer's past orders and the menu."""
    if not customer_id:
        return {}

    bought = conn.execute(
        "SELECT DISTINCT i.tags FROM order_items oi"
        " JOIN orders o ON o.id = oi.order_id JOIN items i ON i.id = oi.item_id"
        " WHERE o.customer_id = ?",
        (customer_id,),
    ).fetchall()
    tags = {tag.strip() for row in bought for tag in row["tags"].split(",") if tag.strip()}
    if not tags:
        return {}

    already = {
        int(row["item_id"])
        for row in conn.execute(
            "SELECT DISTINCT item_id FROM order_items oi JOIN orders o ON o.id = oi.order_id"
            " WHERE o.customer_id = ?",
            (customer_id,),
        )
    }

    scores: dict[int, int] = {}
    for row in conn.execute("SELECT id, tags FROM items WHERE available = 1"):
        if int(row["id"]) in already:
            continue
        item_tags = {tag.strip() for tag in row["tags"].split(",") if tag.strip()}
        overlap = len(tags & item_tags)
        if overlap:
            scores[int(row["id"])] = overlap
    return scores


def popularity_scores(conn: sqlite3.Connection) -> dict[int, int]:
    rows = conn.execute(
        "SELECT oi.item_id AS item_id, SUM(oi.quantity) AS score FROM order_items oi"
        " JOIN items i ON i.id = oi.item_id WHERE i.available = 1 GROUP BY oi.item_id"
    ).fetchall()
    return {int(row["item_id"]): int(row["score"]) for row in rows}


def recommend(
    conn: sqlite3.Connection,
    *,
    cart_ids: list[int] | None = None,
    customer_id: int | None = None,
    limit: int = 4,
) -> list[tuple[sqlite3.Row, str]]:
    """Return ``[(item_row, reason)]`` of at most ``limit`` suggestions."""
    cart_ids = [int(i) for i in (cart_ids or [])]
    exclude = set(cart_ids)

    weights = {
        CART_MATCH: 3,
        HISTORY_MATCH: 2,
        POPULAR: 1,
    }
    scores: dict[int, tuple[float, str]] = {}

    def offer(item_id: int, score: float, reason: str) -> None:
        if item_id in exclude:
            return
        previous = scores.get(item_id)
        if previous is None or score * weights[reason] > previous[0]:
            scores[item_id] = (score * weights[reason], reason)

    for item_id, score in co_occurrence_scores(conn, cart_ids).items():
        offer(item_id, score, CART_MATCH)
    for item_id, score in history_scores(conn, customer_id).items():
        offer(item_id, score, HISTORY_MATCH)
    for item_id, score in popularity_scores(conn).items():
        offer(item_id, score * 0.01, POPULAR)

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1][0], kv[0]))
    results: list[tuple[sqlite3.Row, str]] = []
    for item_id, (_, reason) in ranked:
        item = conn.execute(
            "SELECT * FROM items WHERE id = ? AND available = 1", (item_id,)
        ).fetchone()
        if item is not None:
            results.append((item, reason))
        if len(results) >= limit:
            break
    return results
