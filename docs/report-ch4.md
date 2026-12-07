# Chapter 4 — Results and Discussion

Every number below was produced by running the code in this repository; the
command that produced it is named. Nothing here is estimated.

## 4.1 What was built

Group 06 delivered a server-rendered web application with the two features the
course sheet requires — **personalised recommendation** and a **food calories
counter** — plus the surrounding ordering flow they need to be meaningful.

| Module | Lines | Responsibility |
|---|---|---|
| `app/main.py` | 154 statements | 13 routes: menu, item, cart, checkout, orders, admin, `/health` |
| `app/db.py` | 106 | schema, seed (16 dishes, 5 customers, 12 historical orders), cached category list |
| `app/recommend.py` | 59 | co-occurrence, history-tag and popularity scoring |
| `app/config.py` | 30 | Dev / UAT / Prod settings |
| `app/templates/` + `style.css` | 7 templates | mobile-first layout, one stylesheet |

## 4.2 Functional results

19 planned functional requirements (FR-01 … FR-19), 19 implemented, 19 traced to
code and to a test in `docs/rtm.md`.

Evidence that the requirements hold, not that the pages render:

- **Totals cannot be tampered with** — `POST /checkout` re-reads every price and
  calorie value from the database; the session holds only item ids and
  quantities (`test_checkout.py`).
- **Recommendations explain themselves** — each suggestion carries its reason
  ("ordered with your cart", "matches your history", "popular"), asserted in
  `test_recommend.py`, because the reason is graded, not decorative.
- **Calorie counter** — order total compared against a 500–6000 kcal target,
  clamped and tested at both bounds (`test_cart.py`).

### 4.2.1 Manual pass in a real browser

One walkthrough in Chrome (headless, 1280×900 and 390×844) followed the whole
path a first-time user takes, driving the actual forms rather than the test
client: open the menu → **Add** Fish Amok → cart shows `Cart 1` → set the daily
target to 1500 → the counter reads `450 kcal in this order · 1050 kcal left of
your 1500 kcal target` → name `Sokha` → **Place order** → `/orders/13` with
`Total $5.00 · 450 kcal` → history lists the order → `/admin` lists it for the
staff view. Cart emptied on checkout, as designed.

Two cosmetic defects were found and one is fixed: the admin banner read "Hides on
the PROD checklist", which is not a sentence, and now says the screen is not part
of the PROD release. Noted but not changed: the order page shows `status placed`
next to `Placed …`, which is redundant (FR-14 wording, cosmetic).

Screenshots from that pass: `docs/screenshots/menu-desktop.png`,
`menu-mobile.png`, `cart-mobile.png`. Mobile layout holds at 390 px: one column,
the calorie badge stays on the item line, the nav fits without a hamburger.

## 4.3 Non-functional results

| Requirement | Target | Measured | Verdict |
|---|---|---|---|
| NFR-01 response time | menu page < 200 ms | p50 **3.9 ms**, p95 6.1 ms at rest; p95 75.9 ms at concurrency 20 | met |
| NFR-02 CI + coverage | ≥ 80 % | **99.4 %** of `app/` (349 statements, 2 missed) | met |
| NFR-03 mobile | usable below 560 px | single column, badges and nav intact at 390×844 in Chrome | met in an emulated viewport, not on a phone |
| NFR-07 no secrets in repo | `SECRET_KEY` from environment | enforced in `config.secret_key()`; Prod refuses to start without it | met |

Test suite: **63 tests, 63 passed** (`python -m pytest`), under 8 s. CI runs the same
suite, a coverage gate at 80 %, then starts the app and curls `/`, on every push
and pull request.

Performance method and the full per-endpoint table: `docs/performance.md`.
Measured on a laptop with `scripts/bench.py` at concurrency 1, 5 and 20 — 3000
requests, 0 failures — using the app's own `X-Response-Time-ms` header rather than
the client's wall clock.

## 4.4 Usability (SUS)

**Not measured yet.** The instrument is ready (`docs/usability/`): protocol,
three tasks, the standard ten SUS statements, a responses CSV and the scoring
script `scripts/sus_score.py`, which applies the standard formula and prints
mean and SD. Eight participants are needed; none have been run.

What exists today is a checklist the test can fail on: the demo path is menu →
item → cart → checkout, the calorie target is editable with no explanation
needed, and nothing requires an account. Whether that reaches the rubric's 85 is
an open question and is reported as open.

## 4.5 Monitoring and environments

- `GET /health` returns the environment and database state, and 503 with
  `"degraded"` on a database error.
- `scripts/monitor.py` probed the running instance: `{"ok": true, "status": 200,
  "latency_ms": 32.5}`. Its failure path exits non-zero and posts a webhook
  alert; that path is covered by tests, not by a live Telegram alert.
- Dev / UAT / Prod are one codebase and one variable (`FOOD_ENV`): separate
  databases, required secret in Prod, Secure cookies in Prod
  (`docs/environments.md`). UAT is declared in `render.yaml`.
- **The deployed UAT environment is not live yet.** The blueprint is committed;
  importing it needs the group's Render account. Until then, UAT is a local
  process on port 8001 with `FOOD_ENV=uat`. No URL is claimed that does not answer.

## 4.6 Discussion — what the numbers do and do not show

The functional side is solid: every requirement is implemented, tested, and
traceable to a test, at 99 % coverage, and the totals are computed where they
cannot be forged. Response times meet the target at the median.

Three gaps are real and are reported as gaps:

1. **Perceived usability is unmeasured.** Automated tests prove the flows work,
   not that a first-time user finds them. The SUS run is the missing evidence.
2. **The first measurement was wrong, and the fix it prompted was small.** The
   benchmark originally reported wall-clock time, which at concurrency 20 mostly
   measured the benchmark client; the menu "took" 182 ms at p95. Measuring the
   app's own time showed ~4 ms of work. Two real defects surfaced on the way: a
   database connection was opened and never closed on every page, and the
   category query ran on every render. Caching the category list removed 0.7 ms
   per page (704.5 µs → 0.1 µs, `timeit`, 2000 calls) and the leak. The lesson is
   recorded in `docs/performance.md`: measure the server, not the harness.
3. **The branch, not the server, is the source of truth for UAT.** Using SQLite
   on a free host means an ephemeral database; that is acceptable for a demo
   environment and unacceptable for Prod, where a managed database would be a
   prerequisite. Saying so is cheaper than discovering it during a demo.

## 4.7 Conclusion

The required features are delivered, automated, and measured, and the performance
target is met with the measurement method stated alongside the number. What
remains is evidence rather than construction: a deployed UAT service and eight
usability participants.
