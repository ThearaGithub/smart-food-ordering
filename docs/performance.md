# NFR-01 - measured response times

Target: **storefront home page under 200 ms** with the seeded data, on the demo
laptop (`docs/requirements.md`, NFR-01).

## Method

`scripts/bench.py` sends requests per endpoint against a local `uvicorn` with a
freshly seeded database, at concurrency 1, 5 and 20. The paths are public
endpoints only: `/` (storefront home), `/api/storefront/catalogue` (the JSON the
storefront reads at boot) and `/health` (the probe). The old server-rendered
ordering routes were removed, so they are no longer measured.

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

## Result - 29 December 2026, Python 3.14.4, Linux, laptop CPU

Server-side time in ms, `p50 / p95 / max`. Concurrency 1 and 20 used 60 requests
per endpoint; concurrency 5 used 100 requests per endpoint.

| Endpoint | concurrency 1 | concurrency 5 | concurrency 20 |
|---|---|---|---|
| `/` (storefront home, 14 stores / 80 dishes in the catalogue) | 0.7 / 1.8 / 6.0 | 6.9 / 11.8 / 16.2 | 23.8 / 30.2 / 31.8 |
| `/api/storefront/catalogue` (all stores and dishes as JSON) | 1.6 / 2.8 / 3.3 | 27.6 / 41.0 / 44.9 | 141.3 / 166.1 / 173.4 |
| `/health` | 0.6 / 1.8 / 2.0 | 5.0 / 10.2 / 12.0 | 15.6 / 16.9 / 17.3 |

Against the requirement: **home p50 0.7 ms and p95 1.8 ms at rest; p95 30.2 ms at
concurrency 20 - every figure below 200 ms.** 0 failed requests.

## Deployed check

The earlier deployed check (7 December 2026) measured the server-rendered menu at
p50 1.7 ms / p95 2.0 ms server time with a round trip of about 140 ms from Phnom
Penh to Singapore, which is network time, not application time. That page is now
removed. Run the same `scripts/bench.py` against the UAT URL after a deploy for
current deployed figures; the acceptance smoke test (`scripts/smoke_uat.py`) also
prints the server time for each step.

## What was fixed, and what the fix was worth

Two problems were found while measuring the earlier server-rendered pages:

1. **A leaked database connection per page.** `page()` called
   `db.categories(db.connect())` and never closed the connection. The category
   list is now cached in `db.categories()`, invalidated by `set_availability` and
   `init_db`, and no connection is opened per render.
2. **The query behind it.** `timeit` over 2000 calls: the uncached path
   (connect + `SELECT DISTINCT category`) costs **704.5 µs**, the cached path
   **0.1 µs**. Roughly 0.7 ms per page, which matters at high concurrency and is
   irrelevant at one.

The first version of the benchmark reported only wall-clock time and produced
69.5 ms p50 / 182.4 ms p95. Those numbers measured the benchmark client:
`urllib` + threads on one laptop. The `X-Response-Time-ms` header exists so this
cannot be confused again - `scripts/bench.py` reads it, and the access log prints
the same value.

## Reading

- At rest the storefront home is served in under a millisecond; the catalogue
  JSON, which reads and groups 80 dishes, costs 1.6 ms p50.
- At concurrency 20 the p50 rises to 24 ms for `/` and 141 ms for the catalogue
  while the handler work does not change, so the growth is time waiting for one
  of anyio's worker threads and the per-request SQLite connection. The sync
  endpoints run in the thread pool. That is the remaining headroom, not a
  template problem.
- The worst single request in the concurrency-20 runs was 173.4 ms
  (`/api/storefront/catalogue`). All measured requests stayed below the 200 ms
  target.
- These are local numbers. A free Render instance adds a network hop and sleeps
  when idle, so its cold start is measured separately during UAT and belongs in
  the report, not in NFR-01.
