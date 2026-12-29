<p align="center"><img src="docs/logo.png" alt="Smart Food logo" width="120"></p>

# Smart Food Ordering System

Project Practicum I (DSE Year 3, Semester 1) - **Group 06**.

A web application where customers browse a menu, order food, and get suggestions,
with a calorie counter for the whole order.

## Screens

All screenshots below are from the current app.

| Storefront home | Store page | Dish page |
|---|---|---|
| <img src="docs/screenshots/home-storefront.png" width="260"> | <img src="docs/screenshots/storefront-store.png" width="260"> | <img src="docs/screenshots/product-detail.png" width="260"> |

| Cart and calorie counter | Checkout and payment | Login |
|---|---|---|
| <img src="docs/screenshots/cart-calories.png" width="260"> | <img src="docs/screenshots/checkout-payment.png" width="260"> | <img src="docs/screenshots/login.png" width="260"> |

| Admin dashboard | New dishes tab | Admin add-dish form |
|---|---|---|
| <img src="docs/screenshots/admin-dashboard.png" width="260"> | <img src="docs/screenshots/storefront-new.png" width="260"> | <img src="docs/screenshots/admin-add-dish.png" width="260"> |

| Admin menu management |
|---|
| <img src="docs/screenshots/admin-dishes.png" width="260"> |

The public website is the storefront from `app/storefront/`, served at `/`
(`http://127.0.0.1:8000/#/home`). The old `/menu` address now redirects there.
The styled admin dashboard is at `/admin`; owner and delivery dashboards are at
`/owner` and `/delivery`.

## Status

Working prototype. Both features required by the course sheet are implemented and
tested: **personalised recommendation** (co-occurrence + history tags, with a
popularity fallback) and the **food calorie counter** (per item, per order, and
against a daily target).

```
$ python -m pytest -o addopts=""
178 passed

$ python -m pytest -o addopts="" --cov=app
95% line coverage (1447 statements, 79 missed)
```

**UAT is live: <https://smart-food-ordering-uat.onrender.com>** (Render free plan,
auto-deploys from `main`, `GET /health` reports `env: uat`). Accept it with
`python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com`.

The storefront login uses a username or email and password through the backend
`POST /api/login`; the returned role unlocks the admin, owner or delivery
dashboard. The checkout requires a payment screenshot (JPG, PNG or WEBP, max 5 MB)
uploaded through `POST /api/payment-screenshots`; the file is stored under
`app/static/img/payments/` and its URL is saved with the order. The demo QR code
is shown, but there is no external payment link or Pay now video button. Required
checkout fields are marked with a red `*`. Checkout accepts the demo promo codes
`SAVE5` and `SAVE10`; the admin dashboard tracks backend orders, menu availability
and reviews, and staff move orders through `placed`, `preparing`, `delivering`
and `arrived`. The seeded staff accounts are `admin` / `admin123`, `owner` /
`owner123` (Khmer Kitchen) and `delivery` / `delivery123`; set
`ADMIN_PASSWORD`, `OWNER_PASSWORD` and `DELIVERY_PASSWORD` before a real
deployment.

The public storefront loads its catalogue from the database through
`GET /api/storefront/catalogue`: 14 stores and 80 dishes seeded from
`app/storefront_catalogue.json`, with the shop's own 8 restaurants and 16 dishes
kept alongside (`source='shop'`). The home feed's **New** tab sits right of
**Free Delivery** and lists seeded new dishes plus any storefront dish an admin
marks as New. The site uses the light theme by default; a saved dark choice is
honoured.

The storefront cart, favorites, profile and placed orders are still kept in
browser `localStorage`; the backend `/staff/shop` ordering flow and the admin dashboard
read orders from the database (`data/food-dev.db` or Supabase PostgreSQL when
`DATABASE_URL` is set).

## Stages

One codebase, three stages, chosen with `FOOD_ENV` - separate database file each,
`SECRET_KEY` required in `prod`, Secure cookies in `prod`. See
`docs/environments.md`.

```bash
./run.sh                                             # dev, port 8000
FOOD_ENV=uat SECRET_KEY=local-uat-key python -m uvicorn app.main:app --port 8001
```

`GET /health` reports the stage and database state; `scripts/monitor.py` probes it
and alerts a webhook (`docs/monitoring.md`).

## Run it

Linux: run **`./run.sh`** - it creates `.venv` on first run, installs
the dependencies, serves on http://127.0.0.1:8000 and opens your browser.

Or by hand:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (bash);  .venv/bin/activate on Linux
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/ for the public storefront. The old `/menu`, `/shop`,
`/cart`, `/orders`, `/login` and related public addresses redirect to the storefront.
The internal staff ordering workspace lives under `/staff/shop` and is not linked
from the public site; the admin dashboard is at `/admin`. The database and demo order history are
created and seeded on first start, in `data/food-dev.db` (ignored by git). Set
`DATABASE_URL` to the Supabase PostgreSQL connection string to store the data in
Supabase instead; see `.env.example`.

Tests:

```bash
python -m pytest                # 178 tests
python -m pytest --cov=app      # with coverage
```

## What it does

- **Home page** - `/` is the storefront from `app/storefront/`: banner cards,
  20 category shortcuts, the "Lunch Must-Haves" dish rail, the store grid and the
  New tab right of Free Delivery, with the Smart Food logo in the header. The
  light theme is the default. It has a calorie counter (per dish, per dish page,
  in the cart with a daily goal and meal tip), a dark mode switch, a Home button,
  a Back-to-top button and light CSS motion. Login calls the backend and shows
  admin/owner/delivery panels for staff accounts. The old `/menu` page redirects
  to `/#/home`.
- **Staff ordering workspace at `/staff/shop`** - the backend seed keeps 16 dishes
  in 5 categories, search by name or tag, a calorie badge on every item, and a
  photo per dish (openly licensed, credited in `app/static/img/dishes/CREDITS.md`).
  It is kept for the admin, owner and delivery workflow and for tests, and is not
  linked from the public storefront. The owner and delivery pages use the same
  modern staff shell as `/admin`.
- **Item page** - description, price, calories, tags, and "goes well with"
  suggestions that state why they were picked.
- **Favorites** - heart on every dish; favorites are saved per account in the
  database and follow the account across browsers. Guest favorites move to the
  account on login.
- **Cart** - change quantity or remove a line; running money total; calorie total
  against a daily target you can change (500–6000 kcal), showing what is left or
  how far over you are.
- **Recommendations** - three signals, in order: items other customers ordered in
  the same order as your cart, items sharing tags with your past orders, and
  popularity as a cold-start fallback. Every suggestion carries its reason.
- **Checkout** - the storefront checkout marks required fields (name, phone,
  address, payment screenshot) with a red `*`. It shows payment methods, a demo
  QR code, and a required payment screenshot upload (JPG/PNG/WEBP, max 5 MB)
  saved on the server and shown on the order detail page; the Pay now video link
  was removed. The backend `/staff/shop` checkout also takes delivery phone/address and
  an optional promo code, then **Continue and place order**; totals are recomputed
  from the database, so a tampered cart cannot change the price or calories.
- **Orders** - the signed-in account's history, per order detail with lines,
  totals, progress steps, promo and delivery details, and an "Order again" button
  that refills the cart. An order is visible only to its owner and the admin.
- **Reviews** - a signed-in customer gives a dish one 1-5 star review and an
  optional comment; the dish rating becomes the masked-name review average.
- **Accounts** - the storefront login and backend login use a username or email
  address and a password, with no verification step; a new identifier creates the
  account at once, and `/staff/reset` sets or replaces a password. Every POST form
  carries a CSRF token; failed logins are rate limited.
- **Privacy and hardening** - an order page is visible only to its owner and the
  admin; five wrong passwords lock the login for 10 minutes.
- **Admin** - a storefront-styled dashboard (light by default, dark mode toggle,
  responsive tables) with totals (orders, revenue, calories sold, live menu
  items, reviews), charts for orders by status, seven-day revenue and top dishes,
  recent orders with status control (Order placed, Preparing, Delivering,
  Arrived), review moderation, and a menu table covering shop and storefront
  dishes. Admins add, edit, hide, show and delete dishes; a storefront dish marked
  New appears in the New tab on the home page. Deleting a dish that has order
  history hides it instead of removing the order lines. The Home link opens the
  public storefront.
- **Owner and delivery** - an owner edits its restaurant profile and dishes, hides
  its own dishes and moves their orders to `preparing` or `delivering`; a delivery
  account lists `delivering` orders and marks them `arrived`.
- **3D hero banner** (extra, not a course requirement) - the menu opens with a real
  dish photo beside a 3D version of the same dish, built from primitives: drag to spin,
  or let it auto-advance through five dishes. Three.js loads from a pinned CDN **on the
  menu page only**, and the photo does not depend on it at all.

## Stack

| | | | | | |
|:---:|:---:|:---:|:---:|:---:|:---:|
| <img src="docs/logos/python.png" width="64" alt="Python"><br>Python | <img src="docs/logos/fastapi.png" width="64" alt="FastAPI"><br>FastAPI | <img src="docs/logos/jinja.png" width="64" alt="Jinja2"><br>Jinja2 | <img src="docs/logos/javascript.png" width="64" alt="JavaScript"><br>JavaScript | <img src="docs/logos/postgresql.png" width="64" alt="PostgreSQL"><br>PostgreSQL | <img src="docs/logos/supabase.png" width="64" alt="Supabase"><br>Supabase |
| <img src="docs/logos/sqlite.png" width="64" alt="SQLite"><br>SQLite | <img src="docs/logos/threedotjs.png" width="64" alt="Three.js"><br>Three.js | <img src="docs/logos/pytest.png" width="64" alt="pytest"><br>pytest | <img src="docs/logos/githubactions.png" width="64" alt="GitHub Actions"><br>GitHub Actions | <img src="docs/logos/render.png" width="64" alt="Render"><br>Render | <img src="docs/logos/git.png" width="64" alt="Git"><br>Git |

| | |
|---|---|
| Web | FastAPI 0.165, Jinja2 templates, one server-rendered app |
| Data | PostgreSQL on Supabase when `DATABASE_URL` is set, SQLite otherwise; no ORM, integer cents and kcal |
| Session | Starlette signed-cookie session (cart) plus a `users` table with PBKDF2 passwords |
| Tests | pytest + httpx TestClient, 178 tests at 95% coverage |
| 3D | Three.js 0.169 (ES module, CDN, pinned) in the menu banner, no build step |
| CI | GitHub Actions - tests, coverage gate at 80%, then a live health check |
| Ops | `FOOD_ENV` stages, `/health`, probe + webhook alert, deployed UAT on Render |

Chosen for one language end to end, no build step for the grader to reproduce,
and no ORM. UAT stores data in Supabase PostgreSQL; local development and the
test suite use SQLite. Reasoning is in `docs/requirements.md`.

## Layout

```text
app/
  main.py            routes: / (storefront), old public paths redirect, /api/login,
                     /api/storefront/catalogue, /api/payment-screenshots, staff
                     ordering under /staff, admin CRUD, owner, delivery, /health
  db.py              schema, seed data (8 shop restaurants + 16 dishes,
                     14 storefront stores + 80 dishes, 12 historical orders), queries
  recommend.py       co-occurrence, history tags, popularity
  accounts.py        username/email clean-up, delivery phone normalisation
  config.py          dev / uat / prod settings
  templates/         staff_base, menu, item, cart, login, reset, payment, order,
                     orders, favorites, admin, admin_item, owner, owner_item,
                     delivery, error, _csrf, _shop_nav, _staff_tools
  static/admin.css   storefront-matched stylesheet for every staff and ordering page
  static/js/         banner3d.js, reveal.js, cart.js, favorites.js, location.js
  static/img/dishes/ 16 shop photos, credits in CREDITS.md
  storefront_catalogue.json  committed storefront seed: 14 stores, 80 dishes, 3 new
  static/img/payments/ uploaded payment screenshots (runtime, ignored)
  storefront/        public website served at / (index.html, css, js, assets, docs)
scripts/
  monitor.py         probe /health, JSON log, webhook alert, cold-start retries
  smoke_uat.py       acceptance test: one order against a deployed URL
  bench.py           response-time measurements for NFR-01
  sus_score.py       SUS scoring from a responses CSV
  fetch_dish_photos.py  one-off dish photo fetch from Wikimedia Commons (needs Pillow)
  build_slides.py    builds the presentation deck (needs python-pptx)
tests/               178 tests over routes, storefront catalogue and APIs,
                     admin CRUD/charts, config and the scripts
docs/
  requirements.md    45 functional, 10 non-functional requirements, MoSCoW
  rtm.md             traceability: requirement → code → test → status
  erd.md             ERD plus the 1NF/2NF/3NF argument
  deploy.md          Render runbook: import, verify, monitor, troubleshooting
  environments.md    dev / uat / prod, Render blueprint, promotion
  monitoring.md      health endpoint, access log, probe and alerts
  performance.md     measured response times (NFR-01)
  usability/         SUS protocol, facilitator guide, statements, responses CSV
  report-ch1.md      introduction
  report-ch2.md      literature review, IEEE-numbered citations
  report-ch3.md      methodology: architecture, algorithms, measurement
  report-ch4.md      results chapter, every number from a real run
  report-ch5.md      discussion: objectives, implications, challenges, limitations
  report-ch6.md      conclusion: summary, conclusions drawn, future work
  report-references.md  IEEE-numbered reference list
  report-appendices.md  requirements, HTTP surface, artefact index
  report/            assembled DOCX + figures (generated by scripts/build_*.py)
  report-abstract-kh.md  Khmer abstract used on page i
  architecture.md    component and request flow, failure paths, patterns
  team-roles.md      roles, right-person-for-task, bus factor, proof of work
  submission-checklist.md  mid-term compliance check against the course files
  requirements-fr.md / requirements-nfr.md  the course templates, filled in
  presentation_scripts.md  slide-by-slide script for all four speakers
  screenshots/       storefront, menu, item, cart, checkout, admin, owner, delivery and UAT images
  logos/             technology logo tiles used by README, report and slides
  slides/            generated deck (Group06_Smart_Food_Ordering.pptx, 17 slides)
.github/workflows/   ci.yml, monitor.yml, uat-smoke.yml
render.yaml          UAT web service blueprint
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

- Run the SUS test with eight participants (`docs/usability/`, start with
  `facilitator-guide.md`) - the one scored item still missing evidence
- Rehearse the 15-minute presentation twice (`docs/presentation_scripts.md`)
- Real payment and delivery tracking (both are still demo only)
- `item_tags` table, normalising the one flat column

## Team

Group 06 - Khon Sotheara, Chea Sela, Khann Udomviak, Theng Sivcheng.
