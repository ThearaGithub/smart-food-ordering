# AGENTS.md — smart-food-ordering (this folder only)

Rules here apply to this repository and nothing else. The lakehouse project (`PP/Data Lakehouse/`) and the practicum's assessment files (`PP/Project Practicum I/*.docx|xlsx`) are separate: never edit them from here, never carry their Docker/Vault rules into this repo.

## What this is

Project Practicum I, **Group 06: Smart Food Ordering System** — a web application. Required features are fixed by the course sheet: **personalized recommendation** and a **food calories counter**. The topic is not negotiable.

Stack (decided, justified in `docs/requirements.md`): **FastAPI + Jinja2 templates + SQLite**, session cart via Starlette's signed cookie, tests with pytest and httpx `TestClient`. Do not add a frontend build step, a database server or an ORM without the group agreeing — the report's Ch. 3 has to defend the choice.

## Commands

```bash
source .venv/Scripts/activate        # venv already created; .venv/bin/activate on Linux
python -m uvicorn app.main:app --reload --port 8000
python -m pytest                     # 40 tests, must stay green
python -m pytest --cov=app           # 99% now; CI fails below 80%
```

A test run rewrites `data/food.db` (ignored by git, re-seeded on startup). Never commit the database, `SECRET_KEY`, or `.env`.

## Single sources of truth

- **Requirements:** `docs/requirements.md` — FR-01…FR-19, NFR-01…NFR-08. Add a new requirement there **first**, then code, then a row in `docs/rtm.md`.
- **Traceability:** `docs/rtm.md` — every FR points at code and a test. A feature without a test row is not done.
- **Schema:** `docs/erd.md` — the ERD and the 1NF/2NF/3NF argument must be updated with any schema change. `items.tags` is the one documented deviation.
- If code and docs disagree, fix the docs in the same commit or the change is not finished.

## Conventions that bite

- **Money and calories are integers** (`price_cents`, `calories`). Never introduce floats for either.
- **Totals come from the database**, not from the client — `db.create_order` recomputes; keep it that way.
- **Templates:** Starlette 1.x signature is `templates.TemplateResponse(request, name, context)`. The old `(name, context)` form fails at render time, not import time.
- **Session data must be JSON-serialisable** and cart keys are strings; `main.py` converts to `int` at the edges.
- Cart quantity is clamped to 1–20 and the calorie target to 500–6000; tests assert both.
- Recommendation results are `[(item_row, reason)]`; the UI shows the reason — do not drop it, it is graded.

## Git

- `git pull --ff-only` before editing; if a push is rejected, pull and rebase. **Never force-push `main`.**
- **No AI attribution in commit messages:** no `Co-Authored-By`, no "Generated with ..." line, no emoji signature.
- Commit in small, explained steps. The assessment scores "proof of work: commits and docs match roles", so the history should show the group's work, not one burst.
- CI (`.github/workflows/ci.yml`) runs the tests, a coverage gate at 80%, then starts the app and curls `/`. Keep it green.

## What gets graded (and what teams skip)

Done: functional requirements, automated tests, coverage, ERD, traceability, CI.
Still missing, and each one is scored: **Dev/UAT/PROD split and a deployed UAT environment**, **branching with pull-request review**, **monitoring and alerts**, **usability test for the SUS score**, **performance numbers** for NFR-01, and report Ch. 4 results taken from the running app.

Do not claim any of the missing items exist. Do not describe the admin screen as secure — it has no authentication by design and the README says so.

## Reviewing others

Group 6 grades **Group 04** (Intelligent University Room Booking, LLM chatbot) and **Group 07** (Khmer word segmentation, BiLSTM) with the same rubric. Their code is theirs — review it, do not rewrite it.
