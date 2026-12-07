# Smart Food Ordering System

Project Practicum I (DSE Year 3, Semester 1) — **Group 06**.

A web application where customers browse a menu, order food, and get suggestions,
with a calorie counter for the whole order.

## Status

Working prototype. Both features required by the course sheet are implemented and
tested: **personalised recommendation** (co-occurrence + history tags, with a
popularity fallback) and the **food calorie counter** (per item, per order, and
against a daily target).

```
$ python -m pytest -q
40 passed

$ python -m pytest --cov=app
TOTAL    286 stmts    2 miss    99%
```

Not built yet: accounts and login, payments, delivery tracking, the Dev/UAT/PROD
environment split, and monitoring. The admin screen has **no authentication** and
is a demo screen only.

## Run it

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (bash);  .venv/bin/activate on Linux
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000. The database and demo order history are created and
seeded on first start, in `data/food.db` (ignored by git).

Tests:

```bash
python -m pytest                # 40 tests
python -m pytest --cov=app      # with coverage
```

## What it does

- **Menu** — 16 dishes by category, search by name or tag, calorie badge on every
  item. Sticky navigation shows the live cart count.
- **Item page** — description, price, calories, tags, and "goes well with"
  suggestions that state why they were picked.
- **Cart** — change quantity or remove a line; running money total; calorie total
  against a daily target you can change (500–6000 kcal), showing what is left or
  how far over you are.
- **Recommendations** — three signals, in order: items other customers ordered in
  the same order as your cart, items sharing tags with your past orders, and
  popularity as a cold-start fallback. Every suggestion carries its reason.
- **Checkout** — name, then an order confirmation; totals are recomputed from the
  database, so a tampered cart cannot change the price or the calories.
- **Orders** — history for this browser, per order detail with lines and totals.
- **Admin** — recent orders across customers and a hide/show toggle per dish.

## Stack

| | |
|---|---|
| Web | FastAPI 0.165, Jinja2 templates, one server-rendered app |
| Data | SQLite, schema and seed created on startup, integer cents and kcal |
| Session | Starlette signed-cookie session (cart and customer identity) |
| Tests | pytest + httpx TestClient, 40 tests, 99% line coverage |
| CI | GitHub Actions — tests, coverage gate at 80%, then a live health check |

Chosen for one language end to end, no build step for the grader to reproduce,
and no database server to install. Reasoning is in `docs/requirements.md`.

## Layout

```text
app/
  main.py            routes: menu, item, cart, checkout, orders, admin
  db.py              schema, seed data (16 dishes, 12 historical orders), queries
  recommend.py       co-occurrence, history tags, popularity
  templates/         base, menu, item, cart, order, orders, admin
  static/style.css   one stylesheet, responsive below 560px
tests/               40 tests over routes and the recommender
docs/
  requirements.md    19 functional, 8 non-functional requirements, MoSCoW
  rtm.md             traceability: requirement → code → test → status
  erd.md             ERD plus the 1NF/2NF/3NF argument
.github/workflows/ci.yml
```

## Scope (as registered)

| | |
|---|---|
| Category | Web Application |
| Required features | Personalized recommendation; food calories counter |
| Reviewed by | Group 01 and Group 07 |
| We review | Group 04 (Intelligent University Room Booking, LLM chatbot), Group 07 (Khmer word segmentation, BiLSTM) |

## Assessment weighting

**Project (five criteria, 20% each):** functional requirement completion,
application of tools (how far the Dev/UAT/PROD pipeline goes), innovation,
teamwork, clarity of output.

**Report:** methodology and tools 30%, results 20%, introduction 15%, discussion
and conclusion 15%, literature review 10%, formatting 10%.

**Presentation (five criteria, 20% each):** technical substance, structure,
visuals, demo and delivery, Q&A.

The detailed rubric scores things teams usually skip: build success ≥ 95%, code
coverage ≥ 80%, automated tests, monitoring and alerts, version-control
branching, ERD clarity, requirement traceability, usability score, and a "bus
factor" of three or more people able to cover each task.

## Next

- Dev/UAT/PROD split with a deployed UAT environment
- Branching workflow and review on pull requests
- Accounts, so order history follows the person
- `item_tags` table, normalising the one flat column
- Usability test for the SUS score the rubric asks for

## Team

Group 06 — Khon Sotheara, Khann Udomvirak, Chea Sela, Theng Sivchheng.
