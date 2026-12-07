# AGENTS.md — smart-food-ordering (this folder only)

Rules here apply to this repository and nothing else. The lakehouse project (`PP/Data Lakehouse/`) and the practicum's assessment files (`PP/Project Practicum I/*.docx|xlsx`) are separate: never edit them from here, never carry their Docker/Vault rules into this repo.

## What this is

Project Practicum I, **Group 06: Smart Food Ordering System** — a web application. Required features are fixed by the course sheet: **personalized recommendation** and a **food calories counter**. The topic is not negotiable.

Stack (decided, justified in `docs/requirements.md`): **FastAPI + Jinja2 templates + SQLite**, session cart via Starlette's signed cookie, tests with pytest and httpx `TestClient`. Do not add a frontend build step, a database server or an ORM without the group agreeing — the report's Ch. 3 has to defend the choice.

## Commands

```bash
run.bat                              # Windows: setup + serve + open browser
source .venv/Scripts/activate        # venv already created; .venv/bin/activate on Linux
python -m uvicorn app.main:app --reload --port 8000
FOOD_ENV=uat SECRET_KEY=x python -m uvicorn app.main:app --port 8001   # UAT replica
python -m pytest                     # 66 tests, must stay green
python -m pytest --cov=app           # 99% now; CI fails below 80%
python scripts/monitor.py --url http://127.0.0.1:8000/health
python scripts/bench.py --url http://127.0.0.1:8000 --requests 100 --concurrency 10
python scripts/sus_score.py docs/usability/responses.csv
```

Each stage has its own database file: `data/food-dev.db`, `food-uat.db`, `food-prod.db` (ignored by git, re-seeded on startup). Never commit the database, `SECRET_KEY`, or `.env`.

## Single sources of truth

- **Requirements:** `docs/requirements.md` — FR-01…FR-19, NFR-01…NFR-08. Add a new requirement there **first**, then code, then a row in `docs/rtm.md`.
- **Traceability:** `docs/rtm.md` — every FR points at code and a test. A feature without a test row is not done.
- **Schema:** `docs/erd.md` — the ERD and the 1NF/2NF/3NF argument must be updated with any schema change. `items.tags` is the one documented deviation.
- **Environments:** `docs/environments.md` and `app/config.py` — a new setting that differs between stages goes there, never inline in a route.
- **Operations:** `docs/monitoring.md` (health, probe, alerts) and `docs/performance.md` (NFR-01 numbers). Re-measure rather than editing a number by hand.
- **Results:** `docs/report-ch4.md` — every figure in it must come from a command that was actually run.
- If code and docs disagree, fix the docs in the same commit or the change is not finished.

## Conventions that bite

- **Money and calories are integers** (`price_cents`, `calories`). Never introduce floats for either.
- **Totals come from the database**, not from the client — `db.create_order` recomputes; keep it that way.
- **Templates:** Starlette 1.x signature is `templates.TemplateResponse(request, name, context)`. The old `(name, context)` form fails at render time, not import time.
- **Session data must be JSON-serialisable** and cart keys are strings; `main.py` converts to `int` at the edges.
- Cart quantity is clamped to 1–20 and the calorie target to 500–6000; tests assert both.
- Recommendation results are `[(item_row, reason)]`; the UI shows the reason — do not drop it, it is graded.
- **The category list is cached** in `db.categories()`; any new write to `items` must call `db.invalidate_menu_cache()` or the nav goes stale. A test (`test_menu.py::test_hiding_the_last_item_of_a_category_refreshes_the_nav`) fails when this is forgotten.
- **Latency is measured from `X-Response-Time-ms`**, set by the logging middleware. Never quote a client-side wall clock as the app's response time — that mistake is documented in `docs/performance.md`.
- **`SECRET_KEY` and `FOOD_ENV` are read at import time** (`app/main.py` builds the middleware on import). Tests set them in `tests/conftest.py` before importing the app; anything that changes them must monkeypatch before that import.
- `FOOD_ENV=prod` without `SECRET_KEY` raises at import, by design. Do not add a fallback to make it start.

## Git

- `git pull --ff-only` before editing; if a push is rejected, pull and rebase. **Never force-push `main`.**
- **No AI attribution in commit messages:** no `Co-Authored-By`, no "Generated with ..." line, no emoji signature.
- Commit in small, explained steps. The assessment scores "proof of work: commits and docs match roles", so the history should show the group's work, not one burst.
- CI (`.github/workflows/ci.yml`) runs the tests, a coverage gate at 80%, then starts the app and curls `/`. Keep it green.
- `.github/workflows/monitor.yml` probes the deployed UAT `/health` every 30 minutes and stays quiet until the `UAT_URL` repository variable exists. It passes `--timeout 90 --retries 2 --retry-delay 20` because a free Render instance sleeps: never raise an alert on a single failed attempt.
- `.github/workflows/uat-smoke.yml` runs `scripts/smoke_uat.py` on demand. Each run writes one order, so it is manual and must never be put on a schedule.

## What gets graded (and what teams skip)

Done: functional requirements, automated tests, coverage, ERD, traceability, CI, Dev/UAT/PROD configuration, `/health` with a probe and webhook alert, NFR-01 measurements, a SUS test kit, report Ch. 4, pull requests into `main`, and the deploy runbook plus post-deploy acceptance test (`docs/deploy.md`, `scripts/smoke_uat.py`).

Still missing, and each one is scored: **a deployed UAT URL** (`render.yaml` is validated and committed, but the Blueprint import needs the group's Render login), **real SUS participants**, and a fix for the menu page's p95 above 200 ms.

Do not claim any of the missing items exist. Do not describe the admin screen as secure — it has no authentication by design and the README says so. Branching now: work on a branch, open a PR into `main`, merge after CI is green.

## Reviewing others

Group 6 grades **Group 04** (Intelligent University Room Booking, LLM chatbot) and **Group 07** (Khmer word segmentation, BiLSTM) with the same rubric. Their code is theirs — review it, do not rewrite it.
