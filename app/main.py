"""Smart Food Ordering System - FastAPI application."""

from __future__ import annotations

import logging
import secrets
import time
from contextlib import asynccontextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import quote, urlencode

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from . import accounts, config, db, recommend

ROOT = Path(__file__).resolve().parent.parent
IMAGES_DIR = ROOT / "app" / "static" / "img" / "dishes"
DEFAULT_TARGET = 2000

# Photo categories on the menu page. key, label, file in static/img/All_Dishes,
# category filter, search filter. Long labels wrap on the tile.
PHOTO_CATEGORIES = (
    ("all", "All dishes", "food_poster.jpeg", "", ""),
    ("burger", "Burger", "Burger.jpeg", "Mains", ""),
    ("pizza", "Pizza", "pizza.jpeg", "Mains", ""),
    ("chinese", "Chinese food", "Chiness_food.jpeg", "", "noodle"),
    ("japan", "Japan food", "Japan_food.jpeg", "", "soup"),
    ("korean", "Korean food", "Korean_food.jpeg", "", "spicy"),
    ("coffee", "Coffee", "coffee.jpeg", "", "coffee"),
    ("milktea", "Milk tea", "milk_tea.jpeg", "", "tea"),
    ("snack", "Snack", "snack.jpeg", "Snacks", ""),
)

logger = logging.getLogger("smartfood")
if not logging.getLogger().handlers:
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Smart Food Ordering System", lifespan=lifespan)

#: Browsing is public; these prefixes need an account.
PROTECTED_PREFIXES = (
    "/staff/cart",
    "/staff/checkout",
    "/staff/payment",
    "/staff/orders",
    "/admin",
    "/owner",
    "/delivery",
)

#: Payment methods offered on the payment page (FR-24). No real payment is taken.
PAYMENT_METHODS = (
    "ACLEDA",
    "ABA KHQR",
    "Wing",
    "Bakong",
    "Visa / Mastercard",
)

PAYMENT_ERRORS = {
    "method": "Choose a payment method.",
    "address": "Enter a delivery address.",
    "phone": "Enter a valid phone number.",
    "promo": "That promo code is not valid.",
}

#: Demo promo codes (FR-35). No real payment is taken.
PROMO_CODES = {
    "SAVE5": {"cents": 50, "label": "$0.50 off"},
    "SAVE10": {"percent": 10, "label": "10% off"},
}


def discount_for(code: str, subtotal_cents: int) -> int:
    """Discount in cents for a promo code; 0 when unknown or cart is empty."""
    promo = PROMO_CODES.get((code or "").strip().upper())
    if not promo or subtotal_cents <= 0:
        return 0
    if "cents" in promo:
        return min(subtotal_cents, int(promo["cents"]))
    return min(subtotal_cents, subtotal_cents * int(promo["percent"]) // 100)

#: Password login: 5 wrong tries per identifier per 10 minutes.
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW_SECONDS = 600


@app.middleware("http")
async def require_login(request: Request, call_next):
    """Let anyone browse the menu, but require an account to buy or see orders."""
    path = request.url.path
    needs_login = any(
        path == prefix or path.startswith(prefix + "/")
        for prefix in PROTECTED_PREFIXES
    )
    if needs_login and not request.session.get("user_id"):
        if path.startswith("/staff/"):
            return RedirectResponse(
                "/staff/login?next=" + quote(path, safe="/"), status_code=303
            )
        return RedirectResponse("/login", status_code=303)
    return await call_next(request)


app.add_middleware(
    SessionMiddleware,
    secret_key=config.secret_key(),
    same_site="lax",
    https_only=config.https_only(),
)
app.mount("/static", StaticFiles(directory=str(ROOT / "app" / "static")), name="static")
# The storefront in app/storefront/ is the public home page at "/".
# Its index.html loads css/, js/ and assets/ relative to the root, so each
# folder is mounted at the matching top-level path.
STOREFRONT_DIR = ROOT / "app" / "storefront"
app.mount("/assets", StaticFiles(directory=str(STOREFRONT_DIR / "assets")), name="storefront-assets")
app.mount("/css", StaticFiles(directory=str(STOREFRONT_DIR / "css")), name="storefront-css")
app.mount("/js", StaticFiles(directory=str(STOREFRONT_DIR / "js")), name="storefront-js")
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


def sold(item_id: int) -> str:
    """Demo "amount sold" label, stable per dish, rounded down to tens with a plus."""
    raw = ((item_id * 7919 + 104729) % 900) + 40
    return f"{(raw // 10) * 10}+"


def mask_name(name: str) -> str:
    """Hide most of a phone-number account name on a public review."""
    name = (name or "").strip()
    if len(name) <= 4:
        return "Customer"
    return f"{name[:3]}***{name[-3:]}"


templates.env.filters["money"] = money
templates.env.filters["rating"] = rating
templates.env.filters["distance"] = distance
templates.env.filters["sold"] = sold
templates.env.filters["mask"] = mask_name


def status_label(status: str) -> str:
    """Human label for an order status (placed, preparing, delivering, arrived)."""
    return db.STATUS_LABELS.get(status, status)


templates.env.filters["status_label"] = status_label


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


def start_session(request: Request, user: db.Row, customer_id: int) -> None:
    guest_favorites = request.session.get("favorites", [])
    request.session["user_id"] = int(user["id"])
    request.session["user_name"] = user["username"]
    request.session["role"] = user["role"]
    request.session["customer_id"] = customer_id
    request.session["customer_name"] = user["username"]
    request.session.pop("favorites", None)
    if isinstance(guest_favorites, list) and guest_favorites:
        with db.session() as conn:
            for item_id in guest_favorites:
                try:
                    db.add_favorite(conn, int(user["id"]), int(item_id))
                except (TypeError, ValueError):
                    continue


def require_admin(request: Request) -> None:
    if request.session.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


def require_role(request: Request, role: str) -> None:
    if request.session.get("role") != role:
        raise HTTPException(status_code=403, detail=f"{role.title()} access required")


def safe_next(target: str) -> str:
    """Only follow local paths, never an absolute URL."""
    return target if target.startswith("/") and not target.startswith("//") else "/staff/shop"


def get_csrf_token(request: Request) -> str:
    """One random token per session, stored in the signed session cookie."""
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


def check_csrf(request: Request, token: str = "") -> None:
    """Reject a POST that does not carry this session's token (form or header)."""
    expected = request.session.get("csrf")
    sent = token or request.headers.get("x-csrf-token", "")
    if (
        not expected
        or not sent
        or not secrets.compare_digest(str(expected), str(sent))
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "The form expired or was not sent from this site."
                " Reload the page and try again."
            ),
        )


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
    token = request.scope.get("session", {}).get("csrf")
    if token:
        response.headers["X-CSRF-Token"] = token
    return response


@app.get("/health")
def health():
    """Liveness and readiness probe used by the host and by scripts/monitor.py."""
    try:
        with db.session() as conn:
            items = conn.execute(
                "SELECT COUNT(*) AS n FROM items WHERE source = 'shop'"
            ).fetchone()["n"]
    except db.DB_ERRORS as exc:
        logger.error("health check failed: %s", exc)
        return JSONResponse(
            {
                "status": "degraded",
                "env": config.environment(),
                "database": "error",
                "backend": config.database_backend(),
            },
            status_code=503,
        )
    return {
        "status": "ok",
        "env": config.environment(),
        "database": "ok",
        "backend": config.database_backend(),
        "items": items,
    }


# --- cart helpers ----------------------------------------------------------


def get_cart(request: Request) -> dict[int, int]:
    raw = request.session.get("cart", {})
    return {int(item_id): int(qty) for item_id, qty in raw.items() if int(qty) > 0}


def save_cart(request: Request, cart: dict[int, int]) -> None:
    request.session["cart"] = {str(k): v for k, v in cart.items() if v > 0}


def get_favorites(request: Request) -> list[int]:
    """Signed-in accounts keep favorites in the database; guests use the session."""
    user_id = request.session.get("user_id")
    if user_id:
        with db.session() as conn:
            return db.favorite_ids(conn, int(user_id))
    raw = request.session.get("favorites", [])
    if not isinstance(raw, list):
        return []
    return [int(item_id) for item_id in raw]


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
    cart_total_cents = 0
    if cart:
        with db.session() as conn:
            total_cents, _, _ = totals(cart_lines(conn, cart))
        cart_total_cents = total_cents
    context = {
        "cart_count": sum(cart.values()),
        "cart_total_cents": cart_total_cents,
        "favorites": get_favorites(request),
        "categories": db.categories(),
        "user": current_user(request),
        "csrf_token": get_csrf_token(request),
        **extra,
    }
    return templates.TemplateResponse(request, template, context)


# --- error pages -----------------------------------------------------------

ERROR_TITLES = {
    400: "Form problem",
    403: "Access denied",
    404: "Page not found",
    409: "Order problem",
    500: "Server error",
}
ERROR_TEXT = {
    400: "The form expired or was not sent from this site. Reload the page and try again.",
    403: "This page is for a staff account only.",
    404: "This page does not exist. It may have moved, or the link has a typo.",
    409: "An item in your cart is no longer available. Please check your cart and try again.",
}


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    """Show a styled HTML error page instead of raw JSON (FR-25)."""
    detail = exc.detail if isinstance(exc.detail, str) else ""
    message = ERROR_TEXT.get(exc.status_code) or detail or "Something went wrong."
    if exc.status_code in (400, 409) and detail:
        message = detail
    response = page(
        request,
        "error.html",
        code=exc.status_code,
        title=ERROR_TITLES.get(exc.status_code, "Something went wrong"),
        message=message,
    )
    response.status_code = exc.status_code
    return response


# --- old public pages now live in the storefront -----------------------------
# The legacy server-rendered ordering flow is kept for the staff workspace under
# /staff. Public bookmarks for its old paths land on the storefront instead.


@app.get("/shop")
def public_shop_redirect():
    return RedirectResponse("/#/home", status_code=303)


@app.get("/items/{item_id}")
def public_item_redirect(item_id: int):
    return RedirectResponse("/#/home", status_code=303)


@app.get("/cart")
def public_cart_redirect():
    return RedirectResponse("/#/cart", status_code=303)


@app.get("/favorites")
def public_favorites_redirect():
    return RedirectResponse("/#/favorites", status_code=303)


@app.get("/payment")
def public_payment_redirect():
    return RedirectResponse("/#/checkout", status_code=303)


@app.get("/orders")
def public_orders_redirect():
    return RedirectResponse("/#/orders", status_code=303)


@app.get("/orders/{order_id}")
def public_order_redirect(order_id: int):
    return RedirectResponse("/#/orders", status_code=303)


@app.get("/login")
def public_login_redirect():
    return RedirectResponse("/#/profile", status_code=303)


@app.get("/reset")
def public_reset_redirect():
    return RedirectResponse("/#/profile", status_code=303)


# --- login: username or email and password ---------------------------------


@app.get("/staff/login")
def login_page(request: Request, next: str = "/staff/shop"):
    return page(request, "login.html", next=safe_next(next))


@app.post("/staff/login")
def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form("/staff/shop"),
    csrf: str = Form("", alias="_csrf"),
):
    """Log in with a username or email and a password.

    No verification step: an unknown username or email creates the account at
    once, and an existing one must match its password (FR-20).
    """
    check_csrf(request, csrf)
    identifier = accounts.clean_username(username)
    if not identifier:
        return page(
            request,
            "login.html",
            next=safe_next(next),
            username=username,
            error=accounts.INVALID_USERNAME,
        )
    if len(password) < 6:
        return page(
            request,
            "login.html",
            next=safe_next(next),
            username=identifier,
            error="Password must be at least 6 characters.",
        )
    failure_key = f"login:{identifier}"
    with db.session() as conn:
        failures = db.auth_event_times(conn, failure_key, LOGIN_WINDOW_SECONDS)
        if len(failures) >= LOGIN_MAX_FAILURES:
            return page(
                request,
                "login.html",
                next=safe_next(next),
                username=identifier,
                error="Too many attempts. Wait a few minutes and try again.",
            )
        user = db.get_user_by_username(conn, identifier)
        if user is None:
            user_id = db.create_user(conn, identifier, password)
            user = db.get_user(conn, user_id)
        elif not db.verify_password(password, user["password_hash"]):
            db.add_auth_event(conn, failure_key)
            return page(
                request,
                "login.html",
                next=safe_next(next),
                username=identifier,
                error="Wrong username or password.",
            )
        db.clear_auth_events(conn, failure_key)
        customer_id = db.get_or_create_customer(conn, user["username"])
    start_session(request, user, customer_id)
    return RedirectResponse(safe_next(next), status_code=303)


# --- set a password (new account or forgot password, no verification) ------


@app.get("/staff/reset")
def reset_page(request: Request, next: str = "/staff/shop"):
    return page(request, "reset.html", next=safe_next(next))


@app.post("/staff/reset")
def reset_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    confirm: str = Form(""),
    next: str = Form("/staff/shop"),
    csrf: str = Form("", alias="_csrf"),
):
    """Create an account or replace a password without a verification code (FR-30)."""
    check_csrf(request, csrf)
    identifier = accounts.clean_username(username)

    def failed(message: str):
        return page(
            request,
            "reset.html",
            next=safe_next(next),
            username=username,
            error=message,
        )

    if not identifier:
        return failed(accounts.INVALID_USERNAME)
    if len(password) < 6:
        return failed("Password must be at least 6 characters.")
    if password != confirm:
        return failed("The two passwords do not match.")
    with db.session() as conn:
        user = db.get_user_by_username(conn, identifier)
        if user is None:
            db.create_user(conn, identifier, password)
            message = "Account created. Log in with your new password."
        else:
            db.update_password(conn, int(user["id"]), password)
            message = "Password saved. Log in with your new password."
        db.clear_auth_events(conn, f"login:{identifier}")
    return page(
        request,
        "login.html",
        next=safe_next(next),
        username=identifier,
        message=message,
    )


@app.post("/logout")
def logout(request: Request, csrf: str = Form("", alias="_csrf")):
    check_csrf(request, csrf)
    for key in ("user_id", "user_name", "role", "customer_id", "customer_name"):
        request.session.pop(key, None)
    return RedirectResponse("/#/profile", status_code=303)


# --- menu ------------------------------------------------------------------


@app.get("/")
def home():
    """Public home page: the desktop storefront (static demo)."""
    return FileResponse(STOREFRONT_DIR / "index.html")


@app.post("/api/login")
async def api_login(request: Request):
    """JSON login for the storefront: verifies the account and returns its role."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    identifier = accounts.clean_username(str(body.get("username", "")))
    password = str(body.get("password", ""))
    if not identifier:
        return JSONResponse({"error": accounts.INVALID_USERNAME}, status_code=400)
    if len(password) < 6:
        return JSONResponse({"error": "Password must be at least 6 characters."}, status_code=400)
    failure_key = f"login:{identifier}"
    with db.session() as conn:
        failures = db.auth_event_times(conn, failure_key, LOGIN_WINDOW_SECONDS)
        if len(failures) >= LOGIN_MAX_FAILURES:
            return JSONResponse(
                {"error": "Too many attempts. Wait a few minutes and try again."},
                status_code=429,
            )
        user = db.get_user_by_username(conn, identifier)
        if user is None:
            user_id = db.create_user(conn, identifier, password)
            user = db.get_user(conn, user_id)
        elif not db.verify_password(password, user["password_hash"]):
            db.add_auth_event(conn, failure_key)
            return JSONResponse({"error": "Wrong username or password."}, status_code=401)
        db.clear_auth_events(conn, failure_key)
        customer_id = db.get_or_create_customer(conn, user["username"])
    start_session(request, user, customer_id)
    return JSONResponse({
        "username": user["username"],
        "name": user["username"],
        "role": user["role"],
    })


@app.get("/menu")
def old_menu_redirect():
    """The public site is the storefront; the old menu app is no longer linked."""
    return RedirectResponse("/#/home", status_code=303)


UPLOADS_DIR = ROOT / "app" / "static" / "img" / "payments"
SCREENSHOT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
SCREENSHOT_MAX_BYTES = 5 * 1024 * 1024


@app.post("/api/payment-screenshots")
async def upload_payment_screenshot(file: UploadFile):
    """Store a payment screenshot for the storefront checkout (max 5 MB)."""
    ext = SCREENSHOT_TYPES.get((file.content_type or "").lower())
    if ext is None:
        return JSONResponse({"error": "Upload a JPG, PNG or WEBP image."}, status_code=400)
    data = await file.read(SCREENSHOT_MAX_BYTES + 1)
    if not data:
        return JSONResponse({"error": "The uploaded image is empty."}, status_code=400)
    if len(data) > SCREENSHOT_MAX_BYTES:
        return JSONResponse({"error": "The image must be 5 MB or smaller."}, status_code=413)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(12)}{ext}"
    (UPLOADS_DIR / name).write_bytes(data)
    return JSONResponse({"url": f"/static/img/payments/{name}"})


@app.get("/api/storefront/catalogue")
def api_storefront_catalogue():
    """Stores and dishes for the public storefront, read from the database."""
    with db.session() as conn:
        stores = db.storefront_catalogue(conn)
    return JSONResponse({"stores": stores})


@app.get("/staff/shop")
def menu(request: Request, q: str = "", category: str = "", sort: str = "relevance"):
    if sort not in db.SORTS:
        sort = "relevance"
    recommendations: list[tuple[db.Row, str]] = []
    with db.session() as conn:
        items = db.list_items(conn, search=q.strip(), category=category, sort=sort)
        restaurants = db.all_restaurants(conn)
        if not q.strip() and not category and request.session.get("customer_id"):
            recommendations = recommend.recommend(
                conn,
                cart_ids=list(get_cart(request)),
                customer_id=request.session.get("customer_id"),
                limit=3,
            )
    active_tile = request.query_params.get("tile", "")
    photo_categories = []
    for key, label, filename, tile_category, tile_q in PHOTO_CATEGORIES:
        params: dict[str, str] = {}
        if tile_category:
            params["category"] = tile_category
        if tile_q:
            params["q"] = tile_q
        if sort != "relevance":
            params["sort"] = sort
        params["tile"] = key
        photo_categories.append(
            {
                "label": label,
                "image": f"/static/img/All_Dishes/{filename}",
                "href": "/staff/shop?" + urlencode(params),
                "active": active_tile == key,
            }
        )
    return page(
        request,
        "menu.html",
        items=items,
        q=q,
        active_category=category,
        sort=sort,
        restaurants=restaurants,
        recommendations=recommendations,
        photo_categories=photo_categories,
    )


def render_item(
    request: Request,
    item_id: int,
    review_error: str = "",
    review_comment: str = "",
):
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
        reviews = db.item_reviews(conn, item_id)
        user_id = request.session.get("user_id")
        my_review = (
            db.user_review(conn, item_id, int(user_id)) if user_id else None
        )
    return page(
        request,
        "item.html",
        item=item,
        suggestions=suggestions,
        reviews=reviews,
        my_review=my_review,
        review_count=len(reviews),
        review_error=review_error,
        review_comment=review_comment,
    )


@app.get("/staff/items/{item_id}")
def item_detail(request: Request, item_id: int):
    return render_item(request, item_id)


@app.post("/staff/items/{item_id}/reviews")
def item_review_add(
    request: Request,
    item_id: int,
    rating: str = Form(""),
    comment: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(f"/staff/login?next=/staff/items/{item_id}", status_code=303)
    comment_clean = " ".join(comment.split())[:300]
    try:
        stars = int(rating)
    except ValueError:
        stars = 0
    if stars < 1 or stars > 5:
        return render_item(
            request,
            item_id,
            review_error="Choose a star rating from 1 to 5.",
            review_comment=comment_clean,
        )
    with db.session() as conn:
        if db.get_item(conn, item_id) is None:
            raise HTTPException(status_code=404, detail="Item not found")
        db.save_review(conn, item_id, int(user_id), stars, comment_clean)
    return RedirectResponse(f"/staff/items/{item_id}#reviews", status_code=303)


# --- favorites -------------------------------------------------------------


@app.post("/staff/favorites/toggle")
def favorites_toggle(
    request: Request,
    item_id: int = Form(...),
    next: str = Form("/staff/shop"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    with db.session() as conn:
        item = db.get_item(conn, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Item not found")
        user_id = request.session.get("user_id")
        if user_id:
            active = db.toggle_favorite(conn, int(user_id), item_id)
            favorites = db.favorite_ids(conn, int(user_id))
        else:
            favorites = get_favorites(request)
            if item_id in favorites:
                favorites.remove(item_id)
                active = False
            else:
                favorites.append(item_id)
                active = True
            request.session["favorites"] = favorites
    if request.headers.get("x-requested-with") == "fetch":
        return JSONResponse({"active": active, "count": len(favorites)})
    return RedirectResponse(safe_next(next), status_code=303)


@app.get("/staff/favorites")
def favorites_view(request: Request):
    with db.session() as conn:
        items = [
            item
            for item in (db.get_item(conn, item_id) for item_id in get_favorites(request))
            if item is not None
        ]
    return page(request, "favorites.html", items=items, saved=[item["id"] for item in items])


# --- cart ------------------------------------------------------------------


@app.post("/staff/cart/add")
def cart_add(
    request: Request,
    item_id: int = Form(...),
    quantity: int = Form(1),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    with db.session() as conn:
        item = db.get_item(conn, item_id)
    if item is None or not item["available"]:
        raise HTTPException(status_code=404, detail="Item not available")
    cart = get_cart(request)
    cart[item_id] = cart.get(item_id, 0) + max(1, min(quantity, 20))
    save_cart(request, cart)
    if request.headers.get("x-requested-with") == "fetch":
        return JSONResponse({"count": sum(cart.values()), "item_id": item_id})
    return RedirectResponse(request.headers.get("referer", "/staff/shop"), status_code=303)


@app.get("/staff/cart")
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
    meal_tip = meal_tip_for(total_calories, target)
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
        presets=CALORIE_PRESETS,
        meal_tip=meal_tip,
    )


#: Daily calorie goals offered as one-tap buttons in the cart (FR-39).
CALORIE_PRESETS = (("Light", 1500), ("Normal", 2000), ("High", 2500))


def meal_tip_for(total_calories: int, target: int) -> str:
    """One short sentence that helps the customer stay near the goal."""
    if total_calories > target:
        over = total_calories - target
        return (
            f"You are {over} kcal over your {target} kcal target."
            " Pick a lighter drink or a smaller portion."
        )
    remaining = target - total_calories
    if remaining == 0:
        return "You met your calorie target exactly."
    return (
        f"You have {remaining} kcal left. A light dish such as Papaya Salad"
        " (150 kcal) or Iced Green Tea (60 kcal) fits well."
    )


@app.post("/staff/cart/update")
def cart_update(
    request: Request,
    item_id: int = Form(...),
    quantity: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    cart = get_cart(request)
    if quantity <= 0:
        cart.pop(item_id, None)
    else:
        cart[item_id] = min(quantity, 20)
    save_cart(request, cart)
    return RedirectResponse("/staff/cart", status_code=303)


@app.post("/staff/cart/remove")
def cart_remove(
    request: Request,
    item_id: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    cart = get_cart(request)
    cart.pop(item_id, None)
    save_cart(request, cart)
    return RedirectResponse("/staff/cart", status_code=303)


@app.post("/staff/cart/target")
def cart_target(
    request: Request,
    target: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    request.session["target"] = max(500, min(target, 6000))
    return RedirectResponse("/staff/cart", status_code=303)


# --- payment, checkout and orders ------------------------------------------


@app.get("/staff/payment")
def payment_page(request: Request, error: str = ""):
    with db.session() as conn:
        lines = cart_lines(conn, get_cart(request))
    if not lines:
        return RedirectResponse("/staff/cart", status_code=303)
    subtotal_cents, total_calories, count = totals(lines)
    promo = str(request.session.get("promo", ""))
    discount_cents = discount_for(promo, subtotal_cents)
    promo_label = PROMO_CODES.get(promo, {}).get("label", "")
    saved_phone = request.session.get("delivery_phone", "")
    if not saved_phone:
        username = request.session.get("user_name", "")
        saved_phone = accounts.normalize_phone(username) or ""
    return page(
        request,
        "payment.html",
        methods=PAYMENT_METHODS,
        subtotal_cents=subtotal_cents,
        discount_cents=discount_cents,
        total_cents=subtotal_cents - discount_cents,
        promo=promo if discount_cents else "",
        promo_label=promo_label if discount_cents else "",
        total_calories=total_calories,
        count=count,
        address=request.session.get("delivery_address", ""),
        phone=saved_phone,
        error=PAYMENT_ERRORS.get(error, ""),
    )


@app.post("/staff/payment/promo")
def payment_promo(
    request: Request,
    code: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    """Save or clear the promo code in the session, then back to the payment page."""
    check_csrf(request, csrf)
    clean = code.strip().upper()
    if not clean:
        request.session.pop("promo", None)
        return RedirectResponse("/staff/payment", status_code=303)
    if clean not in PROMO_CODES:
        return RedirectResponse("/staff/payment?error=promo", status_code=303)
    request.session["promo"] = clean
    return RedirectResponse("/staff/payment", status_code=303)


@app.post("/staff/checkout")
def checkout(
    request: Request,
    payment_method: str = Form(""),
    address: str = Form(""),
    phone: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    cart = get_cart(request)
    lines = [(item_id, qty) for item_id, qty in cart.items()]
    if not lines:
        return RedirectResponse("/staff/cart", status_code=303)
    if payment_method not in PAYMENT_METHODS:
        return RedirectResponse("/staff/payment?error=method", status_code=303)
    address_clean = " ".join(address.split())[:200]
    if len(address_clean) < 5:
        return RedirectResponse("/staff/payment?error=address", status_code=303)
    phone_clean = accounts.normalize_phone(phone)
    if not phone_clean:
        return RedirectResponse("/staff/payment?error=phone", status_code=303)
    with db.session() as conn:
        try:
            subtotal_cents, _, _ = totals(cart_lines(conn, get_cart(request)))
            promo = str(request.session.get("promo", ""))
            discount_cents = discount_for(promo, subtotal_cents)
            customer_name = (
                request.session.get("customer_name")
                or request.session.get("user_name")
                or "Guest"
            )
            customer_id = db.get_or_create_customer(conn, customer_name)
            order_id = db.create_order(
                conn,
                customer_id,
                lines,
                payment_method,
                delivery_address=address_clean,
                delivery_phone=phone_clean,
                discount_cents=discount_cents,
                promo_code=promo if discount_cents else "",
            )
        except ValueError:
            raise HTTPException(status_code=409, detail="An item in your cart is no longer available")
    request.session["customer_id"] = customer_id
    request.session["customer_name"] = customer_name
    request.session["delivery_address"] = address_clean
    request.session["delivery_phone"] = phone_clean
    request.session.pop("promo", None)
    save_cart(request, {})
    return RedirectResponse(f"/staff/orders/{order_id}", status_code=303)


@app.get("/staff/orders")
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


def owned_order(request: Request, conn, order_id: int) -> tuple[db.Row, list[db.Row]]:
    """Read one order only when the session owns it (or is the admin)."""
    try:
        order, lines = db.order_with_lines(conn, order_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Order not found")
    user = current_user(request)
    is_admin = bool(user and user["role"] == "admin")
    if not is_admin and order["customer_id"] != request.session.get("customer_id"):
        raise HTTPException(status_code=404, detail="Order not found")
    return order, lines


@app.get("/staff/orders/{order_id}")
def order_detail(request: Request, order_id: int):
    with db.session() as conn:
        order, lines = owned_order(request, conn, order_id)
    return page(
        request,
        "order.html",
        order=order,
        lines=lines,
        statuses=db.ORDER_STATUSES,
    )


@app.post("/staff/orders/{order_id}/reorder")
def order_reorder(
    request: Request,
    order_id: int,
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    with db.session() as conn:
        _order, lines = owned_order(request, conn, order_id)
        cart = get_cart(request)
        for line in lines:
            item = db.get_item(conn, line["item_id"])
            if item is None or not item["available"]:
                continue
            cart[line["item_id"]] = min(
                20, cart.get(line["item_id"], 0) + line["quantity"]
            )
    save_cart(request, cart)
    return RedirectResponse("/staff/cart", status_code=303)


# --- admin (requires an admin account) -------------------------------------


@app.get("/admin")
def admin(request: Request, error: str = ""):
    require_admin(request)
    with db.session() as conn:
        rows = db.recent_orders(conn, limit=25)
        items = conn.execute(
            "SELECT i.*, r.name AS store_name, r.source AS store_source"
            " FROM items i LEFT JOIN restaurants r ON r.id = i.restaurant_id"
            " ORDER BY i.id"
        ).fetchall()
        summary = db.admin_summary(conn)
        top_items = db.admin_top_items(conn)
        reviews = db.admin_reviews(conn)
        revenue_days = db.admin_revenue_days(conn)
    status_rows = []
    total_orders = summary["orders"] or 0
    for step in db.ORDER_STATUSES:
        count = int(summary["statuses"].get(step, 0))
        status_rows.append({
            "key": step,
            "label": db.STATUS_LABELS.get(step, step),
            "count": count,
            "percent": round(count / total_orders * 100) if total_orders else 0,
        })
    top_max = max((int(row["quantity"] or 0) for row in top_items), default=0)
    top_chart = [
        {
            "name": row["name"],
            "quantity": int(row["quantity"] or 0),
            "revenue_cents": int(row["revenue_cents"] or 0),
            "percent": round(int(row["quantity"] or 0) / top_max * 100) if top_max else 0,
        }
        for row in top_items
    ]
    admin_error = ""
    if error == "history":
        admin_error = "That dish has order history, so it was hidden instead of deleted."
    elif error == "missing":
        admin_error = "That dish was not found."
    return page(
        request,
        "admin.html",
        orders=rows,
        items=items,
        statuses=db.ORDER_STATUSES,
        summary=summary,
        top_items=top_items,
        reviews=reviews,
        revenue_days=revenue_days,
        status_rows=status_rows,
        top_chart=top_chart,
        admin_error=admin_error,
    )


def admin_item_values(item: db.Row | None, conn) -> dict[str, str]:
    if item is None:
        stores = db.admin_restaurants(conn)
        default_store = next(
            (s for s in stores if s["source"] == "storefront"), stores[0] if stores else None
        )
        return {
            "name": "",
            "description": "",
            "category": "",
            "price": "",
            "calories": "",
            "tags": "",
            "image": "/static/img/dishes/grilled-chicken-rice.jpg",
            "delivery_mins": "20",
            "distance_km": "1.0",
            "restaurant_id": str(default_store["id"]) if default_store else "",
            "is_new": "1",
            "available": "1",
        }
    return {
        "name": item["name"],
        "description": item["description"],
        "category": item["category"],
        "price": f"{item['price_cents'] / 100:.2f}",
        "calories": str(item["calories"]),
        "tags": item["tags"],
        "image": item["image"],
        "delivery_mins": str(item["delivery_mins"]),
        "distance_km": km_text(item["distance_m"]),
        "restaurant_id": str(item["restaurant_id"] or ""),
        "is_new": "1" if item["is_new"] else "",
        "available": "1" if item["available"] else "",
    }


def render_admin_item(
    request: Request,
    item: db.Row | None,
    values: dict[str, str],
    error: str = "",
):
    require_admin(request)
    with db.session() as conn:
        restaurants = db.admin_restaurants(conn)
        categories = db.categories()
    return page(
        request,
        "admin_item.html",
        item=item,
        values=values,
        error=error,
        images=dish_images(values.get("image", "")),
        restaurants=restaurants,
        categories=categories,
        action=f"/admin/items/{item['id']}/edit" if item else "/admin/items/new",
    )


def clean_admin_item(
    values: dict[str, str], existing_image: str = ""
) -> tuple[dict[str, object] | None, str]:
    clean, error = clean_item_form(values, existing_image)
    if clean is None:
        return None, error
    try:
        restaurant_id = int(values.get("restaurant_id", ""))
    except (TypeError, ValueError):
        return None, "Choose a store for the dish."
    clean["is_new"] = values.get("is_new") == "1"
    clean["available"] = values.get("available") == "1"
    return {**clean, "restaurant_id": restaurant_id}, ""


def admin_item_form_values(
    name: str,
    description: str,
    category: str,
    price: str,
    calories: str,
    tags: str,
    image: str,
    delivery_mins: str,
    distance_km: str,
    restaurant_id: str,
    is_new: str,
    available: str,
) -> dict[str, str]:
    return {
        "name": name,
        "description": description,
        "category": category,
        "price": price,
        "calories": calories,
        "tags": tags,
        "image": image,
        "delivery_mins": delivery_mins,
        "distance_km": distance_km,
        "restaurant_id": restaurant_id,
        "is_new": is_new,
        "available": available,
    }


@app.get("/admin/items/new")
def admin_item_new(request: Request):
    require_admin(request)
    with db.session() as conn:
        item = None
        values = admin_item_values(None, conn)
    return render_admin_item(request, item, values)


@app.post("/admin/items/new")
def admin_item_create(
    request: Request,
    name: str = Form(""),
    description: str = Form(""),
    category: str = Form(""),
    price: str = Form(""),
    calories: str = Form(""),
    tags: str = Form(""),
    image: str = Form(""),
    delivery_mins: str = Form(""),
    distance_km: str = Form(""),
    restaurant_id: str = Form(""),
    is_new: str = Form(""),
    available: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_admin(request)
    values = admin_item_form_values(
        name, description, category, price, calories, tags, image,
        delivery_mins, distance_km, restaurant_id, is_new, available,
    )
    clean, error = clean_admin_item(values)
    if clean is not None:
        with db.session() as conn:
            if conn.execute(
                "SELECT 1 FROM restaurants WHERE id = ?", (clean["restaurant_id"],)
            ).fetchone() is None:
                error = "Choose a store for the dish."
            else:
                db.add_item_admin(conn, **clean)
    if error:
        return render_admin_item(request, None, values, error)
    return RedirectResponse("/admin#menu", status_code=303)


@app.get("/admin/items/{item_id}/edit")
def admin_item_edit(request: Request, item_id: int):
    require_admin(request)
    with db.session() as conn:
        item = db.get_item(conn, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Dish not found")
        values = admin_item_values(item, conn)
    return render_admin_item(request, item, values)


@app.post("/admin/items/{item_id}/edit")
def admin_item_update(
    request: Request,
    item_id: int,
    name: str = Form(""),
    description: str = Form(""),
    category: str = Form(""),
    price: str = Form(""),
    calories: str = Form(""),
    tags: str = Form(""),
    image: str = Form(""),
    delivery_mins: str = Form(""),
    distance_km: str = Form(""),
    restaurant_id: str = Form(""),
    is_new: str = Form(""),
    available: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_admin(request)
    values = admin_item_form_values(
        name, description, category, price, calories, tags, image,
        delivery_mins, distance_km, restaurant_id, is_new, available,
    )
    with db.session() as conn:
        item = db.get_item(conn, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Dish not found")
        clean, error = clean_admin_item(values, item["image"])
        if clean is not None and conn.execute(
            "SELECT 1 FROM restaurants WHERE id = ?", (clean["restaurant_id"],)
        ).fetchone() is None:
            error = "Choose a store for the dish."
        if clean is not None and not error:
            db.update_item_admin(conn, item_id, **clean)
    if error:
        return render_admin_item(request, item, values, error)
    return RedirectResponse("/admin#menu", status_code=303)


@app.post("/admin/items/{item_id}/delete")
def admin_item_delete(
    request: Request,
    item_id: int,
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_admin(request)
    with db.session() as conn:
        ok, _message = db.delete_item(conn, item_id)
    if not ok:
        with db.session() as conn:
            still_there = db.get_item(conn, item_id) is not None
        return RedirectResponse(
            "/admin?error=" + ("history" if still_there else "missing"), status_code=303
        )
    return RedirectResponse("/admin#menu", status_code=303)


@app.post("/admin/orders/{order_id}/status")
def admin_order_status(
    request: Request,
    order_id: int,
    status: str = Form(""),
    next: str = Form("/admin"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_admin(request)
    if status not in db.ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Choose a valid order status.")
    with db.session() as conn:
        if not db.set_order_status(conn, order_id, status):
            raise HTTPException(status_code=404, detail="Order not found")
    return RedirectResponse(safe_next(next), status_code=303)


@app.post("/admin/items/{item_id}/availability")
def admin_availability(
    request: Request,
    item_id: int,
    available: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_admin(request)
    with db.session() as conn:
        db.set_availability(conn, item_id, bool(available))
    return RedirectResponse("/admin", status_code=303)


@app.post("/admin/reviews/{review_id}/delete")
def admin_delete_review(
    request: Request,
    review_id: int,
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_admin(request)
    with db.session() as conn:
        if not db.delete_review(conn, review_id):
            raise HTTPException(status_code=404, detail="Review not found")
    return RedirectResponse("/admin", status_code=303)


# --- restaurant owner (FR-41 to FR-45) -------------------------------------


def dish_images(current: str = "") -> list[str]:
    """Photo paths an owner can pick for a restaurant or a dish."""
    paths = sorted(
        f"/static/img/dishes/{path.name}"
        for path in IMAGES_DIR.iterdir()
        if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )
    if current and current not in paths:
        paths.insert(0, current)
    return paths


def parse_int_range(text: str, low: int, high: int) -> int | None:
    try:
        value = int(str(text).strip())
    except ValueError:
        return None
    return value if low <= value <= high else None


def parse_price_cents(text: str) -> int | None:
    """Dollars typed by an owner -> integer cents; None when invalid."""
    try:
        value = Decimal(str(text).strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None
    if value <= 0 or value > Decimal("1000"):
        return None
    return int(value * 100)


def parse_distance_m(text: str) -> int | None:
    """Kilometres typed by an owner -> integer metres; None when invalid."""
    try:
        value = Decimal(str(text).strip()) * 1000
    except (InvalidOperation, ValueError):
        return None
    if value < 0 or value > Decimal("100000"):
        return None
    return int(value)


def km_text(meters: int) -> str:
    return f"{meters / 1000:.1f}"


def owner_restaurant(request: Request, conn) -> db.Row:
    """The restaurant linked to the signed-in owner account."""
    user_id = request.session.get("user_id")
    restaurant = db.restaurant_for_owner(conn, int(user_id)) if user_id else None
    if restaurant is None:
        raise HTTPException(
            status_code=403, detail="No restaurant is linked to this owner account."
        )
    return restaurant


def restaurant_profile_values(restaurant: db.Row) -> dict[str, str]:
    return {
        "name": restaurant["name"],
        "cuisine": restaurant["cuisine"],
        "image": restaurant["image"],
        "delivery_mins": str(restaurant["delivery_mins"]),
        "distance_km": km_text(restaurant["distance_m"]),
    }


def render_owner(
    request: Request, *, error: str = "", values: dict[str, str] | None = None
):
    require_role(request, "owner")
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        restaurant_id = int(restaurant["id"])
        items = db.restaurant_items(conn, restaurant_id)
        orders = [
            (order, db.restaurant_order_lines(conn, int(order["id"]), restaurant_id))
            for order in db.restaurant_orders(conn, restaurant_id)
        ]
    return page(
        request,
        "owner.html",
        restaurant=restaurant,
        items=items,
        orders=orders,
        owner_statuses=db.OWNER_STATUSES,
        images=dish_images(restaurant["image"]),
        profile_error=error,
        profile_values=values or restaurant_profile_values(restaurant),
    )


def item_form_values(
    item: db.Row | None, restaurant: db.Row
) -> dict[str, str]:
    if item is None:
        return {
            "name": "",
            "description": "",
            "category": "",
            "price": "",
            "calories": "",
            "tags": "",
            "image": restaurant["image"],
            "delivery_mins": str(restaurant["delivery_mins"]),
            "distance_km": km_text(restaurant["distance_m"]),
        }
    return {
        "name": item["name"],
        "description": item["description"],
        "category": item["category"],
        "price": f"{item['price_cents'] / 100:.2f}",
        "calories": str(item["calories"]),
        "tags": item["tags"],
        "image": item["image"],
        "delivery_mins": str(item["delivery_mins"]),
        "distance_km": km_text(item["distance_m"]),
    }


def render_owner_item(
    request: Request,
    restaurant: db.Row,
    item: db.Row | None,
    values: dict[str, str],
    error: str = "",
):
    return page(
        request,
        "owner_item.html",
        restaurant=restaurant,
        item=item,
        values=values,
        error=error,
        images=dish_images(values.get("image", "")),
        categories=db.categories(),
        action=f"/owner/items/{item['id']}/edit" if item else "/owner/items/new",
    )


def clean_item_form(
    values: dict[str, str], existing_image: str = ""
) -> tuple[dict[str, object] | None, str]:
    """Validate the owner's dish form; return (clean fields, error message)."""
    name = " ".join(values.get("name", "").split())[:80]
    description = " ".join(values.get("description", "").split())[:300]
    category = " ".join(values.get("category", "").split())[:40]
    tags = ",".join(
        part.strip().lower() for part in values.get("tags", "").split(",") if part.strip()
    )[:120]
    image = values.get("image", "")
    price_cents = parse_price_cents(values.get("price", ""))
    calories = parse_int_range(values.get("calories", ""), 0, 5000)
    delivery_mins = parse_int_range(values.get("delivery_mins", ""), 1, 240)
    distance_m = parse_distance_m(values.get("distance_km", ""))
    if not name:
        return None, "Enter a dish name."
    if not category:
        return None, "Enter a category."
    if price_cents is None:
        return None, "Enter a price between $0.01 and $1000."
    if calories is None:
        return None, "Enter calories from 0 to 5000."
    if delivery_mins is None:
        return None, "Enter delivery time from 1 to 240 minutes."
    if distance_m is None:
        return None, "Enter distance from 0 to 100 km."
    if image not in dish_images(existing_image):
        return None, "Choose a dish photo from the list."
    return {
        "name": name,
        "description": description,
        "category": category,
        "price_cents": price_cents,
        "calories": calories,
        "tags": tags,
        "image": image,
        "delivery_mins": delivery_mins,
        "distance_m": distance_m,
    }, ""


@app.get("/owner")
def owner_home(request: Request):
    return render_owner(request)


@app.post("/owner/profile")
def owner_profile(
    request: Request,
    name: str = Form(""),
    cuisine: str = Form(""),
    image: str = Form(""),
    delivery_mins: str = Form(""),
    distance_km: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_role(request, "owner")
    values = {
        "name": name,
        "cuisine": cuisine,
        "image": image,
        "delivery_mins": delivery_mins,
        "distance_km": distance_km,
    }
    error = ""
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        restaurant_id = int(restaurant["id"])
        clean_name = " ".join(name.split())[:80]
        clean_cuisine = " ".join(cuisine.split())[:40]
        mins = parse_int_range(delivery_mins, 1, 240)
        distance_m = parse_distance_m(distance_km)
        if not clean_name:
            error = "Enter a restaurant name."
        elif db.restaurant_name_taken(conn, clean_name, restaurant_id):
            error = "Another restaurant already uses that name."
        elif not clean_cuisine:
            error = "Enter a cuisine."
        elif image not in dish_images(restaurant["image"]):
            error = "Choose a profile photo from the list."
        elif mins is None:
            error = "Enter delivery time from 1 to 240 minutes."
        elif distance_m is None:
            error = "Enter distance from 0 to 100 km."
        else:
            db.update_restaurant(
                conn, restaurant_id, clean_name, clean_cuisine, image, mins, distance_m
            )
    if error:
        return render_owner(request, error=error, values=values)
    return RedirectResponse("/owner", status_code=303)


@app.get("/owner/items/new")
def owner_item_new(request: Request):
    require_role(request, "owner")
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
    return render_owner_item(
        request, restaurant, None, item_form_values(None, restaurant)
    )


@app.post("/owner/items/new")
def owner_item_create(
    request: Request,
    name: str = Form(""),
    description: str = Form(""),
    category: str = Form(""),
    price: str = Form(""),
    calories: str = Form(""),
    tags: str = Form(""),
    image: str = Form(""),
    delivery_mins: str = Form(""),
    distance_km: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_role(request, "owner")
    values = {
        "name": name,
        "description": description,
        "category": category,
        "price": price,
        "calories": calories,
        "tags": tags,
        "image": image,
        "delivery_mins": delivery_mins,
        "distance_km": distance_km,
    }
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        clean, error = clean_item_form(values, restaurant["image"])
        if clean is not None:
            db.add_item(conn, int(restaurant["id"]), **clean)
    if error:
        return render_owner_item(request, restaurant, None, values, error)
    return RedirectResponse("/owner", status_code=303)


@app.get("/owner/items/{item_id}/edit")
def owner_item_edit(request: Request, item_id: int):
    require_role(request, "owner")
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        if not db.item_in_restaurant(conn, item_id, int(restaurant["id"])):
            raise HTTPException(status_code=404, detail="Dish not found")
        item = db.get_item(conn, item_id)
    return render_owner_item(
        request, restaurant, item, item_form_values(item, restaurant)
    )


@app.post("/owner/items/{item_id}/edit")
def owner_item_update(
    request: Request,
    item_id: int,
    name: str = Form(""),
    description: str = Form(""),
    category: str = Form(""),
    price: str = Form(""),
    calories: str = Form(""),
    tags: str = Form(""),
    image: str = Form(""),
    delivery_mins: str = Form(""),
    distance_km: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_role(request, "owner")
    values = {
        "name": name,
        "description": description,
        "category": category,
        "price": price,
        "calories": calories,
        "tags": tags,
        "image": image,
        "delivery_mins": delivery_mins,
        "distance_km": distance_km,
    }
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        restaurant_id = int(restaurant["id"])
        if not db.item_in_restaurant(conn, item_id, restaurant_id):
            raise HTTPException(status_code=404, detail="Dish not found")
        item = db.get_item(conn, item_id)
        clean, error = clean_item_form(values, item["image"])
        if clean is not None:
            db.update_item(conn, item_id, restaurant_id, **clean)
    if error:
        return render_owner_item(request, restaurant, item, values, error)
    return RedirectResponse("/owner", status_code=303)


@app.post("/owner/items/{item_id}/availability")
def owner_availability(
    request: Request,
    item_id: int,
    available: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_role(request, "owner")
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        if not db.item_in_restaurant(conn, item_id, int(restaurant["id"])):
            raise HTTPException(status_code=404, detail="Dish not found")
        db.set_availability(conn, item_id, bool(available))
    return RedirectResponse("/owner", status_code=303)


@app.post("/owner/orders/{order_id}/status")
def owner_order_status(
    request: Request,
    order_id: int,
    status: str = Form(""),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_role(request, "owner")
    if status not in db.OWNER_STATUSES:
        raise HTTPException(
            status_code=400, detail="The restaurant can set Preparing or Delivering only."
        )
    with db.session() as conn:
        restaurant = owner_restaurant(request, conn)
        restaurant_id = int(restaurant["id"])
        if db.order_status(conn, order_id) is None or not db.order_in_restaurant(
            conn, order_id, restaurant_id
        ):
            raise HTTPException(status_code=404, detail="Order not found")
        db.set_order_status(conn, order_id, status)
    return RedirectResponse("/owner", status_code=303)


# --- delivery (FR-42) ------------------------------------------------------


def delivery_orders(conn) -> list[tuple[db.Row, list[db.Row]]]:
    """Orders marked 'delivering', with their lines."""
    pairs = []
    for order in db.orders_ready_for_delivery(conn):
        _order, lines = db.order_with_lines(conn, int(order["id"]))
        pairs.append((order, lines))
    return pairs


@app.get("/delivery")
def delivery_home(request: Request):
    require_role(request, "delivery")
    with db.session() as conn:
        orders = delivery_orders(conn)
    return page(request, "delivery.html", orders=orders)


@app.post("/delivery/orders/{order_id}/arrived")
def delivery_arrived(
    request: Request,
    order_id: int,
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    require_role(request, "delivery")
    with db.session() as conn:
        current = db.order_status(conn, order_id)
        if current is None:
            raise HTTPException(status_code=404, detail="Order not found")
        if current != "delivering":
            raise HTTPException(
                status_code=400, detail="This order is not being delivered yet."
            )
        db.set_order_status(conn, order_id, "arrived")
    return RedirectResponse("/delivery", status_code=303)
