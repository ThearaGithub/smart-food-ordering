"""Acceptance smoke test for a deployed stage: health, menu, login, cart, checkout.

    python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com
    UAT_URL=https://... python scripts/smoke_uat.py --expect-env uat

It behaves like one customer: opens the menu, creates a phone account in demo SMS
mode, adds a dish, checks the cart, places the order and reads the confirmation
page. Every step prints the status and the server-side time from
`X-Response-Time-ms`, so a slow deploy is visible too.

The first failed step prints why and the script exits 1, which is what a deploy
gate or `python scripts/smoke_uat.py ... || alert` keys on. It writes one demo
account and one order to the target database, so run it against UAT, not a
production stage. It relies on demo SMS mode (no SENT_API_KEY/SENT_PROJECT_ID).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

ITEM_LINK = re.compile(r'href="/items/(\d+)"')
HEADING = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
DEMO_CODE = re.compile(r"Demo mode code:\s*<strong>(\d{6})</strong>")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Return 3xx responses instead of following them, so we can read Location."""

    def redirect_request(self, *args, **kwargs):  # noqa: D401 - stdlib contract
        return None


class Client:
    def __init__(self, base: str, timeout: float):
        self.base = base.rstrip("/")
        self.timeout = timeout
        self.csrf = ""
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(CookieJar()), NoRedirect
        )

    def _remember(self, headers: dict) -> dict:
        token = headers.get("x-csrf-token")
        if token:
            self.csrf = token
        return headers

    def request(self, path: str, data: dict | None = None) -> tuple[int, dict, str]:
        body = None
        headers = {"User-Agent": "smart-food-ordering-smoke/1.0"}
        if data is not None:
            body = urllib.parse.urlencode(data).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if self.csrf:
            headers["X-CSRF-Token"] = self.csrf
        url = path if path.startswith("http") else self.base + path
        request = urllib.request.Request(url, data=body, headers=headers)
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                headers = self._remember(_headers(response.headers))
                return response.status, headers, response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            # 3xx lands here because NoRedirect refuses to follow it.
            headers = self._remember(_headers(exc.headers))
            return exc.code, headers, exc.read().decode("utf-8", "replace")


def _headers(raw) -> dict:
    """Lower-cased header names: uvicorn's h11 sends them that way."""
    return {key.lower(): value for key, value in raw.items()}


def run(base: str, expect_env: str, timeout: float, name: str) -> int:
    client = Client(base, timeout)
    steps: list[tuple[str, bool, str]] = []

    def step(label: str, ok: bool, detail: str, headers: dict | None = None) -> None:
        timing = ""
        if headers and headers.get("x-response-time-ms"):
            timing = f"  {headers['x-response-time-ms']} ms"
        print(f"{'PASS' if ok else 'FAIL'}  {label:<34}{timing}")
        steps.append((label, ok, detail))
        if not ok:
            raise SystemExit(_finish(steps, detail))

    # 1. health -------------------------------------------------------------
    status, headers, body = client.request("/health")
    try:
        health = json.loads(body)
    except json.JSONDecodeError:
        health = {}
    detail = f"GET /health -> {status} {body[:120]}"
    step("health answers ok", status == 200 and health.get("status") == "ok", detail, headers)
    step(
        f"stage is {expect_env}",
        health.get("env") == expect_env,
        f"/health reports env={health.get('env')!r}, expected {expect_env!r}",
    )
    step("menu is seeded", isinstance(health.get("items"), int) and health["items"] > 0,
         f"/health reports items={health.get('items')!r}")

    # 2. menu ---------------------------------------------------------------
    status, headers, menu_html = client.request("/menu")
    ids = ITEM_LINK.findall(menu_html)
    step("menu page renders", status == 200 and bool(ids), f"GET /menu -> {status}, {len(ids)} dish links", headers)
    item_id = ids[0]

    # 2. account: a fresh phone number, created through demo SMS mode. A unique
    # number keeps repeated runs from tripping the SMS resend throttle.
    phone = f"0{int(time.time() * 1000) % 100_000_000:08d}"
    status, headers, login_html = client.request(
        "/login/sms/request", {"phone": phone, "next": "/menu"}
    )
    match = DEMO_CODE.search(login_html)
    code = match.group(1) if match else ""
    login_ok = status == 200 and bool(code)
    login_detail = f"POST /login/sms/request -> {status}, demo code shown={bool(code)}"
    location = ""
    if login_ok:
        status, headers, body = client.request(
            "/login/sms/verify", {"phone": phone, "code": code, "next": "/menu"}
        )
        location = headers.get("location", "")
        login_ok = status == 303 and location == "/menu"
        login_detail = f"POST /login/sms/verify -> {status} Location={location!r}"
    step("SMS login creates an account", login_ok, login_detail, headers)

    # 3. item and cart ------------------------------------------------------
    status, headers, item_html = client.request(f"/items/{item_id}")
    heading = HEADING.search(item_html)
    dish = _text(heading.group(1)) if heading else ""
    step(f"dish page renders ({item_id})", status == 200 and bool(dish), f"GET /items/{item_id} -> {status}", headers)

    quantity = 2
    status, headers, body = client.request("/cart/add", {"item_id": item_id, "quantity": quantity})
    step("add to cart redirects", status == 303, f"POST /cart/add -> {status} {body[:120]}", headers)

    status, headers, cart_html = client.request("/cart")
    step("cart lists the dish", status == 200 and dish in cart_html, f"GET /cart -> {status}, looking for {dish!r}", headers)

    # 4. checkout -----------------------------------------------------------
    status, headers, body = client.request(
        "/checkout",
        {
            "payment_method": "ACLEDA",
            "address": "1 Street 1, Phnom Penh",
            "phone": phone,
        },
    )
    location = headers.get("location", "")
    step("checkout creates an order", status == 303 and "/orders/" in location,
         f"POST /checkout -> {status} Location={location!r}", headers)

    status, headers, order_html = client.request(location)
    confirmed = status == 200 and dish in order_html and "placed" in order_html.lower()
    step("order page confirms it", confirmed,
         f"GET {location} -> {status}, dish={dish in order_html}, placed={'placed' in order_html.lower()}",
         headers)

    return _finish(steps)


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", fragment)).strip()


def _finish(steps: list[tuple[str, bool, str]], detail: str = "") -> int:
    passed = sum(1 for _, ok, _ in steps if ok)
    print(f"\n{passed}/{len(steps)} checks passed")
    if detail:
        print(f"first failure: {detail}", file=sys.stderr)
    return 0 if passed == len(steps) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=os.environ.get("UAT_URL", ""),
                        help="base URL of the deployed stage (or UAT_URL)")
    parser.add_argument("--expect-env", default="uat", help="stage /health must report")
    parser.add_argument("--timeout", type=float, default=90,
                        help="seconds per request; a sleeping free instance needs ~60")
    parser.add_argument("--name", default="Smoke Test", help="customer name on the test order")
    args = parser.parse_args(argv)

    if not args.url:
        print("no URL: pass --url https://... or set UAT_URL", file=sys.stderr)
        return 2

    started = time.perf_counter()
    print(f"smoke test against {args.url.rstrip('/')} (expecting FOOD_ENV={args.expect_env})\n")
    code = run(args.url, args.expect_env, args.timeout, args.name)
    print(f"finished in {time.perf_counter() - started:.1f} s")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
