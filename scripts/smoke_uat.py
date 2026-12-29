"""Acceptance smoke test for a deployed stage: health, storefront, catalogue, login, order.

    python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com
    UAT_URL=https://... python scripts/smoke_uat.py --expect-env uat

It behaves like one customer: opens the storefront, reads the database-backed
catalogue, checks that the old ordering pages are gone, creates a username and
password account (no verification step) and places an order through the
storefront order API. Every step prints the status and the server-side time from
`X-Response-Time-ms`, so a slow deploy is visible too.

The first failed step prints why and the script exits 1, which is what a deploy
gate or `python scripts/smoke_uat.py ... || alert` keys on. It writes one demo
account and one order to the target database, so run it against UAT, not a
production stage.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar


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

    def request(
        self, path: str, data: dict | None = None, json_body: dict | None = None
    ) -> tuple[int, dict, str]:
        body = None
        headers = {"User-Agent": "smart-food-ordering-smoke/1.0"}
        if data is not None:
            body = urllib.parse.urlencode(data).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"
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


def _json(body: str) -> dict:
    try:
        value = json.loads(body)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def run(base: str, expect_env: str, expect_backend: str, timeout: float, name: str) -> int:
    client = Client(base, timeout)
    steps: list[tuple[str, bool, str]] = []

    def step(label: str, ok: bool, detail: str, headers: dict | None = None) -> None:
        timing = ""
        if headers and headers.get("x-response-time-ms"):
            timing = f"  {headers['x-response-time-ms']} ms"
        print(f"{'PASS' if ok else 'FAIL'}  {label:<40}{timing}")
        steps.append((label, ok, detail))
        if not ok:
            raise SystemExit(_finish(steps, detail))

    # 1. health -------------------------------------------------------------
    status, headers, body = client.request("/health")
    health = _json(body)
    detail = f"GET /health -> {status} {body[:120]}"
    step("health answers ok", status == 200 and health.get("status") == "ok", detail, headers)
    step(
        f"stage is {expect_env}",
        health.get("env") == expect_env,
        f"/health reports env={health.get('env')!r}, expected {expect_env!r}",
    )
    step(
        f"database is {expect_backend}",
        health.get("backend") == expect_backend,
        f"/health reports backend={health.get('backend')!r}, expected {expect_backend!r}",
    )
    step("menu is seeded", isinstance(health.get("items"), int) and health["items"] > 0,
         f"/health reports items={health.get('items')!r}")

    # 2. storefront and catalogue -------------------------------------------
    status, headers, home_html = client.request("/")
    step(
        "storefront home renders",
        status == 200 and "Smart Food" in home_html and "js/app.js" in home_html,
        f"GET / -> {status}",
        headers,
    )

    status, headers, body = client.request("/api/storefront/catalogue")
    stores = _json(body).get("stores", [])
    dishes = [
        item
        for store in stores if isinstance(store, dict)
        for item in store.get("items", [])
        if isinstance(item, dict) and item.get("dbId")
    ]
    step(
        "catalogue lists dishes",
        status == 200 and bool(stores) and bool(dishes),
        f"GET /api/storefront/catalogue -> {status}, {len(stores)} stores, {len(dishes)} dishes",
        headers,
    )

    # 3. old ordering pages are gone ----------------------------------------
    status, headers, body = client.request("/staff/shop")
    step(
        "old ordering pages are gone",
        status == 404,
        f"GET /staff/shop -> {status}, expected 404",
        headers,
    )

    # 4. the staff dashboards still ask for a storefront login --------------
    status, headers, body = client.request("/admin")
    location = headers.get("location", "")
    step(
        "dashboard redirects to storefront login",
        status == 303 and location == "/#/profile",
        f"GET /admin as guest -> {status} Location={location!r}",
        headers,
    )

    # 5. account: a fresh username and password creates the account at once.
    # A unique name keeps repeated runs from colliding with earlier demo accounts.
    phone = f"0{int(time.time() * 1000) % 100_000_000:08d}"
    status, headers, body = client.request(
        "/api/login", json_body={"username": phone, "password": "smoke-pass-123"}
    )
    login = _json(body)
    step(
        "username and password login creates an account",
        status == 200 and login.get("role") == "customer",
        f"POST /api/login -> {status} {body[:120]}",
        headers,
    )

    # 6. place an order through the storefront API --------------------------
    dish = dishes[0]
    status, headers, body = client.request(
        "/api/storefront/orders",
        json_body={
            "name": name,
            "phone": phone,
            "address": "1 Street 1, Phnom Penh",
            "payment": "Cash",
            "lines": [{"dbId": dish["dbId"], "qty": 1, "choices": {}}],
        },
    )
    order = _json(body)
    order_id = order.get("id")
    step(
        "checkout saves an order",
        status == 201 and isinstance(order_id, int) and order_id > 0,
        f"POST /api/storefront/orders -> {status} {body[:120]}",
        headers,
    )

    return _finish(steps)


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
    parser.add_argument("--expect-backend", default="postgresql",
                        help="database backend /health must report")
    parser.add_argument("--timeout", type=float, default=90,
                        help="seconds per request; a sleeping free instance needs ~60")
    parser.add_argument("--name", default="Smoke Test", help="customer name on the test order")
    args = parser.parse_args(argv)

    if not args.url:
        print("no URL: pass --url https://... or set UAT_URL", file=sys.stderr)
        return 2

    started = time.perf_counter()
    print(f"smoke test against {args.url.rstrip('/')} (expecting FOOD_ENV={args.expect_env})\n")
    code = run(args.url, args.expect_env, args.expect_backend, args.timeout, args.name)
    print(f"finished in {time.perf_counter() - started:.1f} s")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
