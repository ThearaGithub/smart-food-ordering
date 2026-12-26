"""Smart Food Ordering System - FastAPI application."""

from __future__ import annotations

import logging
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from . import config, db, recommend, sms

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
PROTECTED_PREFIXES = ("/cart", "/checkout", "/payment", "/orders", "/admin", "/owner", "/delivery")

#: Demo restaurant strip on the menu page (FR-29). The dishes are seeded items.
RESTAURANTS = [
    {"name": "Khmer Kitchen", "cuisine": "Khmer", "rating": "4.8", "mins": 20, "km": "1.2 km", "image": "/static/img/dishes/fish-amok.jpg"},
    {"name": "Lok Lak House", "cuisine": "Grill", "rating": "4.6", "mins": 15, "km": "0.8 km", "image": "/static/img/dishes/lok-lak-beef.jpg"},
    {"name": "Noodle Corner", "cuisine": "Noodles", "rating": "4.7", "mins": 18, "km": "1.0 km", "image": "/static/img/dishes/kuy-teav.jpg"},
    {"name": "Curry Garden", "cuisine": "Curry", "rating": "4.5", "mins": 25, "km": "1.8 km", "image": "/static/img/dishes/khmer-red-curry.jpg"},
    {"name": "Rolls & Salads", "cuisine": "Snacks", "rating": "4.4", "mins": 12, "km": "0.6 km", "image": "/static/img/dishes/fresh-spring-rolls.jpg"},
    {"name": "Sweet Mango", "cuisine": "Desserts", "rating": "4.9", "mins": 22, "km": "1.5 km", "image": "/static/img/dishes/mango-sticky-rice.jpg"},
    {"name": "Coffee & Tea", "cuisine": "Drinks", "rating": "4.6", "mins": 10, "km": "0.5 km", "image": "/static/img/dishes/cambodian-iced-coffee.jpg"},
    {"name": "Chicken Rice Bar", "cuisine": "Rice", "rating": "4.5", "mins": 16, "km": "0.9 km", "image": "/static/img/dishes/grilled-chicken-rice.jpg"},
]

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
    "WOW5": {"cents": 50, "label": "$0.50 off"},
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

#: SMS codes: at most 5 per number per 15 minutes, and one every 30 seconds.
SMS_RESEND_SECONDS = 30
SMS_MAX_PER_WINDOW = 5
SMS_WINDOW_SECONDS = 900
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
    return target if target.startswith("/") and not target.startswith("//") else "/"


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


# --- login: SMS code and password ------------------------------------------


@app.get("/login")
def login_page(request: Request, tab: str = "sms", next: str = "/"):
    mode = "password" if tab in ("password", "signup") else "sms"
    return page(request, "login.html", mode=mode, next=safe_next(next))


def sms_throttle_error(conn, phone: str) -> str:
    """Return a message when this phone asked for too many codes, else empty."""
    times = db.auth_event_times(conn, f"sms:{phone}", SMS_WINDOW_SECONDS)
    if len(times) >= SMS_MAX_PER_WINDOW:
        return "Too many codes requested for this number. Try again later."
    if times:
        elapsed = (datetime.now() - datetime.fromisoformat(times[-1])).total_seconds()
        if elapsed < SMS_RESEND_SECONDS:
            return "Please wait a moment before asking for another code."
    return ""


def send_sms_code(conn, normalized: str) -> tuple[bool | None, str]:
    """Throttle, send and save one SMS code.

    Returns (sent, error): sent is True when the provider took it, False when it
    ran in demo mode and None on failure; error is set only on failure.
    """
    throttle = sms_throttle_error(conn, normalized)
    if throttle:
        return None, throttle
    code = sms.generate_code()
    try:
        sent = sms.send_code(normalized, code)
    except Exception as exc:  # provider or network failure
        logger.error("SMS send failed: %s", exc)
        return None, "Could not send the SMS. Try again later."
    db.save_sms_code(conn, normalized, code)
    db.add_auth_event(conn, f"sms:{normalized}")
    return sent, ""


@app.post("/login/sms/request")
def sms_request(
    request: Request,
    phone: str = Form(""),
    next: str = Form("/"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    normalized = sms.normalize_phone(phone)
    if not normalized:
        return page(
            request,
            "login.html",
            mode="sms",
            step="phone",
            next=safe_next(next),
            phone=phone,
            error="Enter a valid phone number (8 to 15 digits, optional +).",
        )
    with db.session() as conn:
        sent, error = send_sms_code(conn, normalized)
    if sent is None:
        return page(
            request,
            "login.html",
            mode="sms",
            step="phone",
            next=safe_next(next),
            phone=normalized,
            error=error,
        )
    return page(
        request,
        "login.html",
        mode="sms",
        step="verify",
        next=safe_next(next),
        phone=normalized,
        message=f"We sent a code to {normalized}.",
        demo_code=None if sent else code_for(normalized),
    )


def code_for(phone: str) -> str:
    """Demo-mode helper: read back the code just saved for this phone."""
    with db.session() as conn:
        row = conn.execute(
            "SELECT code FROM sms_codes WHERE phone = ?", (phone,)
        ).fetchone()
    return row["code"] if row else ""


@app.post("/login/sms/verify")
def sms_verify(
    request: Request,
    phone: str = Form(""),
    code: str = Form(""),
    next: str = Form("/"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    normalized = sms.normalize_phone(phone)
    if not normalized:
        return RedirectResponse("/login", status_code=303)
    with db.session() as conn:
        if not db.verify_sms_code(conn, normalized, code.strip()):
            return page(
                request,
                "login.html",
                mode="sms",
                step="verify",
                next=safe_next(next),
                phone=normalized,
                error="Wrong or expired code. Request a new one and try again.",
            )
        user = db.get_user_by_username(conn, normalized)
        if user is None:
            user_id = db.create_user(conn, normalized, secrets.token_urlsafe(24))
            user = db.get_user(conn, user_id)
        customer_id = db.get_or_create_customer(conn, user["username"])
    start_session(request, user, customer_id)
    return RedirectResponse(safe_next(next), status_code=303)


@app.post("/login")
def login_submit(
    request: Request,
    phone: str = Form(""),
    password: str = Form(""),
    next: str = Form("/"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    identifier = sms.normalize_phone(phone) or phone.strip()
    failure_key = f"login:{identifier or phone.strip()}"
    with db.session() as conn:
        failures = db.auth_event_times(conn, failure_key, LOGIN_WINDOW_SECONDS)
        if len(failures) >= LOGIN_MAX_FAILURES:
            return page(
                request,
                "login.html",
                mode="password",
                next=safe_next(next),
                phone=identifier,
                error="Too many attempts. Wait a few minutes and try again.",
            )
        user = db.get_user_by_username(conn, identifier) if identifier else None
        if user is None or not db.verify_password(password, user["password_hash"]):
            db.add_auth_event(conn, failure_key)
            return page(
                request,
                "login.html",
                mode="password",
                next=safe_next(next),
                phone=identifier,
                error="Wrong phone or username, or wrong password.",
            )
        db.clear_auth_events(conn, failure_key)
        customer_id = db.get_or_create_customer(conn, user["username"])
    start_session(request, user, customer_id)
    return RedirectResponse(safe_next(next), status_code=303)


# --- set a password with an SMS code (new account or forgot password) ------


@app.get("/reset")
def reset_page(request: Request, next: str = "/"):
    return page(request, "reset.html", step="phone", next=safe_next(next))


@app.post("/reset/request")
def reset_request(
    request: Request,
    phone: str = Form(""),
    next: str = Form("/"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    normalized = sms.normalize_phone(phone)
    if not normalized:
        return page(
            request,
            "reset.html",
            step="phone",
            next=safe_next(next),
            phone=phone,
            error="Enter a valid phone number (8 to 15 digits, optional +).",
        )
    with db.session() as conn:
        sent, error = send_sms_code(conn, normalized)
    if sent is None:
        return page(
            request,
            "reset.html",
            step="phone",
            next=safe_next(next),
            phone=normalized,
            error=error,
        )
    return page(
        request,
        "reset.html",
        step="verify",
        next=safe_next(next),
        phone=normalized,
        message=f"We sent a code to {normalized}.",
        demo_code=None if sent else code_for(normalized),
    )


@app.post("/reset/verify")
def reset_verify(
    request: Request,
    phone: str = Form(""),
    code: str = Form(""),
    password: str = Form(""),
    confirm: str = Form(""),
    next: str = Form("/"),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    normalized = sms.normalize_phone(phone)
    if not normalized:
        return RedirectResponse("/reset", status_code=303)

    def failed(message: str):
        return page(
            request,
            "reset.html",
            step="verify",
            next=safe_next(next),
            phone=normalized,
            error=message,
        )

    if len(password) < 6:
        return failed("Password must be at least 6 characters.")
    if password != confirm:
        return failed("The two passwords do not match.")
    with db.session() as conn:
        if not db.verify_sms_code(conn, normalized, code.strip()):
            return failed("Wrong or expired code. Request a new one and try again.")
        user = db.get_user_by_username(conn, normalized)
        if user is None:
            user_id = db.create_user(conn, normalized, password)
            user = db.get_user(conn, user_id)
            message = "Account created. Log in with your new password."
        else:
            db.update_password(conn, int(user["id"]), password)
            message = "Password saved. Log in with your new password."
        db.clear_auth_events(conn, f"login:{normalized}")
    return page(
        request,
        "login.html",
        mode="password",
        next=safe_next(next),
        phone=normalized,
        message=message,
    )


@app.post("/logout")
def logout(request: Request, csrf: str = Form("", alias="_csrf")):
    check_csrf(request, csrf)
    for key in ("user_id", "user_name", "role", "customer_id", "customer_name"):
        request.session.pop(key, None)
    return RedirectResponse("/login", status_code=303)


# --- menu ------------------------------------------------------------------


@app.get("/")
def menu(request: Request, q: str = "", category: str = "", sort: str = "relevance"):
    if sort not in db.SORTS:
        sort = "relevance"
    recommendations: list[tuple[sqlite3.Row, str]] = []
    with db.session() as conn:
        items = db.list_items(conn, search=q.strip(), category=category, sort=sort)
        if not q.strip() and not category and request.session.get("customer_id"):
            recommendations = recommend.recommend(
                conn,
                cart_ids=list(get_cart(request)),
                customer_id=request.session.get("customer_id"),
                limit=3,
            )
    return page(
        request,
        "menu.html",
        items=items,
        q=q,
        active_category=category,
        sort=sort,
        restaurants=RESTAURANTS,
        recommendations=recommendations,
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


@app.get("/items/{item_id}")
def item_detail(request: Request, item_id: int):
    return render_item(request, item_id)


@app.post("/items/{item_id}/reviews")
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
        return RedirectResponse(f"/login?next=/items/{item_id}", status_code=303)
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
    return RedirectResponse(f"/items/{item_id}#reviews", status_code=303)


# --- favorites -------------------------------------------------------------


@app.post("/favorites/toggle")
def favorites_toggle(
    request: Request,
    item_id: int = Form(...),
    next: str = Form("/"),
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


@app.get("/favorites")
def favorites_view(request: Request):
    with db.session() as conn:
        items = [
            item
            for item in (db.get_item(conn, item_id) for item_id in get_favorites(request))
            if item is not None
        ]
    return page(request, "favorites.html", items=items, saved=[item["id"] for item in items])


# --- cart ------------------------------------------------------------------


@app.post("/cart/add")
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


@app.post("/cart/update")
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
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/remove")
def cart_remove(
    request: Request,
    item_id: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    cart = get_cart(request)
    cart.pop(item_id, None)
    save_cart(request, cart)
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/target")
def cart_target(
    request: Request,
    target: int = Form(...),
    csrf: str = Form("", alias="_csrf"),
):
    check_csrf(request, csrf)
    request.session["target"] = max(500, min(target, 6000))
    return RedirectResponse("/cart", status_code=303)


# --- payment, checkout and orders ------------------------------------------


@app.get("/payment")
def payment_page(request: Request, error: str = ""):
    with db.session() as conn:
        lines = cart_lines(conn, get_cart(request))
    if not lines:
        return RedirectResponse("/cart", status_code=303)
    subtotal_cents, total_calories, count = totals(lines)
    promo = str(request.session.get("promo", ""))
    discount_cents = discount_for(promo, subtotal_cents)
    promo_label = PROMO_CODES.get(promo, {}).get("label", "")
    saved_phone = request.session.get("delivery_phone", "")
    if not saved_phone:
        username = request.session.get("user_name", "")
        saved_phone = sms.normalize_phone(username) or ""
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


@app.post("/payment/promo")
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
        return RedirectResponse("/payment", status_code=303)
    if clean not in PROMO_CODES:
        return RedirectResponse("/payment?error=promo", status_code=303)
    request.session["promo"] = clean
    return RedirectResponse("/payment", status_code=303)


@app.post("/checkout")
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
        return RedirectResponse("/cart", status_code=303)
    if payment_method not in PAYMENT_METHODS:
        return RedirectResponse("/payment?error=method", status_code=303)
    address_clean = " ".join(address.split())[:200]
    if len(address_clean) < 5:
        return RedirectResponse("/payment?error=address", status_code=303)
    phone_clean = sms.normalize_phone(phone)
    if not phone_clean:
        return RedirectResponse("/payment?error=phone", status_code=303)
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


def owned_order(request: Request, conn, order_id: int) -> tuple[sqlite3.Row, list[sqlite3.Row]]:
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


@app.get("/orders/{order_id}")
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


@app.post("/orders/{order_id}/reorder")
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
    return RedirectResponse("/cart", status_code=303)


# --- admin (requires an admin account) -------------------------------------


@app.get("/admin")
def admin(request: Request):
    require_admin(request)
    with db.session() as conn:
        rows = db.recent_orders(conn, limit=25)
        items = conn.execute("SELECT * FROM items ORDER BY name").fetchall()
    return page(
        request,
        "admin.html",
        orders=rows,
        items=items,
        statuses=db.ORDER_STATUSES,
    )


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


# --- restaurant owner (FR-41) ----------------------------------------------


def owner_restaurant(request: Request, conn) -> sqlite3.Row:
    """The restaurant linked to the signed-in owner account."""
    user_id = request.session.get("user_id")
    restaurant = db.restaurant_for_owner(conn, int(user_id)) if user_id else None
    if restaurant is None:
        raise HTTPException(
            status_code=403, detail="No restaurant is linked to this owner account."
        )
    return restaurant


@app.get("/owner")
def owner_home(request: Request):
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
    )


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
            status_code=400, detail="The restaurant can set preparing or on the way only."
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


def delivery_orders(conn) -> list[tuple[sqlite3.Row, list[sqlite3.Row]]]:
    """Orders marked 'on the way', with their lines."""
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


@app.post("/delivery/orders/{order_id}/delivered")
def delivery_delivered(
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
        if current != "on the way":
            raise HTTPException(status_code=400, detail="This order is not on the way.")
        db.set_order_status(conn, order_id, "delivered")
    return RedirectResponse("/delivery", status_code=303)
