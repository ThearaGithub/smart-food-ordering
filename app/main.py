"""Smart Food Ordering System - FastAPI application."""

from __future__ import annotations

import logging
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from . import config, db, recommend

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = 2000

logger = logging.getLogger("smartfood")
if not logging.getLogger().handlers:
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Smart Food Ordering System", lifespan=lifespan)

#: Browsing is public; these prefixes need an account.
PROTECTED_PREFIXES = ("/cart", "/checkout", "/orders", "/admin")


@app.middleware("http")
async def require_login(request: Request, call_next):
    """Let anyone browse the menu, but require an account to buy or see orders."""
    path = request.url.path
    needs_login = any(
        path == prefix or path.startswith(prefix + "/")
        for prefix in PROTECTED_PREFIXES
    )
    if needs_login and not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=303)
    return await call_next(request)


app.add_middleware(
    SessionMiddleware,
    secret_key=config.secret_key(),
    same_site="lax",
    https_only=config.https_only(),
)
app.mount("/static", StaticFiles(directory=str(ROOT / "app" / "static")), name="static")
templates = Jinja2Templates(directory=str(ROOT / "app" / "templates"))


def money(cents: int) -> str:
    return f"${cents / 100:,.2f}"


def rating(tenths: int) -> str:
    """4.6 is stored as 46 so the schema stays integer-only."""
    return f"{tenths / 10:.1f}"


def distance(meters: int) -> str:
    if meters < 1000:
        return f"{meters} m"
    return f"{meters / 1000:.1f} km"


templates.env.filters["money"] = money
templates.env.filters["rating"] = rating
templates.env.filters["distance"] = distance


# --- accounts --------------------------------------------------------------


def current_user(request: Request) -> dict | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return {
        "id": user_id,
        "name": request.session.get("user_name", ""),
        "role": request.session.get("role", "customer"),
    }


def start_session(request: Request, user: sqlite3.Row, customer_id: int) -> None:
    request.session["user_id"] = int(user["id"])
    request.session["user_name"] = user["username"]
    request.session["role"] = user["role"]
    request.session["customer_id"] = customer_id
    request.session["customer_name"] = user["username"]


def require_admin(request: Request) -> None:
    if request.session.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


def safe_next(target: str) -> str:
    """Only follow local paths, never an absolute URL."""
    return target if target.startswith("/") and not target.startswith("//") else "/"


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """One access-log line per request; the deploy platform collects stdout."""
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    logger.info(
        "%s %s %s %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    # Server-side time, so a benchmark measures the app and not its own client.
    response.headers["X-Response-Time-ms"] = f"{elapsed_ms:.1f}"
    return response


@app.get("/health")
def health():
    """Liveness and readiness probe used by the host and by scripts/monitor.py."""
    try:
        with db.session() as conn:
            items = conn.execute("SELECT COUNT(*) AS n FROM items").fetchone()["n"]
    except sqlite3.Error as exc:
        logger.error("health check failed: %s", exc)
        return JSONResponse(
            {"status": "degraded", "env": config.environment(), "database": "error"},
            status_code=503,
        )
    return {
        "status": "ok",
        "env": config.environment(),
        "database": "ok",
        "items": items,
    }


# --- cart helpers ----------------------------------------------------------


def get_cart(request: Request) -> dict[int, int]:
    raw = request.session.get("cart", {})
    return {int(item_id): int(qty) for item_id, qty in raw.items() if int(qty) > 0}


def save_cart(request: Request, cart: dict[int, int]) -> None:
    request.session["cart"] = {str(k): v for k, v in cart.items() if v > 0}


def cart_lines(conn, cart: dict[int, int]) -> list[dict]:
    lines = []
    for item_id, qty in cart.items():
        item = db.get_item(conn, item_id)
        if item is None:
            continue
        lines.append(
            {
                "item": item,
                "quantity": qty,
                "line_cents": item["price_cents"] * qty,
                "line_calories": item["calories"] * qty,
            }
        )
    return lines


def totals(lines: list[dict]) -> tuple[int, int, int]:
    return (
        sum(line["line_cents"] for line in lines),
        sum(line["line_calories"] for line in lines),
        sum(line["quantity"] for line in lines),
    )


def page(request: Request, template: str, **extra):
    cart = get_cart(request)
    context = {
        "cart_count": sum(cart.values()),
        "categories": db.categories(),
        "user": current_user(request),
        **extra,
    }
    return templates.TemplateResponse(request, template, context)


# --- login and sign up -----------------------------------------------------


@app.get("/login")
def login_page(request: Request, tab: str = "login", next: str = "/"):
    mode = "signup" if tab == "signup" else "login"
    return page(request, "login.html", mode=mode, next=safe_next(next))


@app.post("/login")
def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form("/"),
):
    username = username.strip()
    with db.session() as conn:
        user = db.get_user_by_username(conn, username)
        if user is None or not db.verify_password(password, user["password_hash"]):
            return page(
                request,
                "login.html",
                mode="login",
                next=safe_next(next),
                username=username,
                error="Wrong username or password.",
            )
        customer_id = db.get_or_create_customer(conn, user["username"])
    start_session(request, user, customer_id)
    return RedirectResponse(safe_next(next), status_code=303)


@app.get("/signup")
def signup_page(request: Request, next: str = "/"):
    return page(request, "login.html", mode="signup", next=safe_next(next))


@app.post("/signup")
def signup_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    confirm: str = Form(""),
    next: str = Form("/"),
):
    username = username.strip()
    error = None
    if len(username) < 3:
        error = "Username must be at least 3 characters."
    elif len(password) < 6:
        error = "Password must be at least 6 characters."
    elif password != confirm:
        error = "The two passwords do not match."
    if error is None:
        with db.session() as conn:
            if db.get_user_by_username(conn, username) is not None:
                error = "That username is already taken."
            else:
                user_id = db.create_user(conn, username, password)
                user = db.get_user(conn, user_id)
                customer_id = db.get_or_create_customer(conn, username)
        if error is None:
            start_session(request, user, customer_id)
            return RedirectResponse(safe_next(next), status_code=303)
    return page(
        request,
        "login.html",
        mode="signup",
        next=safe_next(next),
        username=username,
        error=error,
    )


@app.get("/logout")
def logout(request: Request):
    for key in ("user_id", "user_name", "role", "customer_id", "customer_name"):
        request.session.pop(key, None)
    return RedirectResponse("/login", status_code=303)


# --- menu ------------------------------------------------------------------


@app.get("/")
def menu(request: Request, q: str = "", category: str = "", sort: str = "relevance"):
    if sort not in db.SORTS:
        sort = "relevance"
    with db.session() as conn:
        items = db.list_items(conn, search=q.strip(), category=category, sort=sort)
    return page(request, "menu.html", items=items, q=q, active_category=category, sort=sort)


@app.get("/items/{item_id}")
def item_detail(request: Request, item_id: int):
    with db.session() as conn:
        item = db.get_item(conn, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Item not found")
        suggestions = recommend.recommend(
            conn,
            cart_ids=[item_id],
            customer_id=request.session.get("customer_id"),
            limit=3,
        )
    return page(request, "item.html", item=item, suggestions=suggestions)


# --- cart ------------------------------------------------------------------


@app.post("/cart/add")
def cart_add(request: Request, item_id: int = Form(...), quantity: int = Form(1)):
    with db.session() as conn:
        item = db.get_item(conn, item_id)
    if item is None or not item["available"]:
        raise HTTPException(status_code=404, detail="Item not available")
    cart = get_cart(request)
    cart[item_id] = cart.get(item_id, 0) + max(1, min(quantity, 20))
    save_cart(request, cart)
    return RedirectResponse(request.headers.get("referer", "/"), status_code=303)


@app.get("/cart")
def cart_view(request: Request):
    with db.session() as conn:
        lines = cart_lines(conn, get_cart(request))
        total_cents, total_calories, count = totals(lines)
        suggestions = recommend.recommend(
            conn,
            cart_ids=list(get_cart(request)),
            customer_id=request.session.get("customer_id"),
            limit=3,
        )
    target = int(request.session.get("target", DEFAULT_TARGET))
    return page(
        request,
        "cart.html",
        lines=lines,
        total_cents=total_cents,
        total_calories=total_calories,
        count=count,
        target=target,
        remaining=target - total_calories,
        percent=min(100, round(total_calories / target * 100)) if target else 0,
        suggestions=suggestions,
    )


@app.post("/cart/update")
def cart_update(request: Request, item_id: int = Form(...), quantity: int = Form(...)):
    cart = get_cart(request)
    if quantity <= 0:
        cart.pop(item_id, None)
    else:
        cart[item_id] = min(quantity, 20)
    save_cart(request, cart)
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/remove")
def cart_remove(request: Request, item_id: int = Form(...)):
    cart = get_cart(request)
    cart.pop(item_id, None)
    save_cart(request, cart)
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/target")
def cart_target(request: Request, target: int = Form(...)):
    request.session["target"] = max(500, min(target, 6000))
    return RedirectResponse("/cart", status_code=303)


# --- checkout and orders ---------------------------------------------------


@app.post("/checkout")
def checkout(request: Request, name: str = Form("")):
    cart = get_cart(request)
    lines = [(item_id, qty) for item_id, qty in cart.items()]
    with db.session() as conn:
        if not lines:
            return RedirectResponse("/cart", status_code=303)
        try:
            customer_name = name.strip() or request.session.get("customer_name") or "Guest"
            customer_id = db.get_or_create_customer(conn, customer_name)
            order_id = db.create_order(conn, customer_id, lines)
        except ValueError:
            raise HTTPException(status_code=409, detail="An item in your cart is no longer available")
    request.session["customer_id"] = customer_id
    request.session["customer_name"] = customer_name
    save_cart(request, {})
    return RedirectResponse(f"/orders/{order_id}", status_code=303)


@app.get("/orders")
def orders(request: Request):
    customer_id = request.session.get("customer_id")
    with db.session() as conn:
        rows = db.orders_for_customer(conn, customer_id) if customer_id else []
    return page(
        request,
        "orders.html",
        orders=rows,
        customer_name=request.session.get("customer_name"),
    )


@app.get("/orders/{order_id}")
def order_detail(request: Request, order_id: int):
    with db.session() as conn:
        try:
            order, lines = db.order_with_lines(conn, order_id)
        except LookupError:
            raise HTTPException(status_code=404, detail="Order not found")
    return page(request, "order.html", order=order, lines=lines)


# --- admin (requires an admin account) -------------------------------------


@app.get("/admin")
def admin(request: Request):
    require_admin(request)
    with db.session() as conn:
        rows = db.recent_orders(conn, limit=25)
        items = conn.execute("SELECT * FROM items ORDER BY name").fetchall()
    return page(request, "admin.html", orders=rows, items=items)


@app.post("/admin/items/{item_id}/availability")
def admin_availability(request: Request, item_id: int, available: int = Form(...)):
    require_admin(request)
    with db.session() as conn:
        db.set_availability(conn, item_id, bool(available))
    return RedirectResponse("/admin", status_code=303)
