# NFR-01 - measured response times

Target: **menu page under 200 ms** with the seeded menu, on the demo laptop
(`docs/requirements.md`, NFR-01).

## Method

`scripts/bench.py` sends 100–200 requests per endpoint against a local `uvicorn`
with a freshly seeded database, at concurrency 1, 5 and 20. Every request is a
full page render - template, queries, session cookie - on the backend seed of 16
dishes and 12 historical orders. The paths are public endpoints only: `/staff/shop`,
`/staff/shop?q=spicy`, `/staff/items/3`, `/staff/login` and `/health`. The ordering menu is now
`/staff/shop`; it was `/menu` when the table below was measured, and the handler is the
same. The cart requires a signed-in session, so it is not benchmarked here.

Two numbers are reported per endpoint, because they answer different questions:

- **srv** - the value of the `X-Response-Time-ms` header, set by the access-log
  middleware. This is time inside the app: queue wait for a worker thread plus the
  handler itself.
- **rtt** - wall clock measured by the client. At concurrency 20 the benchmark
  client costs more than the request, so this column is diagnostic, not the
  requirement.

```bash
python -m uvicorn app.main:app --port 8032
python scripts/bench.py --url http://127.0.0.1:8032 --requests 100 --concurrency 1
```

## Result - 28 December 2026, Python 3.14.4, Linux, laptop CPU

Server-side time in ms, 100 requests per endpoint per run, `p50 / p95 / max`:

| Endpoint | concurrency 1 | concurrency 5 | concurrency 20 |
|---|---|---|---|
| `/staff/shop` (menu, 16 dishes; measured as `/menu`) | 1.4 / 1.6 / 2.4 | 9.6 / 17.0 / 21.1 | 52.8 / 65.3 / 72.3 |
| `/staff/shop?q=spicy` (search; measured as `/menu`) | 1.2 / 1.7 / 2.3 | 6.0 / 11.7 / 13.2 | 28.9 / 37.3 / 45.9 |
| `/staff/items/3` (item + recommendations) | 1.2 / 1.5 / 1.7 | 6.7 / 11.4 / 12.4 | 33.2 / 44.2 / 54.3 |
| `/staff/login` (login form) | 0.7 / 1.0 / 1.3 | 2.8 / 4.2 / 4.8 | 9.1 / 12.1 / 12.8 |
| `/health` | 0.5 / 0.8 / 1.1 | 2.5 / 3.8 / 5.0 | 11.4 / 14.9 / 16.9 |

Against the requirement: **menu p50 1.4 ms and p95 1.6 ms at rest; p95 65.3 ms at
concurrency 20 - every figure below 200 ms.** 1500 requests, 0 failures.

## Deployed check - 7 December 2026

Over the public internet at 50 requests and concurrency 1, with server time from
`X-Response-Time-ms`: menu p50 **1.7 ms** / p95 **2.0 ms**, item page 1.9 / 2.3 ms,
cart 1.6 / 1.9 ms, 0 failed requests. The round trip was about 140 ms from Phnom
Penh to Singapore, which is network time, not application time. The acceptance
smoke test now logs in with username or email and password before checking out, so its own page
times include the login, item, cart and checkout requests as well.

## What was fixed, and what the fix was worth

Two problems were found while measuring:

1. **A leaked database connection per page.** `page()` called
   `db.categories(db.connect())` and never closed the connection. The category
   list is now cached in `db.categories()`, invalidated by `set_availability` and
   `init_db`, and no connection is opened per render.
2. **The query behind it.** `timeit` over 2000 calls: the uncached path
   (connect + `SELECT DISTINCT category`) costs **704.5 µs**, the cached path
   **0.1 µs**. Roughly 0.7 ms per page, which matters at 20 concurrent requests
   and is irrelevant at one.

That is 0.7 ms of a page that cost a few milliseconds at the time - real, but not
the reason the earlier report showed a p95 above 200 ms. The earlier numbers were
wall-clock at concurrency 20 and were dominated by the benchmark client and
worker-queue wait. The honest statement is: **at rest the menu page costs around
1.4 ms of work; the rest of the latency is queueing, and the target holds up to
concurrency 20.**

## Reading

- At rest the app is fast: the slowest endpoint is `/staff/shop` at 1.4 ms p50, while
  the search, item and login pages render within 0.2 ms of it.
- At concurrency 20 the p50 rises to 29–53 ms while the handler work does not
  change, so the growth is time waiting for one of anyio's worker threads. The
  sync endpoints run in the thread pool; on a laptop under load the hand-off and
  the per-request SQLite connection cost more than the render itself. That is the
  remaining headroom, not a template problem.
- The worst single request in the concurrency-20 runs was 72.3 ms (`/staff/shop`). All
  1500 measured requests stayed below the 200 ms target.
- These are local numbers. A free Render instance adds a network hop and sleeps
  when idle, so its cold start is measured separately during UAT and belongs in
  the report, not in NFR-01.

## Reproducing the earlier mistake

The first version of this benchmark reported only wall-clock time and produced
69.5 ms p50 / 182.4 ms p95 for the menu. Those numbers measured the benchmark:
`urllib` + threads on one laptop. The `X-Response-Time-ms` header exists so this
cannot be confused again - `scripts/bench.py` reads it, and the access log prints
the same value. That first run was on an earlier route layout where `/` served the
menu. The ordering menu then moved to `/menu` while `/` served the storefront; it is now `/staff/shop`, while `/` is the public storefront and `/menu` redirects to it.
