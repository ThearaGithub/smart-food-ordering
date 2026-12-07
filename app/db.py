"""SQLite storage: schema, seed data and small query helpers."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category    TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    calories    INTEGER NOT NULL CHECK (calories >= 0),
    tags        TEXT NOT NULL DEFAULT '',
    image       TEXT NOT NULL DEFAULT '',
    available   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER NOT NULL REFERENCES customers(id),
    created_at     TEXT NOT NULL,
    total_cents    INTEGER NOT NULL,
    total_calories INTEGER NOT NULL,
    status         TEXT NOT NULL DEFAULT 'placed'
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id         INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    item_id          INTEGER NOT NULL REFERENCES items(id),
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL,
    unit_calories    INTEGER NOT NULL,
    PRIMARY KEY (order_id, item_id)
);

CREATE INDEX IF NOT EXISTS idx_order_items_item ON order_items(item_id);
"""

# name, description, category, price_cents, calories, tags, image
MENU = [
    ("Lok Lak Chicken", "Stir-fried chicken, pepper-lime dip, rice", "Mains", 450, 620, "grilled,rice,chicken", "/static/img/dishes/lok-lak-chicken.jpg"),
    ("Lok Lak Beef", "Stir-fried beef, pepper-lime dip, rice", "Mains", 550, 700, "grilled,rice,beef", "/static/img/dishes/lok-lak-beef.jpg"),
    ("Fish Amok", "Steamed fish curry in coconut custard", "Mains", 500, 450, "curry,fish,coconut", "/static/img/dishes/fish-amok.jpg"),
    ("Khmer Red Curry", "Red curry with pork, pumpkin and rice", "Mains", 480, 520, "curry,pork,rice", "/static/img/dishes/khmer-red-curry.jpg"),
    ("Kuy Teav", "Rice noodle soup with pork and herbs", "Soups", 350, 400, "soup,noodle,pork", "/static/img/dishes/kuy-teav.jpg"),
    ("Vegetable Fried Rice", "Wok-fried rice with egg and seasonal vegetables", "Mains", 380, 550, "rice,vegetarian,egg", "/static/img/dishes/vegetable-fried-rice.jpg"),
    ("Grilled Chicken Rice", "Grilled chicken thigh with rice and pickles", "Mains", 420, 650, "grilled,rice,chicken", "/static/img/dishes/grilled-chicken-rice.jpg"),
    ("Beef Skewers", "Two grilled beef skewers with dipping sauce", "Snacks", 300, 380, "grilled,beef,spicy", "/static/img/dishes/beef-skewers.jpg"),
    ("Fresh Spring Rolls", "Rice-paper rolls with prawn and herbs", "Snacks", 280, 200, "cold,prawn,healthy", "/static/img/dishes/fresh-spring-rolls.jpg"),
    ("Fried Spring Rolls", "Crispy pork spring rolls, four pieces", "Snacks", 260, 260, "fried,pork", "/static/img/dishes/fried-spring-rolls.jpg"),
    ("Papaya Salad", "Green papaya salad with lime and peanuts", "Snacks", 250, 150, "cold,spicy,healthy", "/static/img/dishes/papaya-salad.jpg"),
    ("Mango Sticky Rice", "Sweet coconut sticky rice with ripe mango", "Desserts", 300, 420, "dessert,sweet,coconut", "/static/img/dishes/mango-sticky-rice.jpg"),
    ("Coconut Ice Cream", "Coconut ice cream with peanuts", "Desserts", 220, 300, "dessert,cold,sweet", "/static/img/dishes/coconut-ice-cream.jpg"),
    ("Cambodian Iced Coffee", "Strong coffee with condensed milk over ice", "Drinks", 180, 180, "drink,cold,coffee", "/static/img/dishes/cambodian-iced-coffee.jpg"),
    ("Iced Green Tea", "Unsweetened green tea with lime", "Drinks", 120, 60, "drink,cold,healthy", "/static/img/dishes/iced-green-tea.jpg"),
    ("Coconut Water", "Fresh coconut, served cold", "Drinks", 150, 90, "drink,cold,healthy", "/static/img/dishes/coconut-water.jpg"),
]

# name, days ago, [(item name, quantity), ...]
HISTORY = [
    ("Dara", 6, [("Lok Lak Beef", 1), ("Iced Green Tea", 1)]),
    ("Dara", 2, [("Lok Lak Beef", 1), ("Papaya Salad", 1), ("Iced Green Tea", 1)]),
    ("Sokha", 5, [("Fish Amok", 1), ("Mango Sticky Rice", 1), ("Coconut Water", 1)]),
    ("Sokha", 1, [("Fish Amok", 1), ("Fresh Spring Rolls", 1)]),
    ("Vibol", 4, [("Grilled Chicken Rice", 1), ("Cambodian Iced Coffee", 1)]),
    ("Vibol", 3, [("Kuy Teav", 1), ("Fried Spring Rolls", 1), ("Iced Green Tea", 1)]),
    ("Maly", 6, [("Khmer Red Curry", 1), ("Mango Sticky Rice", 1)]),
    ("Maly", 2, [("Khmer Red Curry", 1), ("Coconut Ice Cream", 1), ("Coconut Water", 1)]),
    ("Chenda", 5, [("Vegetable Fried Rice", 1), ("Beef Skewers", 1), ("Iced Green Tea", 1)]),
    ("Chenda", 1, [("Beef Skewers", 1), ("Coconut Ice Cream", 1)]),
    ("Sokha", 3, [("Lok Lak Chicken", 1), ("Papaya Salad", 1), ("Cambodian Iced Coffee", 1)]),
    ("Maly", 4, [("Kuy Teav", 1), ("Fresh Spring Rolls", 1)]),
]


def db_path() -> Path:
    """Resolve the database file for the current environment (see app/config.py)."""
    return config.db_path()


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session() -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success and always close it."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(force: bool = False) -> None:
    """Create the schema and seed the menu once (or rebuild everything)."""
    invalidate_menu_cache()
    with connect() as conn:
        if force:
            conn.executescript(
                "DROP TABLE IF EXISTS order_items;"
                "DROP TABLE IF EXISTS orders;"
                "DROP TABLE IF EXISTS items;"
                "DROP TABLE IF EXISTS customers;"
            )
        conn.executescript(SCHEMA)
        _migrate(conn)
        if conn.execute("SELECT COUNT(*) AS n FROM items").fetchone()["n"] == 0:
            _seed(conn)


def _migrate(conn: sqlite3.Connection) -> None:
    """Bring a database created by an older schema up to date (additive only)."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(items)")}
    if "image" not in columns:
        conn.execute("ALTER TABLE items ADD COLUMN image TEXT NOT NULL DEFAULT ''")
    conn.executemany(
        "UPDATE items SET image = ? WHERE name = ? AND (image IS NULL OR image = '')",
        [(row[6], row[0]) for row in MENU],
    )


def _seed(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT INTO items (name, description, category, price_cents, calories, tags, image)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        MENU,
    )
    names = sorted({order[0] for order in HISTORY})
    conn.executemany("INSERT INTO customers (name) VALUES (?)", [(n,) for n in names])

    items = {row["name"]: row for row in conn.execute("SELECT * FROM items")}
    customers = {row["name"]: row["id"] for row in conn.execute("SELECT * FROM customers")}
    now = datetime.now()

    for customer, days_ago, lines in HISTORY:
        total_cents = sum(items[name]["price_cents"] * qty for name, qty in lines)
        total_calories = sum(items[name]["calories"] * qty for name, qty in lines)
        created = (now - timedelta(days=days_ago)).isoformat(timespec="seconds")
        order_id = conn.execute(
            "INSERT INTO orders (customer_id, created_at, total_cents, total_calories, status)"
            " VALUES (?, ?, ?, ?, 'delivered')",
            (customers[customer], created, total_cents, total_calories),
        ).lastrowid
        conn.executemany(
            "INSERT INTO order_items (order_id, item_id, quantity, unit_price_cents, unit_calories)"
            " VALUES (?, ?, ?, ?, ?)",
            [
                (order_id, items[name]["id"], qty, items[name]["price_cents"], items[name]["calories"])
                for name, qty in lines
            ],
        )


# --- queries ---------------------------------------------------------------


def list_items(conn: sqlite3.Connection, *, search: str = "", category: str = "") -> list[sqlite3.Row]:
    sql = "SELECT * FROM items WHERE available = 1"
    params: list[object] = []
    if search:
        sql += " AND (name LIKE ? OR description LIKE ? OR tags LIKE ?)"
        like = f"%{search}%"
        params += [like, like, like]
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY category, name"
    return conn.execute(sql, params).fetchall()


def get_item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()


_categories: list[str] | None = None


def invalidate_menu_cache() -> None:
    """Drop the cached category list; call it after any change to the menu."""
    global _categories
    _categories = None


def categories(conn: sqlite3.Connection | None = None) -> list[str]:
    """Menu categories, cached: they only change when an item is hidden or shown.

    Rendering the menu needs them on every request, and the table is tiny but the
    query is not free at 20 concurrent requests. `set_availability` and
    `init_db` invalidate the cache, so an admin toggle is visible immediately.
    """
    global _categories
    if _categories is None:
        if conn is not None:
            _categories = _read_categories(conn)
        else:
            with session() as own:
                _categories = _read_categories(own)
    return list(_categories)


def _read_categories(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT category FROM items WHERE available = 1 ORDER BY category"
    )
    return [row["category"] for row in rows]


def get_or_create_customer(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT id FROM customers WHERE name = ?", (name,)).fetchone()
    if row:
        return int(row["id"])
    return int(conn.execute("INSERT INTO customers (name) VALUES (?)", (name,)).lastrowid)


def create_order(conn: sqlite3.Connection, customer_id: int, lines: list[tuple[int, int]]) -> int:
    """Insert an order from [(item_id, quantity)] and return its id."""
    priced: list[tuple[sqlite3.Row, int]] = []
    total_cents = 0
    total_calories = 0
    for item_id, quantity in lines:
        item = get_item(conn, item_id)
        if item is None or not item["available"]:
            raise ValueError(f"item {item_id} is not available")
        priced.append((item, quantity))
        total_cents += item["price_cents"] * quantity
        total_calories += item["calories"] * quantity

    order_id = conn.execute(
        "INSERT INTO orders (customer_id, created_at, total_cents, total_calories, status)"
        " VALUES (?, ?, ?, ?, 'placed')",
        (customer_id, datetime.now().isoformat(timespec="seconds"), total_cents, total_calories),
    ).lastrowid
    conn.executemany(
        "INSERT INTO order_items (order_id, item_id, quantity, unit_price_cents, unit_calories)"
        " VALUES (?, ?, ?, ?, ?)",
        [
            (order_id, item["id"], quantity, item["price_cents"], item["calories"])
            for item, quantity in priced
        ],
    )
    return int(order_id)


def order_with_lines(conn: sqlite3.Connection, order_id: int) -> tuple[sqlite3.Row, list[sqlite3.Row]]:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        raise LookupError(order_id)
    lines = conn.execute(
        "SELECT oi.*, i.name, i.category FROM order_items oi"
        " JOIN items i ON i.id = oi.item_id WHERE oi.order_id = ? ORDER BY i.name",
        (order_id,),
    ).fetchall()
    return order, lines


def orders_for_customer(conn: sqlite3.Connection, customer_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC",
        (customer_id,),
    ).fetchall()


def recent_orders(conn: sqlite3.Connection, limit: int = 20) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT o.*, c.name AS customer_name FROM orders o JOIN customers c ON c.id = o.customer_id"
        " ORDER BY o.created_at DESC, o.id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def set_availability(conn: sqlite3.Connection, item_id: int, available: bool) -> None:
    conn.execute("UPDATE items SET available = ? WHERE id = ?", (1 if available else 0, item_id))
    invalidate_menu_cache()
