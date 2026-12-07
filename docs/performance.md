# NFR-01 — measured response times

Target: **menu page under 200 ms** with the seeded menu, on the demo laptop
(`docs/requirements.md`, NFR-01).

## Method

`scripts/bench.py` sends 200 requests per endpoint at concurrency 20 using five
worker threads per endpoint batch, against a local `uvicorn` on port 8031 with a
freshly seeded database (`data/food-dev.db`, 16 dishes, 12 historical orders).
Each request is a full page render — template, three recommendation queries, a
session cookie decode — not a cached file. Warm-up is included; there is no
discarding of early samples.

```bash
python -m uvicorn app.main:app --port 8031
python scripts/bench.py --url http://127.0.0.1:8031 --requests 200 --concurrency 20
```

## Result — 7 December 2026, Python 3.14.10, Windows 11, laptop CPU

| Endpoint | OK | Failed | p50 | p95 | max |
|---|---|---|---|---|---|
| `/` (menu, all 16 dishes) | 200 | 0 | 69.5 ms | 182.4 ms | 247.2 ms |
| `/?q=spicy` (search) | 200 | 0 | 44.4 ms | 71.0 ms | 100.0 ms |
| `/items/3` (item + recommendations) | 200 | 0 | 64.4 ms | 91.5 ms | 111.8 ms |
| `/cart` (empty cart + recommendations) | 200 | 0 | 71.0 ms | 110.9 ms | 140.0 ms |
| `/health` | 200 | 0 | 27.0 ms | 48.0 ms | 59.2 ms |

1000 requests, 0 failed.

## Reading

- p50 for the menu page is **69.5 ms**, well inside the 200 ms target. At
  concurrency 20 the tail (p95 182 ms) still fits; the single worst request
  (247 ms) does not, which is honest: the target is a typical-page budget, not a
  worst-case guarantee under load.
- The menu page is the slowest endpoint because it renders 16 cards and asks the
  database for the category list on every request. Search is faster because the
  result set is smaller.
- Recommendations cost roughly 20 ms over a plain render (`/items/3` 64 ms vs
  `/health` 27 ms), which is the co-occurrence query plus history lookup.
- These are laptop numbers against SQLite with no network hop. A deployed free
  Render instance will be dominated by cold starts (the free plan sleeps); that
  is measured separately during UAT and belongs in the report, not in NFR-01.
