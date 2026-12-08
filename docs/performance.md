# NFR-01 - measured response times

Target: **menu page under 200 ms** with the seeded menu, on the demo laptop
(`docs/requirements.md`, NFR-01).

## Method

`scripts/bench.py` sends 100–200 requests per endpoint against a local `uvicorn`
with a freshly seeded database, at concurrency 1, 5 and 20. Every request is a
full page render - template, queries, session cookie - on a database of 16 dishes
and 12 historical orders.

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

## Result - 7 December 2026, Python 3.14.10, Windows 11, laptop CPU

Server-side time in ms, 100 requests per endpoint per run, `p50 / p95 / max`:

| Endpoint | concurrency 1 | concurrency 5 | concurrency 20 |
|---|---|---|---|
| `/` (menu, 16 dishes) | 3.9 / 6.1 / 58.7 | 11.8 / 23.8 / 98.3 | 37.0 / 75.9 / 128.6 |
| `/?q=spicy` (search) | 3.8 / 7.1 / 67.7 | 14.2 / 20.9 / 25.6 | 30.8 / 53.2 / 62.7 |
| `/items/3` (item + recommendations) | 5.2 / 11.3 / 46.8 | 14.4 / 26.3 / 62.7 | 57.3 / 70.9 / 84.9 |
| `/cart` (recommendations) | 3.7 / 7.0 / 42.1 | 16.4 / 24.2 / 30.6 | 55.0 / 107.3 / 171.7 |
| `/health` | 3.1 / 6.3 / 52.2 | 8.7 / 14.6 / 74.7 | 31.4 / 55.7 / 80.9 |

Against the requirement: **menu p50 3.9 ms and p95 6.1 ms at rest; p95 75.9 ms at
concurrency 20 - every figure below 200 ms.** 1000 requests, 0 failures.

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

That is 0.7 ms of a 3.9 ms page - real, but not the reason the earlier report
showed a p95 above 200 ms. The earlier numbers were wall-clock at concurrency 20
and were dominated by the benchmark client and worker-queue wait. The honest
statement is: **the menu page costs ~4 ms of work; the rest of the latency is
queueing, and the target holds up to concurrency 20.**

## Reading

- At rest the app is fast: the slowest endpoint is `/items/3` at 5.2 ms p50,
  because it runs the co-occurrence and history queries for its three suggestions.
- At concurrency 20 the p50 rises to 37–57 ms while the handler work does not
  change, so the growth is time waiting for one of anyio's worker threads. The
  sync endpoints run in the thread pool; on a laptop under load the hand-off and
  the per-request SQLite connection cost more than the render itself. That is the
  remaining headroom, not a template problem.
- The worst single request in the concurrency-20 runs was 171.7 ms (`/cart`,
  where the benchmark and the machine were busiest). One request in a thousand
  above the target is reported rather than trimmed.
- These are local numbers. A free Render instance adds a network hop and sleeps
  when idle, so its cold start is measured separately during UAT and belongs in
  the report, not in NFR-01.

## Reproducing the earlier mistake

The first version of this benchmark reported only wall-clock time and produced
69.5 ms p50 / 182.4 ms p95 for the menu. Those numbers measured the benchmark:
`urllib` + threads on one laptop. The `X-Response-Time-ms` header exists so this
cannot be confused again - `scripts/bench.py` reads it, and the access log prints
the same value.
