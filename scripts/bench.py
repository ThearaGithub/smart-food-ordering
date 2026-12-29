"""Measure response times for NFR-01 against a running instance.

    python scripts/bench.py --url http://127.0.0.1:8000 --requests 200 --concurrency 20

Reports the median and 95th percentile per endpoint, plus every request's
outcome. Exit status is 1 if any request failed, so it can gate a pipeline.

Latency is read from the app's own `X-Response-Time-ms` header, because at
concurrency 20 the measuring client costs far more than the request it measures;
the round-trip time is reported alongside so the difference is visible.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# Public endpoints only: the cart requires a signed-in session, so the ordering
# pages are measured without it. "/" is the storefront; the ordering menu is /staff/shop.
PATHS = ["/staff/shop", "/staff/shop?q=spicy", "/staff/items/3", "/staff/login", "/health"]


def timed(url: str, timeout: float) -> tuple[float, float] | None:
    """Return (server-side ms, round-trip ms), or None on failure."""
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            response.read()
            if response.status != 200:
                return None
            header = response.headers.get("X-Response-Time-ms")
    except (urllib.error.URLError, OSError):
        return None
    round_trip = (time.perf_counter() - started) * 1000
    server = float(header) if header else round_trip
    return server, round_trip


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, max(0, round(share * (len(ordered) - 1))))
    return ordered[index]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=100, help="per endpoint")
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=10)
    args = parser.parse_args(argv)

    print(f"{args.requests} requests per endpoint, concurrency {args.concurrency}")
    print(
        f"{'endpoint':<12}{'ok':>5}{'fail':>5}{'p50 srv':>9}{'p95 srv':>9}"
        f"{'max srv':>9}{'p50 rtt':>9}"
    )
    failed_total = 0
    for path in PATHS:
        url = args.url.rstrip("/") + path
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            samples = list(pool.map(lambda _: timed(url, args.timeout), range(args.requests)))
        ok = [value for value in samples if value is not None]
        failed_total += len(samples) - len(ok)
        server = [value[0] for value in ok]
        round_trips = [value[1] for value in ok]
        print(
            f"{path:<12}{len(ok):>5}{len(samples) - len(ok):>5}"
            f"{statistics.median(server) if server else 0:>9.1f}"
            f"{percentile(server, 0.95):>9.1f}"
            f"{max(server) if server else 0:>9.1f}"
            f"{statistics.median(round_trips) if round_trips else 0:>9.1f}"
        )
    print(f"\nfailed requests: {failed_total}")
    return 0 if failed_total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
