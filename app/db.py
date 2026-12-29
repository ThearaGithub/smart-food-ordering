"""Storage: schema, seed data and query helpers.

SQLite is the default for local development and tests. When ``DATABASE_URL`` is
set (Supabase PostgreSQL), the same SQL runs on PostgreSQL through psycopg.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import config

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - psycopg is in requirements.txt
    psycopg = None
    dict_row = None

Connection = Any
Row = Any
DB_ERRORS: tuple[type[Exception], ...] = (
    (sqlite3.Error, psycopg.Error) if psycopg is not None else (sqlite3.Error,)
)

PASSWORD_ITERATIONS = 120_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'customer',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS auth_events (
    id  INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_events_key ON auth_events(key, at);

CREATE TABLE IF NOT EXISTS restaurants (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE,
    cuisine       TEXT NOT NULL DEFAULT '',
    image         TEXT NOT NULL DEFAULT '',
    rating_tenths INTEGER NOT NULL DEFAULT 45 CHECK (rating_tenths BETWEEN 0 AND 50),
    delivery_mins INTEGER NOT NULL DEFAULT 20 CHECK (delivery_mins > 0),
    distance_m    INTEGER NOT NULL DEFAULT 1000 CHECK (distance_m >= 0),
    owner_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    slug          TEXT NOT NULL DEFAULT '',
    source        TEXT NOT NULL DEFAULT 'shop',
    meta_json     TEXT NOT NULL DEFAULT '{}'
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
    rating_tenths INTEGER NOT NULL DEFAULT 45 CHECK (rating_tenths BETWEEN 0 AND 50),
    delivery_mins INTEGER NOT NULL DEFAULT 20 CHECK (delivery_mins > 0),
    distance_m    INTEGER NOT NULL DEFAULT 1000 CHECK (distance_m >= 0),
    available   INTEGER NOT NULL DEFAULT 1,
    restaurant_id INTEGER REFERENCES restaurants(id),
    slug        TEXT NOT NULL DEFAULT '',
    source      TEXT NOT NULL DEFAULT 'shop',
    is_new      INTEGER NOT NULL DEFAULT 0,
    original_price_cents INTEGER NOT NULL DEFAULT 0 CHECK (original_price_cents >= 0),
    options_json TEXT NOT NULL DEFAULT '[]',
    badge       TEXT NOT NULL DEFAULT '',
    sold        INTEGER,
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS orders (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER NOT NULL REFERENCES customers(id),
    created_at     TEXT NOT NULL,
    total_cents    INTEGER NOT NULL,
    total_calories INTEGER NOT NULL,
    status         TEXT NOT NULL DEFAULT 'placed',
    payment_method TEXT NOT NULL DEFAULT 'ACLEDA',
    delivery_address TEXT NOT NULL DEFAULT '',
    delivery_phone   TEXT NOT NULL DEFAULT '',
    discount_cents INTEGER NOT NULL DEFAULT 0,
    promo_code     TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS reviews (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id    INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE (user_id, item_id)
);

CREATE INDEX IF NOT EXISTS idx_reviews_item ON reviews(item_id);

CREATE TABLE IF NOT EXISTS favorites (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, item_id)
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

# name, description, category, price_cents, calories, tags, image,
# rating_tenths (4.6 -> 46), delivery_mins, distance_m
MENU = [
    ("Lok Lak Chicken", "Stir-fried chicken, pepper-lime dip, rice", "Mains", 450, 620, "grilled,rice,chicken", "/static/img/dishes/lok-lak-chicken.jpg", 46, 25, 1200),
    ("Lok Lak Beef", "Stir-fried beef, pepper-lime dip, rice", "Mains", 550, 700, "grilled,rice,beef", "/static/img/dishes/lok-lak-beef.jpg", 48, 22, 1100),
    ("Fish Amok", "Steamed fish curry in coconut custard", "Mains", 500, 450, "curry,fish,coconut", "/static/img/dishes/fish-amok.jpg", 47, 30, 1800),
    ("Khmer Red Curry", "Red curry with pork, pumpkin and rice", "Mains", 480, 520, "curry,pork,rice", "/static/img/dishes/khmer-red-curry.jpg", 45, 28, 1600),
    ("Kuy Teav", "Rice noodle soup with pork and herbs", "Soups", 350, 400, "soup,noodle,pork", "/static/img/dishes/kuy-teav.jpg", 44, 20, 900),
    ("Vegetable Fried Rice", "Wok-fried rice with egg and seasonal vegetables", "Mains", 380, 550, "rice,vegetarian,egg", "/static/img/dishes/vegetable-fried-rice.jpg", 43, 24, 1400),
    ("Grilled Chicken Rice", "Grilled chicken thigh with rice and pickles", "Mains", 420, 650, "grilled,rice,chicken", "/static/img/dishes/grilled-chicken-rice.jpg", 49, 18, 800),
    ("Beef Skewers", "Two grilled beef skewers with dipping sauce", "Snacks", 300, 380, "grilled,beef,spicy", "/static/img/dishes/beef-skewers.jpg", 46, 15, 700),
    ("Fresh Spring Rolls", "Rice-paper rolls with prawn and herbs", "Snacks", 280, 200, "cold,prawn,healthy", "/static/img/dishes/fresh-spring-rolls.jpg", 42, 12, 500),
    ("Fried Spring Rolls", "Crispy pork spring rolls, four pieces", "Snacks", 260, 260, "fried,pork", "/static/img/dishes/fried-spring-rolls.jpg", 47, 14, 600),
    ("Papaya Salad", "Green papaya salad with lime and peanuts", "Snacks", 250, 150, "cold,spicy,healthy", "/static/img/dishes/papaya-salad.jpg", 45, 16, 750),
    ("Mango Sticky Rice", "Sweet coconut sticky rice with ripe mango", "Desserts", 300, 420, "dessert,sweet,coconut", "/static/img/dishes/mango-sticky-rice.jpg", 48, 20, 1000),
    ("Coconut Ice Cream", "Coconut ice cream with peanuts", "Desserts", 220, 300, "dessert,cold,sweet", "/static/img/dishes/coconut-ice-cream.jpg", 44, 10, 400),
    ("Cambodian Iced Coffee", "Strong coffee with condensed milk over ice", "Drinks", 180, 180, "drink,cold,coffee", "/static/img/dishes/cambodian-iced-coffee.jpg", 49, 8, 300),
    ("Iced Green Tea", "Unsweetened green tea with lime", "Drinks", 120, 60, "drink,cold,healthy", "/static/img/dishes/iced-green-tea.jpg", 41, 9, 350),
    ("Coconut Water", "Fresh coconut, served cold", "Drinks", 150, 90, "drink,cold,healthy", "/static/img/dishes/coconut-water.jpg", 40, 11, 450),
]

# name, cuisine, image, rating_tenths, delivery_mins, distance_m
RESTAURANT_SEED = [
    ("Khmer Kitchen", "Khmer", "/static/img/dishes/fish-amok.jpg", 48, 20, 1200),
    ("Lok Lak House", "Grill", "/static/img/dishes/lok-lak-beef.jpg", 46, 15, 800),
    ("Noodle Corner", "Noodles", "/static/img/dishes/kuy-teav.jpg", 47, 18, 1000),
    ("Curry Garden", "Curry", "/static/img/dishes/khmer-red-curry.jpg", 45, 25, 1800),
    ("Rolls & Salads", "Snacks", "/static/img/dishes/fresh-spring-rolls.jpg", 44, 12, 600),
    ("Sweet Mango", "Desserts", "/static/img/dishes/mango-sticky-rice.jpg", 49, 22, 1500),
    ("Coffee & Tea", "Drinks", "/static/img/dishes/cambodian-iced-coffee.jpg", 46, 10, 500),
    ("Chicken Rice Bar", "Rice", "/static/img/dishes/grilled-chicken-rice.jpg", 45, 16, 900),
]

#: Which seeded dishes belong to which restaurant (FR-41). Demo data.
RESTAURANT_MENU = {
    "Khmer Kitchen": ("Fish Amok", "Papaya Salad"),
    "Lok Lak House": ("Lok Lak Chicken", "Lok Lak Beef", "Beef Skewers"),
    "Noodle Corner": ("Kuy Teav",),
    "Curry Garden": ("Khmer Red Curry",),
    "Rolls & Salads": ("Fresh Spring Rolls", "Fried Spring Rolls"),
    "Sweet Mango": ("Mango Sticky Rice", "Coconut Ice Cream"),
    "Coffee & Tea": ("Cambodian Iced Coffee", "Iced Green Tea", "Coconut Water"),
    "Chicken Rice Bar": ("Grilled Chicken Rice", "Vegetable Fried Rice"),
}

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


def is_postgres() -> bool:
    """True when DATABASE_URL points at PostgreSQL (Supabase)."""
    return bool(config.database_url())


class PgConnection:
    """Small sqlite3-like wrapper around a psycopg connection.

    The app is written with ``?`` placeholders and dict-like rows. This wrapper
    translates the placeholders for PostgreSQL and exposes the same ``execute``,
    ``executemany``, ``commit`` and ``close`` methods as sqlite3.
    """

    def __init__(self, raw: Any) -> None:
        self._raw = raw

    @staticmethod
    def _sql(sql: str) -> str:
        return sql.replace("?", "%s")

    def execute(self, sql: str, params: Any = ()) -> Any:
        cursor = self._raw.cursor()
        cursor.execute(self._sql(sql), params or None)
        return cursor

    def executemany(self, sql: str, params: Any) -> Any:
        cursor = self._raw.cursor()
        cursor.executemany(self._sql(sql), params)
        return cursor

    def commit(self) -> None:
        self._raw.commit()

    def close(self) -> None:
        self._raw.close()

    def __enter__(self) -> "PgConnection":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if exc_type is None:
            self._raw.commit()
        else:
            self._raw.rollback()
        self._raw.close()


def connect() -> Any:
    url = config.database_url()
    if url:
        if psycopg is None:  # pragma: no cover
            raise RuntimeError("Install psycopg to use DATABASE_URL")
        if "sslmode=" not in url:
            url += ("&" if "?" in url else "?") + "sslmode=require"
        raw = psycopg.connect(
            url,
            row_factory=dict_row,
            prepare_threshold=None,
            connect_timeout=15,
        )
        return PgConnection(raw)
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session() -> Iterator[Connection]:
    """Open a connection, commit on success and always close it."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


#: Dropped in this order so foreign keys never block a rebuild.
TABLES = (
    "order_items",
    "orders",
    "favorites",
    "reviews",
    "items",
    "restaurants",
    "customers",
    "auth_events",
    "users",
)


def _schema_statements() -> list[str]:
    """SCHEMA split into single statements, with PostgreSQL identity columns."""
    sql = SCHEMA
    if is_postgres():
        sql = sql.replace(
            "INTEGER PRIMARY KEY AUTOINCREMENT",
            "INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY",
        )
    return [part.strip() for part in sql.split(";") if part.strip()]


def _columns(conn: Connection, table: str) -> set[str]:
    """Column names of one table, on SQLite and PostgreSQL."""
    if is_postgres():
        rows = conn.execute(
            "SELECT column_name AS name FROM information_schema.columns"
            " WHERE table_schema = current_schema() AND table_name = ?",
            (table,),
        ).fetchall()
    else:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {str(row["name"]) for row in rows}


def init_db(force: bool = False) -> None:
    """Create the schema and seed the menu once (or rebuild everything)."""
    invalidate_menu_cache()
    with connect() as conn:
        if force:
            for table in TABLES:
                conn.execute(f"DROP TABLE IF EXISTS {table}")
        for statement in _schema_statements():
            conn.execute(statement)
        _migrate(conn)
        ensure_admin(conn)
        if conn.execute("SELECT COUNT(*) AS n FROM items").fetchone()["n"] == 0:
            _seed(conn)
        ensure_staff(conn)
        ensure_storefront_catalogue(conn)


def _migrate(conn: Connection) -> None:
    """Bring a database created by an older schema up to date (additive only)."""
    columns = _columns(conn, "items")
    if "image" not in columns:
        conn.execute("ALTER TABLE items ADD COLUMN image TEXT NOT NULL DEFAULT ''")
    if "rating_tenths" not in columns:
        conn.execute(
            "ALTER TABLE items ADD COLUMN rating_tenths INTEGER NOT NULL DEFAULT 45"
        )
    if "delivery_mins" not in columns:
        conn.execute(
            "ALTER TABLE items ADD COLUMN delivery_mins INTEGER NOT NULL DEFAULT 20"
        )
    if "distance_m" not in columns:
        conn.execute(
            "ALTER TABLE items ADD COLUMN distance_m INTEGER NOT NULL DEFAULT 1000"
        )
    conn.executemany(
        "UPDATE items SET image = ? WHERE name = ? AND (image IS NULL OR image = '')",
        [(row[6], row[0]) for row in MENU],
    )
    # Existing rows also need the delivery/sort fields, which no older schema had.
    conn.executemany(
        "UPDATE items SET rating_tenths = ?, delivery_mins = ?, distance_m = ?"
        " WHERE name = ?",
        [(row[7], row[8], row[9], row[0]) for row in MENU],
    )
    order_columns = _columns(conn, "orders")
    if "payment_method" not in order_columns:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN payment_method TEXT NOT NULL"
            " DEFAULT 'ACLEDA'"
        )
    conn.execute(
        "UPDATE orders SET payment_method = 'ACLEDA' WHERE payment_method = 'Cash on delivery'"
    )
    if "delivery_address" not in order_columns:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN delivery_address TEXT NOT NULL DEFAULT ''"
        )
    if "delivery_phone" not in order_columns:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN delivery_phone TEXT NOT NULL DEFAULT ''"
        )
    if "discount_cents" not in order_columns:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN discount_cents INTEGER NOT NULL DEFAULT 0"
        )
    if "promo_code" not in order_columns:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN promo_code TEXT NOT NULL DEFAULT ''"
        )
    # Older databases stored the labels "on the way" and "delivered".
    conn.execute("UPDATE orders SET status = 'delivering' WHERE status = 'on the way'")
    conn.execute("UPDATE orders SET status = 'arrived' WHERE status = 'delivered'")
    item_columns = _columns(conn, "items")
    if "restaurant_id" not in item_columns:
        conn.execute(
            "ALTER TABLE items ADD COLUMN restaurant_id INTEGER REFERENCES restaurants(id)"
        )
    for column, ddl in (
        ("slug", "TEXT NOT NULL DEFAULT ''"),
        ("source", "TEXT NOT NULL DEFAULT 'shop'"),
        ("is_new", "INTEGER NOT NULL DEFAULT 0"),
        ("original_price_cents", "INTEGER NOT NULL DEFAULT 0"),
        ("options_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("badge", "TEXT NOT NULL DEFAULT ''"),
        ("sold", "INTEGER"),
        ("sort_order", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if column not in item_columns:
            conn.execute(f"ALTER TABLE items ADD COLUMN {column} {ddl}")
    restaurant_columns = _columns(conn, "restaurants")
    for column, ddl in (
        ("slug", "TEXT NOT NULL DEFAULT ''"),
        ("source", "TEXT NOT NULL DEFAULT 'shop'"),
        ("meta_json", "TEXT NOT NULL DEFAULT '{}'"),
    ):
        if column not in restaurant_columns:
            conn.execute(f"ALTER TABLE restaurants ADD COLUMN {column} {ddl}")
    ensure_restaurants(conn)


def ensure_restaurants(conn: Connection) -> None:
    """Seed the demo restaurants and link each seeded dish to its restaurant."""
    count = conn.execute("SELECT COUNT(*) AS n FROM restaurants").fetchone()["n"]
    if count == 0:
        conn.executemany(
            "INSERT INTO restaurants"
            " (name, cuisine, image, rating_tenths, delivery_mins, distance_m)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(name) DO NOTHING",
            RESTAURANT_SEED,
        )
    ids = {
        row["name"]: int(row["id"])
        for row in conn.execute("SELECT id, name FROM restaurants")
    }
    pairs = [
        (ids[restaurant], item_name)
        for restaurant, names in RESTAURANT_MENU.items()
        if restaurant in ids
        for item_name in names
    ]
    conn.executemany(
        "UPDATE items SET restaurant_id = ?"
        " WHERE name = ? AND restaurant_id IS NULL",
        pairs,
    )


STOREFRONT_CATALOGUE_FILE = Path(__file__).with_name("storefront_catalogue.json")
#: A few storefront dishes marked "New" so the home page tab has content before
#: an admin adds one. Any dish added in /admin with "Show in New" joins them.
STOREFRONT_NEW_SLUGS = {"hp-01", "jp-01", "fr-01"}


def load_storefront_catalogue() -> dict[str, Any]:
    """Read the storefront seed catalogue (stores with their dishes)."""
    return json.loads(STOREFRONT_CATALOGUE_FILE.read_text(encoding="utf-8"))


def ensure_storefront_catalogue(conn: Connection) -> None:
    """Put the whole storefront catalogue into the database once.

    The storefront then reads stores and dishes from the database, so anything an
    admin edits or adds in /admin is what visitors see. Existing rows are left
    alone: this is a seed, not a reset.
    """
    if conn.execute(
        "SELECT 1 FROM restaurants WHERE source = 'storefront' LIMIT 1"
    ).fetchone() is None:
        for store in load_storefront_catalogue().get("stores", []):
            meta = {key: value for key, value in store.items() if key != "items"}
            conn.execute(
                "INSERT INTO restaurants (name, cuisine, image, rating_tenths,"
                " delivery_mins, distance_m, slug, source, meta_json)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 'storefront', ?)"
                " ON CONFLICT(name) DO UPDATE SET slug = excluded.slug,"
                " source = 'storefront', meta_json = excluded.meta_json",
                (
                    store["name"],
                    store.get("tag", ""),
                    store.get("cover", ""),
                    max(0, min(50, round(float(store.get("rating", 4.5)) * 10))),
                    max(1, int(store.get("minutes", 20))),
                    max(0, round(float(store.get("km", 1)) * 1000)),
                    store["id"],
                    json.dumps(meta, ensure_ascii=False),
                ),
            )
    store_rows = {
        row["slug"]: row
        for row in conn.execute(
            "SELECT * FROM restaurants WHERE source = 'storefront'"
        )
    }
    existing_slugs = {
        row["slug"]
        for row in conn.execute(
            "SELECT slug FROM items WHERE source = 'storefront'"
        )
    }
    if not store_rows or existing_slugs:
        return
    for store in load_storefront_catalogue().get("stores", []):
        restaurant = store_rows.get(store["id"])
        if restaurant is None:
            continue
        category = (store.get("cats") or ["Storefront"])[0]
        for order, item in enumerate(store.get("items", [])):
            conn.execute(
                "INSERT INTO items (name, description, category, price_cents,"
                " calories, tags, image, rating_tenths, delivery_mins, distance_m,"
                " available, restaurant_id, slug, source, is_new,"
                " original_price_cents, options_json, badge, sold, sort_order)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, 'storefront', ?, ?, ?, ?, ?, ?)",
                (
                    item["name"],
                    item.get("desc", ""),
                    category,
                    int(item.get("price", 0)),
                    max(0, int(item.get("calories", 0) or 0)),
                    ",".join(store.get("cats") or [category]).lower(),
                    item.get("img", ""),
                    int(restaurant["rating_tenths"]),
                    int(restaurant["delivery_mins"]),
                    int(restaurant["distance_m"]),
                    int(restaurant["id"]),
                    item.get("id", ""),
                    1 if item.get("id") in STOREFRONT_NEW_SLUGS else 0,
                    int(item.get("original", 0) or 0),
                    json.dumps(item.get("options") or []),
                    item.get("badge", ""),
                    item.get("sold"),
                    order,
                ),
            )


def storefront_catalogue(conn: Connection) -> list[dict[str, Any]]:
    """Stores with their available dishes in the shape the storefront JS uses."""
    stores = [
        row
        for row in conn.execute(
            "SELECT * FROM restaurants WHERE source = 'storefront' ORDER BY id"
        )
    ]
    items = conn.execute(
        "SELECT * FROM items WHERE source = 'storefront' AND available = 1"
        " ORDER BY restaurant_id, sort_order, id"
    ).fetchall()
    by_store: dict[int, list[dict[str, Any]]] = {}
    for row in items:
        try:
            options = json.loads(row["options_json"] or "[]")
        except (TypeError, ValueError):
            options = []
        by_store.setdefault(int(row["restaurant_id"]), []).append(
            {
                "id": row["slug"] or f"db-{row['id']}",
                "dbId": int(row["id"]),
                "name": row["name"],
                "desc": row["description"],
                "img": row["image"],
                "price": int(row["price_cents"]),
                "original": int(row["original_price_cents"] or 0),
                "sold": row["sold"],
                "calories": int(row["calories"]),
                "badge": row["badge"] or "",
                "options": options,
                "isNew": bool(row["is_new"]),
            }
        )
    out: list[dict[str, Any]] = []
    for row in stores:
        try:
            meta = json.loads(row["meta_json"] or "{}")
        except (TypeError, ValueError):
            meta = {}
        store = {
            "id": row["slug"] or f"store-{row['id']}",
            "name": row["name"],
            "tag": row["cuisine"],
            "cover": row["image"],
            "logo": row["image"],
            "rating": round(int(row["rating_tenths"]) / 10, 1),
            "reviews": 0,
            "km": round(int(row["distance_m"]) / 1000, 1),
            "minutes": int(row["delivery_mins"]),
            "fee": 0,
            "promo": "",
            "cats": [],
            "coupons": [],
        }
        store.update({key: value for key, value in meta.items() if key != "id"})
        store["id"] = row["slug"] or f"store-{row['id']}"
        store["name"] = row["name"]
        store["items"] = by_store.get(int(row["id"]), [])
        out.append(store)
    return out


def _seed(conn: Connection) -> None:
    conn.executemany(
        "INSERT INTO items (name, description, category, price_cents, calories, tags,"
        " image, rating_tenths, delivery_mins, distance_m)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        MENU,
    )
    ensure_restaurants(conn)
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
            " VALUES (?, ?, ?, ?, 'arrived')"
            " RETURNING id",
            (customers[customer], created, total_cents, total_calories),
        ).fetchone()["id"]
        conn.executemany(
            "INSERT INTO order_items (order_id, item_id, quantity, unit_price_cents, unit_calories)"
            " VALUES (?, ?, ?, ?, ?)",
            [
                (order_id, items[name]["id"], qty, items[name]["price_cents"], items[name]["calories"])
                for name, qty in lines
            ],
        )


# --- accounts --------------------------------------------------------------


def hash_password(password: str) -> str:
    """PBKDF2-HMAC-SHA256, stdlib only, so there is nothing extra to install."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), PASSWORD_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt, expected_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        expected = bytes.fromhex(expected_hex)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), int(iterations)
        )
    except (AttributeError, ValueError):
        return False
    return hmac.compare_digest(digest, expected)


def ensure_admin(conn: Connection) -> None:
    """Seed the demo admin once; an existing account is never overwritten."""
    exists = conn.execute(
        "SELECT 1 FROM users WHERE role = 'admin' LIMIT 1"
    ).fetchone()
    if exists is None:
        create_user(conn, config.admin_username(), config.admin_password(), role="admin")


def ensure_staff(conn: Connection) -> None:
    """Seed the demo owner and delivery accounts, and give the owner a restaurant."""
    for role, username, password in (
        ("owner", config.owner_username(), config.owner_password()),
        ("delivery", config.delivery_username(), config.delivery_password()),
    ):
        exists = conn.execute(
            "SELECT 1 FROM users WHERE role = ? LIMIT 1", (role,)
        ).fetchone()
        if exists is None:
            user = get_user_by_username(conn, username)
            if user is None:
                create_user(conn, username, password, role=role)
            else:
                conn.execute(
                    "UPDATE users SET role = ? WHERE id = ?", (role, user["id"])
                )
    owns_one = conn.execute(
        "SELECT 1 FROM restaurants WHERE owner_user_id IS NOT NULL LIMIT 1"
    ).fetchone()
    if owns_one is None:
        owner = conn.execute(
            "SELECT id FROM users WHERE role = 'owner' ORDER BY id LIMIT 1"
        ).fetchone()
        if owner is not None:
            conn.execute(
                "UPDATE restaurants SET owner_user_id = ?"
                " WHERE id = (SELECT MIN(id) FROM restaurants)",
                (owner["id"],),
            )

def create_user(
    conn: Connection, username: str, password: str, role: str = "customer"
) -> int:
    row = conn.execute(
        "INSERT INTO users (username, password_hash, role, created_at)"
        " VALUES (?, ?, ?, ?)"
        " RETURNING id",
        (
            username,
            hash_password(password),
            role,
            datetime.now().isoformat(timespec="seconds"),
        ),
    ).fetchone()
    return int(row["id"])


def get_user_by_username(conn: Connection, username: str) -> Row | None:
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def get_user(conn: Connection, user_id: int) -> Row | None:
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def update_password(conn: Connection, user_id: int, password: str) -> None:
    """Replace the stored password hash of one account (FR-30)."""
    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(password), user_id),
    )


# --- throttle events (failed logins) ---------------------------------------


def add_auth_event(conn: Connection, key: str) -> None:
    """Record one throttled action and drop events older than one hour."""
    now = datetime.now()
    conn.execute(
        "INSERT INTO auth_events (key, at) VALUES (?, ?)",
        (key, now.isoformat(timespec="seconds")),
    )
    cutoff = (now - timedelta(hours=1)).isoformat(timespec="seconds")
    conn.execute("DELETE FROM auth_events WHERE at < ?", (cutoff,))


def auth_event_times(
    conn: Connection, key: str, window_seconds: int
) -> list[str]:
    """Timestamps of `key` inside the last `window_seconds`, oldest first."""
    cutoff = (datetime.now() - timedelta(seconds=window_seconds)).isoformat(
        timespec="seconds"
    )
    rows = conn.execute(
        "SELECT at FROM auth_events WHERE key = ? AND at > ? ORDER BY at",
        (key, cutoff),
    ).fetchall()
    return [row["at"] for row in rows]


def clear_auth_events(conn: Connection, key: str) -> None:
    conn.execute("DELETE FROM auth_events WHERE key = ?", (key,))


# --- favorites -------------------------------------------------------------


def favorite_ids(conn: Connection, user_id: int) -> list[int]:
    rows = conn.execute(
        "SELECT item_id FROM favorites WHERE user_id = ? ORDER BY item_id",
        (user_id,),
    ).fetchall()
    return [int(row["item_id"]) for row in rows]


def add_favorite(conn: Connection, user_id: int, item_id: int) -> None:
    conn.execute(
        "INSERT INTO favorites (user_id, item_id) VALUES (?, ?)"
        " ON CONFLICT(user_id, item_id) DO NOTHING",
        (user_id, item_id),
    )


def toggle_favorite(conn: Connection, user_id: int, item_id: int) -> bool:
    """Add or remove a favorite; return True when it is now saved."""
    exists = conn.execute(
        "SELECT 1 FROM favorites WHERE user_id = ? AND item_id = ?",
        (user_id, item_id),
    ).fetchone()
    if exists:
        conn.execute(
            "DELETE FROM favorites WHERE user_id = ? AND item_id = ?",
            (user_id, item_id),
        )
        return False
    add_favorite(conn, user_id, item_id)
    return True


# --- restaurants, owner and delivery roles (FR-41, FR-42) ------------------

#: Statuses a restaurant owner may set on an order of their own dishes.
OWNER_STATUSES = ("preparing", "delivering")


def restaurant_for_owner(conn: Connection, user_id: int) -> Row | None:
    return conn.execute(
        "SELECT * FROM restaurants WHERE owner_user_id = ? LIMIT 1", (user_id,)
    ).fetchone()


def restaurant_items(
    conn: Connection, restaurant_id: int
) -> list[Row]:
    return conn.execute(
        "SELECT * FROM items WHERE restaurant_id = ? ORDER BY name", (restaurant_id,)
    ).fetchall()


def item_in_restaurant(
    conn: Connection, item_id: int, restaurant_id: int
) -> bool:
    row = conn.execute(
        "SELECT 1 FROM items WHERE id = ? AND restaurant_id = ?",
        (item_id, restaurant_id),
    ).fetchone()
    return row is not None


def restaurant_orders(
    conn: Connection, restaurant_id: int, limit: int = 25
) -> list[Row]:
    """Recent orders that include at least one dish of this restaurant."""
    return conn.execute(
        "SELECT o.*, c.name AS customer_name FROM orders o"
        " JOIN customers c ON c.id = o.customer_id"
        " WHERE EXISTS (SELECT 1 FROM order_items oi"
        "   JOIN items i ON i.id = oi.item_id"
        "   WHERE oi.order_id = o.id AND i.restaurant_id = ?)"
        " ORDER BY o.created_at DESC, o.id DESC LIMIT ?",
        (restaurant_id, limit),
    ).fetchall()


def restaurant_order_lines(
    conn: Connection, order_id: int, restaurant_id: int
) -> list[Row]:
    return conn.execute(
        "SELECT oi.*, i.name FROM order_items oi"
        " JOIN items i ON i.id = oi.item_id"
        " WHERE oi.order_id = ? AND i.restaurant_id = ? ORDER BY i.name",
        (order_id, restaurant_id),
    ).fetchall()


def order_in_restaurant(
    conn: Connection, order_id: int, restaurant_id: int
) -> bool:
    return bool(restaurant_order_lines(conn, order_id, restaurant_id))


def orders_ready_for_delivery(
    conn: Connection, limit: int = 25
) -> list[Row]:
    """Orders the kitchen has marked 'delivering' and a courier must deliver."""
    return conn.execute(
        "SELECT o.*, c.name AS customer_name FROM orders o"
        " JOIN customers c ON c.id = o.customer_id"
        " WHERE o.status = 'delivering'"
        " ORDER BY o.created_at, o.id LIMIT ?",
        (limit,),
    ).fetchall()


def order_status(conn: Connection, order_id: int) -> str | None:
    row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
    return None if row is None else str(row["status"])


# --- order status ----------------------------------------------------------

#: Whitelist of order statuses, in the order the kitchen moves through them.
ORDER_STATUSES = ("placed", "preparing", "delivering", "arrived")

#: Labels shown to people; the stored values above stay short and lower-case.
STATUS_LABELS = {
    "placed": "Order placed",
    "preparing": "Preparing",
    "delivering": "Delivering",
    "arrived": "Arrived",
}

def set_order_status(conn: Connection, order_id: int, status: str) -> bool:
    """Change one order's status; return False when the order does not exist."""
    cur = conn.execute(
        "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
    )
    return cur.rowcount > 0


# --- reviews ---------------------------------------------------------------

def save_review(
    conn: Connection, item_id: int, user_id: int, rating: int, comment: str
) -> None:
    """Add or replace one customer's review, then refresh the dish rating."""
    conn.execute(
        "INSERT INTO reviews (item_id, user_id, rating, comment, created_at)"
        " VALUES (?, ?, ?, ?, ?)"
        " ON CONFLICT(user_id, item_id) DO UPDATE SET rating = excluded.rating,"
        " comment = excluded.comment, created_at = excluded.created_at",
        (
            item_id,
            user_id,
            rating,
            comment,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    refresh_item_rating(conn, item_id)


def refresh_item_rating(conn: Connection, item_id: int) -> None:
    """Set rating_tenths to the average of the reviews, when any exist."""
    row = conn.execute(
        "SELECT AVG(rating) AS average FROM reviews WHERE item_id = ?", (item_id,)
    ).fetchone()
    if row is not None and row["average"] is not None:
        tenths = max(0, min(50, round(float(row["average"]) * 10)))
        conn.execute(
            "UPDATE items SET rating_tenths = ? WHERE id = ?", (tenths, item_id)
        )


def item_reviews(conn: Connection, item_id: int) -> list[Row]:
    return conn.execute(
        "SELECT r.*, u.username AS reviewer FROM reviews r"
        " JOIN users u ON u.id = r.user_id WHERE r.item_id = ?"
        " ORDER BY r.created_at DESC, r.id DESC",
        (item_id,),
    ).fetchall()


def user_review(
    conn: Connection, item_id: int, user_id: int
) -> Row | None:
    return conn.execute(
        "SELECT * FROM reviews WHERE item_id = ? AND user_id = ?", (item_id, user_id)
    ).fetchone()


# --- queries ---------------------------------------------------------------

# Whitelist of sort keys -> SQL. Never interpolate the raw query parameter.
SORTS = {
    "relevance": "category, name",
    "fastest": "delivery_mins, name",
    "distance": "distance_m, name",
    "top_rated": "rating_tenths DESC, name",
}


def list_items(
    conn: Connection, *, search: str = "", category: str = "", sort: str = "relevance"
) -> list[Row]:
    sql = "SELECT * FROM items WHERE available = 1 AND source = 'shop'"
    params: list[object] = []
    if search:
        sql += (
            " AND (LOWER(name) LIKE LOWER(?)"
            " OR LOWER(description) LIKE LOWER(?)"
            " OR LOWER(tags) LIKE LOWER(?))"
        )
        like = f"%{search}%"
        params += [like, like, like]
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += f" ORDER BY {SORTS.get(sort, SORTS['relevance'])}"
    return conn.execute(sql, params).fetchall()


def get_item(conn: Connection, item_id: int) -> Row | None:
    return conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()


_categories: list[str] | None = None


def invalidate_menu_cache() -> None:
    """Drop the cached category list; call it after any change to the menu."""
    global _categories
    _categories = None


def categories(conn: Connection | None = None) -> list[str]:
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


def _read_categories(conn: Connection) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT category FROM items WHERE available = 1 AND source = 'shop'"
        " ORDER BY category"
    )
    return [row["category"] for row in rows]


def get_or_create_customer(conn: Connection, name: str) -> int:
    row = conn.execute("SELECT id FROM customers WHERE name = ?", (name,)).fetchone()
    if row:
        return int(row["id"])
    row = conn.execute(
        "INSERT INTO customers (name) VALUES (?) RETURNING id", (name,)
    ).fetchone()
    return int(row["id"])


def create_order(
    conn: Connection,
    customer_id: int,
    lines: list[tuple[int, int]],
    payment_method: str = "ACLEDA",
    delivery_address: str = "",
    delivery_phone: str = "",
    discount_cents: int = 0,
    promo_code: str = "",
) -> int:
    """Insert an order from [(item_id, quantity)] and return its id."""
    priced: list[tuple[Row, int]] = []
    subtotal_cents = 0
    total_calories = 0
    for item_id, quantity in lines:
        item = get_item(conn, item_id)
        if item is None or not item["available"]:
            raise ValueError(f"item {item_id} is not available")
        priced.append((item, quantity))
        subtotal_cents += item["price_cents"] * quantity
        total_calories += item["calories"] * quantity

    discount_cents = max(0, min(subtotal_cents, int(discount_cents)))
    total_cents = subtotal_cents - discount_cents

    order_id = conn.execute(
        "INSERT INTO orders (customer_id, created_at, total_cents, total_calories, status,"
        " payment_method, delivery_address, delivery_phone, discount_cents, promo_code)"
        " VALUES (?, ?, ?, ?, 'placed', ?, ?, ?, ?, ?)"
        " RETURNING id",
        (
            customer_id,
            datetime.now().isoformat(timespec="seconds"),
            total_cents,
            total_calories,
            payment_method,
            delivery_address,
            delivery_phone,
            discount_cents,
            promo_code,
        ),
    ).fetchone()["id"]
    conn.executemany(
        "INSERT INTO order_items (order_id, item_id, quantity, unit_price_cents, unit_calories)"
        " VALUES (?, ?, ?, ?, ?)",
        [
            (order_id, item["id"], quantity, item["price_cents"], item["calories"])
            for item, quantity in priced
        ],
    )
    return int(order_id)


def storefront_unit_cents(item: Row, choices: dict[str, str] | None) -> int:
    """Unit price in cents for one storefront line, including its chosen options."""
    try:
        groups = json.loads(item["options_json"] or "[]")
    except (TypeError, ValueError):
        groups = []
    unit_cents = int(item["price_cents"])
    for group in groups:
        picked = str((choices or {}).get(str(group.get("id"))) or "")
        for choice in group.get("choices", []):
            if str(choice.get("id")) == picked:
                unit_cents += max(0, int(choice.get("price") or 0))
    return unit_cents


def create_storefront_order(
    conn: Connection,
    customer_id: int,
    lines: list[tuple[int, int, dict[str, str]]],
    payment_method: str = "Cash",
    delivery_address: str = "",
    delivery_phone: str = "",
    discount_cents: int = 0,
    promo_code: str = "",
) -> int:
    """Insert an order from storefront lines [(item_id, quantity, choices)]."""
    priced: list[tuple[Row, int, int]] = []
    subtotal_cents = 0
    total_calories = 0
    for item_id, quantity, choices in lines:
        item = get_item(conn, item_id)
        if item is None or not item["available"]:
            raise ValueError(f"item {item_id} is not available")
        quantity = max(1, min(20, int(quantity)))
        unit_cents = storefront_unit_cents(item, choices)
        priced.append((item, quantity, unit_cents))
        subtotal_cents += unit_cents * quantity
        total_calories += int(item["calories"]) * quantity

    discount_cents = max(0, min(subtotal_cents, int(discount_cents)))
    total_cents = subtotal_cents - discount_cents

    order_id = conn.execute(
        "INSERT INTO orders (customer_id, created_at, total_cents, total_calories, status,"
        " payment_method, delivery_address, delivery_phone, discount_cents, promo_code)"
        " VALUES (?, ?, ?, ?, 'placed', ?, ?, ?, ?, ?)"
        " RETURNING id",
        (
            customer_id,
            datetime.now().isoformat(timespec="seconds"),
            total_cents,
            total_calories,
            payment_method,
            delivery_address,
            delivery_phone,
            discount_cents,
            promo_code,
        ),
    ).fetchone()["id"]
    conn.executemany(
        "INSERT INTO order_items (order_id, item_id, quantity, unit_price_cents, unit_calories)"
        " VALUES (?, ?, ?, ?, ?)",
        [
            (order_id, item["id"], quantity, unit_cents, item["calories"])
            for item, quantity, unit_cents in priced
        ],
    )
    return int(order_id)


def order_with_lines(conn: Connection, order_id: int) -> tuple[Row, list[Row]]:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        raise LookupError(order_id)
    lines = conn.execute(
        "SELECT oi.*, i.name, i.category FROM order_items oi"
        " JOIN items i ON i.id = oi.item_id WHERE oi.order_id = ? ORDER BY i.name",
        (order_id,),
    ).fetchall()
    return order, lines


def orders_for_customer(conn: Connection, customer_id: int) -> list[Row]:
    return conn.execute(
        "SELECT * FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC",
        (customer_id,),
    ).fetchall()


def recent_orders(conn: Connection, limit: int = 20) -> list[Row]:
    return conn.execute(
        "SELECT o.*, c.name AS customer_name FROM orders o JOIN customers c ON c.id = o.customer_id"
        " ORDER BY o.created_at DESC, o.id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def set_availability(conn: Connection, item_id: int, available: bool) -> None:
    conn.execute("UPDATE items SET available = ? WHERE id = ?", (1 if available else 0, item_id))
    invalidate_menu_cache()


def admin_summary(conn: Connection) -> dict[str, Any]:
    """Totals for the admin dashboard (orders, money, calories, menu, reviews)."""
    orders = conn.execute(
        "SELECT COUNT(*) AS orders, COALESCE(SUM(total_cents), 0) AS revenue_cents,"
        " COALESCE(SUM(total_calories), 0) AS calories FROM orders"
    ).fetchone()
    items = conn.execute(
        "SELECT COUNT(*) AS total,"
        " COALESCE(SUM(CASE WHEN available = 1 THEN 1 ELSE 0 END), 0) AS available"
        " FROM items"
    ).fetchone()
    reviews = conn.execute(
        "SELECT COUNT(*) AS count, COALESCE(AVG(rating), 0) AS average FROM reviews"
    ).fetchone()
    statuses = conn.execute(
        "SELECT status, COUNT(*) AS count FROM orders GROUP BY status"
    ).fetchall()
    return {
        "orders": orders["orders"],
        "revenue_cents": orders["revenue_cents"],
        "calories": orders["calories"],
        "menu_items": items["total"],
        "available_items": items["available"],
        "reviews": reviews["count"],
        "average_rating": round(float(reviews["average"] or 0), 1),
        "statuses": {row["status"]: row["count"] for row in statuses},
    }


def admin_top_items(conn: Connection, limit: int = 6) -> list[Row]:
    """Best-selling dishes by quantity, with money and calories sold."""
    return conn.execute(
        "SELECT i.id, i.name, i.category, SUM(oi.quantity) AS quantity,"
        " SUM(oi.quantity * oi.unit_price_cents) AS revenue_cents,"
        " SUM(oi.quantity * oi.unit_calories) AS calories"
        " FROM order_items oi JOIN items i ON i.id = oi.item_id"
        " GROUP BY i.id, i.name, i.category ORDER BY quantity DESC, i.name LIMIT ?",
        (limit,),
    ).fetchall()


def admin_revenue_days(conn: Connection, days: int = 7) -> list[dict[str, Any]]:
    """Revenue per calendar day for the last `days` days, oldest first.

    Built in Python from the order rows so both SQLite and PostgreSQL return the
    same buckets with the same labels.
    """
    today = datetime.now().date()
    buckets = {
        (today - timedelta(days=offset)).isoformat(): {
            "date": (today - timedelta(days=offset)).isoformat(),
            "label": (today - timedelta(days=offset)).strftime("%d %b"),
            "revenue_cents": 0,
            "orders": 0,
        }
        for offset in range(days - 1, -1, -1)
    }
    rows = conn.execute(
        "SELECT created_at, total_cents FROM orders"
    ).fetchall()
    for row in rows:
        key = str(row["created_at"])[:10]
        if key in buckets:
            buckets[key]["revenue_cents"] += int(row["total_cents"])
            buckets[key]["orders"] += 1
    result = [buckets[key] for key in sorted(buckets)]
    top = max((day["revenue_cents"] for day in result), default=0)
    for day in result:
        day["percent"] = round(day["revenue_cents"] / top * 100) if top else 0
    return result


def admin_reviews(conn: Connection, limit: int = 12) -> list[Row]:
    """Newest reviews for moderation, with dish and reviewer names."""
    return conn.execute(
        "SELECT r.*, u.username AS reviewer, i.name AS item_name FROM reviews r"
        " JOIN users u ON u.id = r.user_id JOIN items i ON i.id = r.item_id"
        " ORDER BY r.created_at DESC, r.id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def delete_review(conn: Connection, review_id: int) -> bool:
    """Remove one review and recalculate the dish rating."""
    row = conn.execute(
        "SELECT item_id FROM reviews WHERE id = ?", (review_id,)
    ).fetchone()
    if row is None:
        return False
    conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    left = conn.execute(
        "SELECT COUNT(*) AS n FROM reviews WHERE item_id = ?", (row["item_id"],)
    ).fetchone()
    if left is not None and left["n"]:
        refresh_item_rating(conn, row["item_id"])
    else:
        conn.execute(
            "UPDATE items SET rating_tenths = 45 WHERE id = ?", (row["item_id"],)
        )
    return True

# --- restaurant profile and owner dishes (FR-43 to FR-45) ------------------

def all_restaurants(conn: Connection) -> list[Row]:
    return conn.execute(
        "SELECT * FROM restaurants WHERE source = 'shop' ORDER BY id"
    ).fetchall()


def admin_restaurants(conn: Connection) -> list[Row]:
    """Every store an admin can put a dish in, storefront stores included."""
    return conn.execute("SELECT * FROM restaurants ORDER BY source, id").fetchall()


def add_item_admin(
    conn: Connection,
    restaurant_id: int,
    name: str,
    description: str,
    category: str,
    price_cents: int,
    calories: int,
    tags: str,
    image: str,
    delivery_mins: int,
    distance_m: int,
    *,
    is_new: bool = True,
    available: bool = True,
    original_price_cents: int = 0,
) -> int:
    """Create a dish from the admin dashboard and flag it for the New section."""
    restaurant = conn.execute(
        "SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)
    ).fetchone()
    if restaurant is None:
        raise ValueError("store not found")
    source = restaurant["source"]
    slug = f"admin-{secrets.token_hex(4)}" if source == "storefront" else ""
    options = "[]"
    badge = "New" if is_new else ""
    cur = conn.execute(
        "INSERT INTO items (name, description, category, price_cents, calories, tags,"
        " image, rating_tenths, delivery_mins, distance_m, available, restaurant_id,"
        " slug, source, is_new, original_price_cents, options_json, badge, sold,"
        " sort_order)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0)"
        " RETURNING id",
        (
            name,
            description,
            category,
            price_cents,
            calories,
            tags,
            image,
            delivery_mins,
            distance_m,
            1 if available else 0,
            restaurant_id,
            slug,
            source,
            1 if is_new else 0,
            original_price_cents,
            options,
            badge,
        ),
    )
    invalidate_menu_cache()
    return int(cur.fetchone()["id"])


def update_item_admin(
    conn: Connection,
    item_id: int,
    restaurant_id: int,
    name: str,
    description: str,
    category: str,
    price_cents: int,
    calories: int,
    tags: str,
    image: str,
    delivery_mins: int,
    distance_m: int,
    *,
    is_new: bool = True,
    available: bool = True,
) -> bool:
    """Admin edit: may also move the dish to another store or the New section."""
    restaurant = conn.execute(
        "SELECT source FROM restaurants WHERE id = ?", (restaurant_id,)
    ).fetchone()
    if restaurant is None:
        return False
    cur = conn.execute(
        "UPDATE items SET name = ?, description = ?, category = ?, price_cents = ?,"
        " calories = ?, tags = ?, image = ?, delivery_mins = ?, distance_m = ?,"
        " restaurant_id = ?, source = ?, is_new = ?, available = ?,"
        " badge = CASE WHEN ? = 1 AND badge = '' THEN 'New'"
        " WHEN ? = 0 AND badge = 'New' THEN '' ELSE badge END"
        " WHERE id = ?",
        (
            name,
            description,
            category,
            price_cents,
            calories,
            tags,
            image,
            delivery_mins,
            distance_m,
            restaurant_id,
            restaurant["source"],
            1 if is_new else 0,
            1 if available else 0,
            1 if is_new else 0,
            1 if is_new else 0,
            item_id,
        ),
    )
    invalidate_menu_cache()
    return cur.rowcount > 0


def delete_item(conn: Connection, item_id: int) -> tuple[bool, str]:
    """Delete a dish that has never been ordered; keep order history otherwise."""
    row = conn.execute("SELECT id FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return False, "Dish not found."
    ordered = conn.execute(
        "SELECT 1 FROM order_items WHERE item_id = ? LIMIT 1", (item_id,)
    ).fetchone()
    if ordered is not None:
        conn.execute("UPDATE items SET available = 0 WHERE id = ?", (item_id,))
        invalidate_menu_cache()
        return False, "This dish has order history, so it was hidden instead of deleted."
    conn.execute("DELETE FROM favorites WHERE item_id = ?", (item_id,))
    conn.execute("DELETE FROM reviews WHERE item_id = ?", (item_id,))
    conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    invalidate_menu_cache()
    return True, ""

def restaurant_name_taken(
    conn: Connection, name: str, exclude_id: int = 0
) -> bool:
    row = conn.execute(
        "SELECT 1 FROM restaurants WHERE name = ? AND id != ?",
        (name, exclude_id),
    ).fetchone()
    return row is not None

def update_restaurant(
    conn: Connection,
    restaurant_id: int,
    name: str,
    cuisine: str,
    image: str,
    delivery_mins: int,
    distance_m: int,
) -> bool:
    cur = conn.execute(
        "UPDATE restaurants SET name = ?, cuisine = ?, image = ?,"
        " delivery_mins = ?, distance_m = ? WHERE id = ?",
        (name, cuisine, image, delivery_mins, distance_m, restaurant_id),
    )
    return cur.rowcount > 0

def add_item(
    conn: Connection,
    restaurant_id: int,
    name: str,
    description: str,
    category: str,
    price_cents: int,
    calories: int,
    tags: str,
    image: str,
    delivery_mins: int,
    distance_m: int,
) -> int:
    cur = conn.execute(
        "INSERT INTO items (name, description, category, price_cents, calories, tags,"
        " image, rating_tenths, delivery_mins, distance_m, restaurant_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)"
        " RETURNING id",
        (
            name,
            description,
            category,
            price_cents,
            calories,
            tags,
            image,
            delivery_mins,
            distance_m,
            restaurant_id,
        ),
    )
    invalidate_menu_cache()
    return int(cur.fetchone()["id"])

def update_item(
    conn: Connection,
    item_id: int,
    restaurant_id: int,
    name: str,
    description: str,
    category: str,
    price_cents: int,
    calories: int,
    tags: str,
    image: str,
    delivery_mins: int,
    distance_m: int,
) -> bool:
    cur = conn.execute(
        "UPDATE items SET name = ?, description = ?, category = ?, price_cents = ?,"
        " calories = ?, tags = ?, image = ?, delivery_mins = ?, distance_m = ?"
        " WHERE id = ? AND restaurant_id = ?",
        (
            name,
            description,
            category,
            price_cents,
            calories,
            tags,
            image,
            delivery_mins,
            distance_m,
            item_id,
            restaurant_id,
        ),
    )
    invalidate_menu_cache()
    return cur.rowcount > 0
