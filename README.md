# Smart Food Ordering System

Project Practicum I (DSE Year 3, Semester 1) - **Group 06**.

A web application where customers browse a menu, order food, and get suggestions,
with a calorie counter for the whole order.

## Screens

| Menu, desktop | Item page with reasons |
|---|---|
| ![Menu](docs/screenshots/menu-desktop.png) | ![Item page](docs/screenshots/item-detail.png) |

| Cart, phone (390 px) | 3D banner (extra, not a requirement) |
|---|---|
| ![Cart on a phone](docs/screenshots/cart-mobile.png) | ![3D banner](docs/screenshots/hero-banner.png) |

More screenshots from the running app:

![Storefront home](docs/screenshots/home-storefront.png)
![Menu on a phone](docs/screenshots/menu-mobile.png)
![Item page](docs/screenshots/item-detail.png)
![Payment page](docs/screenshots/payment.png)
![Order detail](docs/screenshots/order-detail.png)
![Orders list](docs/screenshots/orders-list.png)
![Favorites](docs/screenshots/favorites.png)
![Admin dashboard](docs/screenshots/admin-dashboard.png)
![Owner page](docs/screenshots/owner.png)
![Delivery page](docs/screenshots/delivery.png)
![Login](docs/screenshots/login.png)
![Reset password](docs/screenshots/reset.png)

| Orders list | Admin dashboard |
|---|---|
| ![Orders list](docs/screenshots/orders-list.png) | ![Admin dashboard](docs/screenshots/admin-dashboard.png) |

Live instance after the acceptance test placed a real order:

![Deployed UAT](docs/screenshots/uat-live.png)

The home page `/` is a desktop storefront from `app/storefront/` (a static demo
with no backend). The ordering app opens at `/menu`; the screenshots on this page
are from that app.

## Status

Working prototype. Both features required by the course sheet are implemented and
tested: **personalised recommendation** (co-occurrence + history tags, with a
popularity fallback) and the **food calorie counter** (per item, per order, and
against a daily target).

```
$ python -m pytest
163 passed

$ python -m pytest --cov=app
TOTAL    1170 stmts    58 miss    95%
```

**UAT is live: <https://smart-food-ordering-uat.onrender.com>** (Render free plan,
auto-deploys from `main`, `GET /health` reports `env: uat`). Accept it with
`python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com`.

Accounts, login and the admin-only admin screen are built, as is the menu Filters
rail (sort by relevance, fastest delivery, distance or rating). Log in with a
username or an email address and a password; there is no SMS or email code, a
new identifier creates the account at once, and `/reset` sets or replaces a
password. The payment page shows a demo QR code and a **Pay now** button that
both open a sample video, and a **Continue and place order** button that places
the order. Checkout accepts the demo promo codes `SAVE5` and `SAVE10`, customers
can review dishes, and staff move an order through `placed`, `preparing`,
`delivering` and `arrived` (Order placed, Preparing, Delivering, Arrived); the
delivery account sees the `delivering` queue and marks an order `arrived`. Still
out of scope: real payments and live delivery tracking; order status is changed
by hand. The seeded staff accounts are `admin` / `admin123`, `owner` /
`owner123` (Khmer Kitchen) and `delivery` / `delivery123`; set `ADMIN_PASSWORD`,
`OWNER_PASSWORD` and `DELIVERY_PASSWORD` before a real deployment.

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

Open http://127.0.0.1:8000/ for the storefront, or http://127.0.0.1:8000/menu
for the ordering app. The database and demo order history are created and
seeded on first start, in `data/food-dev.db` (ignored by git). Set `DATABASE_URL`
to the Supabase PostgreSQL connection string to store the data in Supabase
instead; see `.env.example`.

Tests:

```bash
python -m pytest                # 163 tests
python -m pytest --cov=app      # with coverage
```

## What it does

- **Home page** - `/` is the storefront from `app/storefront/`: banner cards,
  20 category shortcuts, the "Lunch Must-Haves" dish rail and the store list,
  with the Smart Food logo in the header. It has a calorie counter (per dish, per dish page,
  in the cart with a daily goal and meal tip), a dark mode switch, a Home button,
  a Back-to-top button and light CSS motion. It is a static demo; the ordering
  app is `/menu`.
- **Menu** - 16 dishes by category, search by name or tag, calorie badge on every
  item, and a photo per dish (openly licensed, credited in
  `app/static/img/dishes/CREDITS.md`). Sticky navigation shows the live cart count.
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
- **Checkout** - a payment page with a payment method, a demo QR code and a
  **Pay now** button (both open a sample video, not a payment), delivery phone
  and address, an optional promo code, then **Continue and place order** and the
  order confirmation; totals are recomputed from the database, so a tampered cart
  cannot change the price or the calories.
- **Orders** - the signed-in account's history, per order detail with lines,
  totals, progress steps, promo and delivery details, and an "Order again" button
  that refills the cart. An order is visible only to its owner and the admin.
- **Reviews** - a signed-in customer gives a dish one 1-5 star review and an
  optional comment; the dish rating becomes the masked-name review average.
- **Accounts** - login with a username or an email address and a password, with
  no verification step; a new identifier creates the account at once, and
  `/reset` sets or replaces a password. Every POST form carries a CSRF token;
  failed logins are rate limited.
- **Privacy and hardening** - an order page is visible only to its owner and the
  admin; five wrong passwords lock the login for 10 minutes.
- **Admin** - a dashboard with totals (orders, revenue, calories sold, live menu
  items, reviews), top dishes, recent orders with status control (Order placed,
  Preparing, Delivering, Arrived), a hide/show toggle per dish and review
  moderation.
- **Owner and delivery** - an owner edits its restaurant profile and dishes, hides
  its own dishes and moves their orders to `preparing` or `delivering`; a delivery
  account lists `delivering` orders and marks them `arrived`.
- **3D hero banner** (extra, not a course requirement) - the menu opens with a real
  dish photo beside a 3D version of the same dish, built from primitives: drag to spin,
  or let it auto-advance through five dishes. Three.js loads from a pinned CDN **on the
  menu page only**, and the photo does not depend on it at all.

## Stack

| | |
|---|---|
| Web | FastAPI 0.165, Jinja2 templates, one server-rendered app |
| Data | PostgreSQL on Supabase when `DATABASE_URL` is set, SQLite otherwise; no ORM, integer cents and kcal |
| Session | Starlette signed-cookie session (cart) plus a `users` table with PBKDF2 passwords |
| Tests | pytest + httpx TestClient, 163 tests, 95% line coverage |
| 3D | Three.js 0.169 (ES module, CDN, pinned) in the menu banner, no build step |
| CI | GitHub Actions - tests, coverage gate at 80%, then a live health check |
| Ops | `FOOD_ENV` stages, `/health`, probe + webhook alert, deployed UAT on Render |

Chosen for one language end to end, no build step for the grader to reproduce,
and no ORM. UAT stores data in Supabase PostgreSQL; local development and the
test suite use SQLite. Reasoning is in `docs/requirements.md`.

## Layout

```text
app/
  main.py            routes: / (storefront), /menu, item, cart, checkout, orders, admin, owner, delivery, reset, /health
  db.py              schema, seed data (16 dishes, 12 historical orders), queries
  recommend.py       co-occurrence, history tags, popularity
  accounts.py        username/email clean-up, delivery phone normalisation
  config.py          dev / uat / prod settings
  templates/         base, menu, item, cart, login, reset, payment, order, orders,
                     favorites, admin, owner, owner_item, delivery, error, _csrf
  static/style.css   one stylesheet, responsive below 560px
  static/js/         banner3d.js, reveal.js, cart.js, favorites.js, location.js
  static/img/dishes/ 16 photos, credits in CREDITS.md
  storefront/        home page served at / (index.html, css, js, assets, docs)
scripts/
  monitor.py         probe /health, JSON log, webhook alert, cold-start retries
  smoke_uat.py       acceptance test: one order against a deployed URL
  bench.py           response-time measurements for NFR-01
  sus_score.py       SUS scoring from a responses CSV
  fetch_dish_photos.py  one-off dish photo fetch from Wikimedia Commons (needs Pillow)
  build_slides.py    builds the presentation deck (needs python-pptx)
tests/               163 tests over routes, config and the scripts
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
  demo-script.md     timed demo of the live UAT (talk plan in the deck notes)
  screenshots/       menu, item, cart, orders, admin, banner and live-UAT images
  slides/            generated deck (Group06_Smart_Food_Ordering.pptx)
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
- Rehearse the demo twice against the live URL (`docs/demo-script.md`)
- Real payment and delivery tracking (both are still demo only)
- `item_tags` table, normalising the one flat column

## Team

Group 06 - Khon Sotheara, Chea Sela, Khann Udomviak, Theng Sivcheng.
