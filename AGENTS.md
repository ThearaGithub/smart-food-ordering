# AGENTS.md — smart-food-ordering (this repo only)

Rules here apply to this folder and nothing else. It is its own git repo
(`ThearaGithub/smart-food-ordering`); the lakehouse project and the practicum's
assessment files (`PP/Project Practicum I/*.docx|xlsx`) are separate — never edit
them from here and never carry their Docker/Vault rules into this repo.

## What this is

Project Practicum I, **Group 06: Smart Food Ordering System**. Two features are
fixed by the course sheet: **personalized recommendation** and a **food calories
counter**. Stack is decided and defended in `docs/requirements.md`: **FastAPI +
Jinja2 + SQLite**, session cart in Starlette's signed cookie, pytest with httpx
`TestClient`. Do not introduce a frontend build step, an ORM or a database server
without the group agreeing — report Ch. 3 has to justify the choice.

Where things live (entrypoints, not a full tree):

- `app/main.py` — every route, the logging/`X-Response-Time-ms` middleware, and the
  `lifespan` hook that runs `db.init_db()` (schema + seed, created on first start).
- `app/db.py` — schema, seed data, all SQL, the category cache, `_migrate()`.
- `app/recommend.py` — co-occurrence, history tags, popularity fallback.
- `app/config.py` — the only place environment settings are read.
- `app/templates/`, `app/static/style.css` — server-rendered pages, one stylesheet.
- `app/static/img/dishes/` — one 800×600 JPEG per seeded dish (~1.2 MB total),
  path stored in `items.image`. They come from Wikimedia Commons and were
  fetched/cropped by `scripts/fetch_dish_photos.py` (needs `pip install Pillow`,
  which is not a runtime dependency); licences are in `CREDITS.md` in that folder.
  Use real photos only — no generated images — and let the script write credits.
- `app/static/js/banner3d.js` — the 3D hero banner on the menu page. Geometry is
  built from Three.js primitives at runtime (there is no `.glb` to load); Three.js
  is a pinned CDN ES-module import declared in `menu.html`'s import map, and the
  menu is the only template that loads JavaScript.
- `app/static/js/reveal.js` — scroll reveal for the menu cards. Progressive
  enhancement only: cards are visible without it, and it returns early under
  `prefers-reduced-motion`.

## Commands

```bash
run.bat                              # Windows: create .venv, install, serve, open browser
source .venv/Scripts/activate        # .venv/bin/activate on Linux
python -m uvicorn app.main:app --reload --port 8000
FOOD_ENV=uat SECRET_KEY=x python -m uvicorn app.main:app --port 8001   # UAT replica
python -m pytest                     # 70 tests, must stay green
python -m pytest --cov=app           # 355 statements, 3 missed, 99%; CI fails below 80%
python scripts/monitor.py --url http://127.0.0.1:8000/health
python scripts/bench.py --url http://127.0.0.1:8000 --requests 100 --concurrency 10
python scripts/smoke_uat.py --url https://<uat-host>            # needs a running server
python scripts/sus_score.py docs/usability/responses.csv
python scripts/fetch_dish_photos.py  # one-off asset fetch; needs Pillow, skips existing files
python scripts/build_slides.py       # rebuilds docs/slides/*.pptx; needs python-pptx
```

- `pytest.ini` sets `addopts = -q`, which hides the "N passed" line. Use
  `python -m pytest -o addopts=""` to see counts, and
  `python -m pytest -o addopts="" tests/test_cart.py::test_remove_item` for one test.
- Nothing loads `.env` (there is no `python-dotenv`): export real environment
  variables. `.env.example` is documentation only.
- Each stage has its own database file: `data/food-dev.db`, `food-uat.db`,
  `food-prod.db`, re-seeded on start, all gitignored. Never commit the database,
  `SECRET_KEY` or `.env`. `logs/` is gitignored too (the probe log lives there).
- Windows shell is Git Bash: kill a server with
  `netstat -ano | grep ":8000 .*LISTENING"` then `MSYS_NO_PATHCONV=1 taskkill -PID <pid> -F`
  (the `//PID` form fails). Start a long-lived `uvicorn` as a background process —
  running it inside a waiting foreground call hangs the call on the open pipe.
  A stale listener on the port keeps answering with the *old* code, which looks
  like "my new route 404s"; check `netstat` before debugging the app.
- `run.bat` must stay ASCII with CRLF endings; `.sh` files stay LF.

## Single sources of truth

- **Requirements:** `docs/requirements.md` — FR-01…FR-19, NFR-01…NFR-10. Add the
  requirement there **first**, then the code, then a row in `docs/rtm.md`.
- **Traceability:** `docs/rtm.md` — every FR names its code and its test. A feature
  without a test row is not done.
- **Schema:** `docs/erd.md` — ERD and the 1NF/2NF/3NF argument move with any schema
  change. `items.tags` is the one documented deviation; `items.image` is in the
  data dictionary.
- **Environments:** `docs/environments.md` + `app/config.py` — a setting that
  differs between stages goes there, never inline in a route.
- **Operations:** `docs/monitoring.md` (health, probe, alerts),
  `docs/performance.md` (NFR-01 numbers), `docs/deploy.md` (Render runbook).
- **Results:** `docs/report-ch4.md` — every figure must come from a command that
  was actually run. Re-measure with `scripts/bench.py`; do not edit a number.
- `docs/screenshots/*.png` are cited by Ch. 4 and the RTM as evidence. After a UI
  change, re-capture them from the deployed site, not from memory.
- If code and docs disagree, fix the docs in the same commit.

## Conventions that bite

- **Money and calories are integers** (`price_cents`, `calories`). No floats.
- **Totals come from the database**, not the client — `db.create_order` recomputes
  from item rows; keep it that way (FR-16).
- **Templates:** Starlette 1.x signature is
  `templates.TemplateResponse(request, name, context)`. The old `(name, context)`
  form fails at render time, not at import.
- **Session data must be JSON-serialisable** and cart keys are strings; `main.py`
  converts to `int` at the edges.
- Cart quantity is clamped to 1–20, the calorie target to 500–6000; tests assert both.
- Recommendation results are `[(item_row, reason)]` and the UI shows the reason —
  it is graded, do not drop it.
- **The category list is cached** in `db.categories()`: any new write to `items`
  must call `db.invalidate_menu_cache()` or the nav goes stale
  (`test_menu.py::test_hiding_the_last_item_of_a_category_refreshes_the_nav`).
- **Schema changes must be additive in `db._migrate()`.** `CREATE TABLE IF NOT
  EXISTS` does not alter an existing `data/*.db`, so a new column has to be added
  with `ALTER TABLE` plus a backfill (that is how `items.image` shipped). A fresh
  seed hides the bug; an existing dev database does not.
- **Latency comes from `X-Response-Time-ms`** (set by the middleware). Never quote
  a client-side wall clock as the app's response time — that mistake is documented
  in `docs/performance.md`.
- **`FOOD_ENV` and `SECRET_KEY` are read at import time** (`main.py` builds the
  middleware on import). `tests/conftest.py` sets `FOOD_DB`/`SECRET_KEY` to a temp
  directory *before* importing `app`, and each fixture re-seeds with
  `db.init_db(force=True)` — tests never touch `data/*.db`. Anything that changes
  these variables must monkeypatch before that import.
- **`prefers-reduced-motion` is true on this machine.** Headless Chrome, and any
  Windows box with "show animations" off, report `reduce`, so the banner does not
  spin or auto-advance and never reveals its fade in a screenshot. That is correct
  behaviour, not a bug: do not "fix" it by hard-coding motion on. The carousel
  advance is deliberately *not* gated on the media query for this reason; only the
  spin and the fades are.
- **The local `.venv` is Python 3.14 but CI and `render.yaml` pin 3.13.** Anything
  3.14-only passes here and fails the build; keep syntax and stdlib calls
  3.13-compatible.
- `FOOD_ENV=prod` without `SECRET_KEY` raises at import, by design. Do not add a
  fallback to make it start.
- The admin screen has **no authentication** by design (FR-18, documented). Never
  describe it as secure or add it as a login feature.

## Git

- `git pull --ff-only` before editing; if a push is rejected, pull and rebase.
  **Never force-push `main`.**
- Branch → PR → merge only after CI is green
  (`gh pr merge --merge --delete-branch`). Branch protection is **not** configured
  on `main`, so this is convention, not enforcement.
- **No AI attribution** in commit messages: no `Co-Authored-By`, no
  "Generated with", no emoji signature. Each commit says why the change was made.
- CI (`.github/workflows/ci.yml`) runs the tests, a coverage gate at 80%, then
  starts the app and curls `/`. Keep it green.
- `.github/workflows/monitor.yml` probes the deployed UAT `/health` every 30
  minutes and does nothing until the `UAT_URL` repository variable exists. It uses
  `--timeout 90 --retries 2 --retry-delay 20` because a free Render instance
  sleeps: never alert on a single failed attempt.
- `.github/workflows/uat-smoke.yml` runs `scripts/smoke_uat.py` on demand only —
  every run writes an order, so it must not be scheduled.

## Status — do not overclaim

Delivered: FR-01…FR-19 with tests, NFR-01…NFR-10 evidence, CI + coverage gate, ERD,
traceability, Dev/UAT/PROD configuration, `/health` with probe and webhook, NFR-01
measurements, SUS instrument, protocol and scorer, report Chapters 1–5 as drafts
(`docs/report-ch1.md` … `report-ch5.md`), the deck in `docs/slides/` (generated by
`scripts/build_slides.py`), a timed demo script, deploy runbook and post-deploy
acceptance test.

UAT is **deployed and verified**: <https://smart-food-ordering-uat.onrender.com>
(Render free plan, Singapore, auto-deploy from `main`, `/health` reports
`env: uat`, `scripts/smoke_uat.py` 10/10). Pushing to `main` redeploys it, and the
free plan rebuilds and re-seeds the database on every deploy or restart — do not
promise that a demo order will survive.

Missing and **each one is scored** — never state that these exist:

1. **A real SUS score.** The kit and the facilitator guide exist; the score needs
   eight human participants. Do not invent responses, and never report a mean from
   fewer than eight valid rows.
2. **Review of the chapter drafts.** Chapters 1–5 exist as drafts. Chapter 2's
   reference list must be checked against library copies and reformatted to the
   RUPP template; the chapters still have to be merged into the submission format.
3. **A rehearsal of the deck and demo.** The deck is generated and the script is
   timed, but nobody has presented them yet, and the free UAT instance sleeps.
4. A live webhook alert: the probe and its failure path are tested, but no real
   outage has been alerted to a real chat.

## Reviewing others

Group 6 grades **Group 04** (Intelligent University Room Booking, LLM chatbot) and
**Group 07** (Khmer word segmentation, BiLSTM) with the same rubric. Their code is
theirs — review it, do not rewrite it.
