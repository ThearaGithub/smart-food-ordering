# Chapter 4 — Results and Discussion

Every number below was produced by running the code in this repository; the
command that produced it is named. Nothing here is estimated.

## 4.1 What was built

Group 06 delivered a server-rendered web application with the two features the
course sheet requires — **personalised recommendation** and a **food calories
counter** — plus the surrounding ordering flow they need to be meaningful.

| Module | Lines | Responsibility |
|---|---|---|
| `app/main.py` | 153 statements | 12 routes: menu, item, cart, checkout, orders, admin, `/health` |
| `app/db.py` | 94 | schema, seed (16 dishes, 5 customers, 12 historical orders), queries |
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

## 4.3 Non-functional results

| Requirement | Target | Measured | Verdict |
|---|---|---|---|
| NFR-01 response time | menu page < 200 ms | p50 **69.5 ms**, p95 182.4 ms | met at the median, exceeded at p95 |
| NFR-02 CI + coverage | ≥ 80 % | **99.4 %** of `app/` (336 statements, 2 missed) | met |
| NFR-03 mobile | usable below 560 px | responsive single column | met by inspection, not by device test |
| NFR-07 no secrets in repo | `SECRET_KEY` from environment | enforced in `config.secret_key()`; Prod refuses to start without it | met |

Test suite: **60 tests, 60 passed** (`python -m pytest`), 9.4 s. CI runs the same
suite, a coverage gate at 80 %, then starts the app and curls `/`, on every push
and pull request.

Performance method and the full per-endpoint table: `docs/performance.md`.
Measured on a laptop with `scripts/bench.py`, 200 requests per endpoint at
concurrency 20 — 1000 requests, 0 failures.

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
2. **The performance tail is not met.** At concurrency 20, one request in twenty
   exceeded 200 ms. The menu page does its work per request: no cache, no
   pagination. A cache of the item list, or stripping the category query from
   each render, would remove most of it — deliberately deferred so the report can
   measure the effect instead of assuming it.
3. **The branch, not the server, is the source of truth for UAT.** Using SQLite
   on a free host means an ephemeral database; that is acceptable for a demo
   environment and unacceptable for Prod, where a managed database would be a
   prerequisite. Saying so is cheaper than discovering it during a demo.

## 4.7 Conclusion

The required features are delivered, automated, and measured. What remains is
evidence rather than construction: a deployed UAT service, eight usability
participants, and a performance improvement to move the p95 inside the target.
