# Chapter 3: Methodology and Tools

This chapter describes how the system was specified, designed, built, tested,
measured and deployed. The order follows the work: requirements first, then
architecture and data, then the two graded algorithms, then the verification and
measurement methods, then deployment and the usability protocol. Everything
described here exists in the repository; file names are given so each claim can be
checked.

## 3.1 Research design

The project is an instance of **design science**: the artefact is a working
software system, and the contribution is the design plus the evidence that it
meets its requirements. The process was **incremental**, with each slice ending in
tests and a merge rather than a single implementation phase:

| Slice | Delivered | Ended with |
|---|---|---|
| 1 | Menu, item pages, database and seed | requirement tests for browse/search |
| 2 | Session cart, money and calorie totals, target | cart and boundary tests |
| 3 | Recommendation component | reason and fallback tests |
| 4 | Checkout, order history, admin | tamper and traceability tests |
| 5 | Dev/UAT/Prod configuration, `/health`, probe | environment tests |
| 6 | Performance measurement, deployment, acceptance test | benchmark run and smoke pass |

The reason for incremental delivery is not ceremony: the two graded features
depend on the ordering flow, and the flow's details were not fixed by the course
sheet. Building the flow first made the requirements for the features concrete.

## 3.2 Requirements engineering

Requirements were derived from three inputs: the course sheet (the two graded
features), the ordering domain (what a customer has to do to place an order) and
the deployment requirement (the system must be demonstrable by someone else).

The output is `docs/requirements.md`: **45 functional** requirements, FR-01 … FR-45,
and **10 non-functional** requirements, NFR-01 … NFR-10. Each has an identifier, a
testable statement and a MoSCoW priority. The two graded features are visible in
the numbering: FR-07 … FR-09 are the calorie counter, FR-10 … FR-13 and FR-19 are
recommendation. FR-20 … FR-23 cover the accounts, admin authorisation and menu
sorting added after the baseline; FR-24 … FR-40 extend the ordering and shopping
experience, and FR-41 … FR-45 add the owner and delivery roles and owner tools.

Three conventions were applied throughout:

1. **Every requirement is traceable.** `docs/rtm.md` maps each FR and NFR to the
   code that implements it and the test that checks it. A feature without a test
   row is treated as unfinished.
2. **Non-functional requirements have a number and a method.** NFR-01 is "menu page
   under 200 ms", measured with a named script; NFR-02 is a coverage gate in CI,
   not a wish.
3. **Scope is negotiable in writing.** Requirements marked *Should* or *Could*
   (FR-11, FR-12, FR-13, FR-17, FR-18, FR-19, FR-22, FR-23) were implemented where
   the effort was small and are still traced, rather than silently dropped.

## 3.3 Architecture

### 3.3.1 Shape

The system is a single Python process serving server-rendered HTML:

```
browser ──HTTP──► uvicorn ──► FastAPI app
                                ├── routes (app/main.py)
                                ├── templates (Jinja2) ──► HTML
                                ├── recommendation (app/recommend.py)
                                ├── PostgreSQL via psycopg / SQLite (app/db.py)
                                └── config from environment (app/config.py)
```

![Figure 3.1 - Component and request flow, including the health endpoint, the scheduled probe and the two-stage deployment.](report/figures/architecture.png)

There is no frontend build step, no ORM, no message queue and no second service.
This is a deliberate trade-off, stated in §2.3.3: it maximises reproducibility for
whoever assesses the project and keeps every mechanism inside the report's scope.

### 3.3.2 Modules and responsibilities

| Module | Responsibility | Size |
|---|---|---|
| `app/main.py` | 55 application routes, request-scoped cart helpers, storefront catalogue and JSON login and payment-screenshot APIs, admin dish CRUD, public redirects to the storefront, access-log middleware with `X-Response-Time-ms`, `lifespan` hook calling `db.init_db()` | 878 statements |
| `app/db.py` | schema, shop and storefront seed data, all SQL, cached category list, admin CRUD and chart queries, additive migrations | 445 statements |
| `app/recommend.py` | three scoring signals and their fallbacks | 59 statements |
| `app/accounts.py` | username and email clean-up, delivery phone normalisation | 21 statements |
| `app/config.py` | stage selection, database path, secret key, cookie policy | 44 statements |
| `app/templates/` | 15 page templates, one shared base, CSRF partial | - |
| `app/static/` | backend stylesheet plus storefront-matched `admin.css`, dish photos, five progressive-enhancement scripts | - |
| `app/storefront/` | public storefront served at `/` with its own CSS, JS and images; calls `/api/login` and `/api/payment-screenshots` | - |

The route table is the interface: `GET /` serves the public storefront; `GET /menu`
and the old public ordering paths (`/shop`, `/cart`, `/orders`, `/login`, `/reset`,
`/favorites`, `/payment`, `/items/{item_id}`) redirect to the matching storefront
page, and the server-rendered ordering flow is kept under `/staff/` for staff
workflows and tests; `GET /api/storefront/catalogue` returns the seeded
14-store, 80-dish catalogue; `POST /api/login` returns the account role and
`POST /api/payment-screenshots` stores the required checkout image; `GET /staff/shop`
and `GET /staff/items/{item_id}` browse the backend menu and a dish;
`POST /staff/items/{item_id}/reviews` saves a review; `GET /staff/login`,
`POST /staff/login`, `GET /staff/reset`, `POST /staff/reset` and `POST /logout`
handle accounts; `POST /staff/favorites/toggle` and `GET /staff/favorites` manage favorites;
`POST /staff/cart/add`, `GET /staff/cart`, `POST /staff/cart/update`, `POST /staff/cart/remove` and
`POST /staff/cart/target` manage the cart; `GET /staff/payment`, `POST /staff/payment/promo` and
`POST /staff/checkout` complete checkout; `GET /staff/orders`, `GET /staff/orders/{order_id}` and
`POST /staff/orders/{order_id}/reorder` cover history; `GET /admin`,
`POST /admin/orders/{order_id}/status`,
`POST /admin/items/{item_id}/availability`, `POST /admin/reviews/{review_id}/delete`,
`GET/POST /admin/items/new`, `GET/POST /admin/items/{item_id}/edit` and
`POST /admin/items/{item_id}/delete` cover admin; `GET /owner`,
`POST /owner/profile`, `GET /owner/items/new`, `POST /owner/items/new`,
`GET /owner/items/{item_id}/edit`, `POST /owner/items/{item_id}/edit`,
`POST /owner/items/{item_id}/availability` and
`POST /owner/orders/{order_id}/status` cover the owner tools; `GET /delivery`
and `POST /delivery/orders/{order_id}/arrived` cover delivery; and `GET /health`
reports status. Four static mounts serve `/static`, `/assets`, `/css` and `/js`;
FastAPI also exposes its documentation routes.

### 3.3.3 Request flow for the menu page

1. The route asks `db.list_items()` for the filtered menu inside a
   `db.session()` context manager, which commits and closes the connection.
2. `db.categories()` supplies the category navigation from an in-process cache.
3. `main.page()` renders `menu.html` through `TemplateResponse`, injecting the cart
   count from the session.
4. The middleware records handler time into `X-Response-Time-ms`, which is what
   the benchmark reads (§3.9).

The category cache exists because the first measurement found a connection leak and
a per-render `SELECT DISTINCT` (§4.4). Invalidation is explicit: writes to `items`
call `db.invalidate_menu_cache()`, and a test covers the resulting stale-navigation
bug.

### 3.3.4 JavaScript as progressive enhancement

Five small scripts exist: a hero banner that renders a 3D dish with Three.js, a
scroll reveal for the menu cards, a location picker, and cart and favorite
enhancements that POST with `fetch` so the page stays still and the badges update
in place. None carries an ordering responsibility, and each fails safely:

- the 3D geometry is generated from primitives at runtime, so no model file is
  fetched; Three.js is a pinned CDN import declared in `menu.html` alone;
- if WebGL, the CDN or JavaScript itself is unavailable, the real dish photo in the
  banner remains, because it is plain HTML;
- the reveal returns early under `prefers-reduced-motion` and is not required for
  content to be visible;
- without JavaScript, the favorite and cart forms still submit normally and
  redirect, and the location picker simply does not open.

This keeps the graded flows free of client-side dependencies, which matters for
NFR-04 (usable without training) and for demonstrability: the system works on a
machine that has never seen the CDN.

## 3.4 Data model

Nine tables (`docs/erd.md`):

| Table | Purpose | Key |
|---|---|---|
| `users` | one row per account: username or email (or staff username), PBKDF2 hash, role | `id` |
| `auth_events` | timestamped throttle keys for failed logins | `id` |
| `customers` | one row per ordering identity, matched to a username | `id` |
| `favorites` | the dishes saved by each account | `(user_id, item_id)` |
| `reviews` | one 1 to 5 star review per customer and dish | `id` |
| `restaurants` | shop restaurants and storefront stores, plus the owner account linked to each | `id` |
| `items` | the menu: name, description, category, price in cents, calories, tags, photo path, rating, delivery time, distance, availability, restaurant, source, slug, new flag and storefront extras | `id` |
| `orders` | one row per placed order, with totals, payment method and status | `id` |
| `order_items` | the lines of an order | `(order_id, item_id)` |

Design decisions that follow from the requirements:

- **Money and calories are integers** (`price_cents`, `calories`), which satisfies
  NFR-06 and removes a whole class of rounding disagreement between page and
  database.
- **`order_items` stores unit price and unit calories as a snapshot**, so a later
  price change does not rewrite history. `orders.total_cents` and
  `orders.total_calories` are derived at checkout and stored for the same reason.
- **The schema enforces its invariants**: `CHECK (price_cents >= 0)`,
  `CHECK (quantity > 0)`, `ON DELETE CASCADE` for order lines, `PRAGMA
  foreign_keys = ON` on every connection.
- **Migrations are additive.** `CREATE TABLE IF NOT EXISTS` does not alter an
  existing database, so `db._migrate()` adds missing columns with `ALTER TABLE` and
  backfills them (this is how `items.image`, `rating_tenths`, `delivery_mins` and
  `distance_m` arrived). A fresh seed would have hidden the bug; an existing
  development database did not.
- **Seed data is realistic**: the shop seed has 16 Cambodian dishes across 5
  categories, 8 restaurants, 5 customers and 12 historical orders, which is what
  makes co-occurrence demonstrable on first run. The storefront seed adds 14
  stores and 80 dishes from `app/storefront_catalogue.json`. Both sets of rows
  share the same tables through an additive `source` column (NFR-08: no manual
  setup).

The cart itself is **not** stored in the database. It lives in Starlette's signed
cookie session as `{item_id: quantity}` with string keys, and is converted to
integers at the edges. The session also carries the user id and role; order
history is read from `orders` by the customer row whose username matches the
account, so "your history" follows the person rather than the browser.

## 3.5 Recommendation algorithm

### 3.5.1 Signals

`app/recommend.py` computes three scores for candidate items and combines them
with fixed weights:

| Signal | Source | Weight | Reason string |
|---|---|---|---|
| Co-occurrence | other orders that contained one of the cart's items | 3 | "ordered with your cart" |
| History tags | tag overlap with this customer's past orders | 2 | "from your history" |
| Popularity | `SUM(quantity)` over all orders | 1 | "popular right now" |

Formally, for candidate *j* and cart *C*:

```
co(j)   = |{ o : o ∋ some i ∈ C  ∧  o ∋ j,  j ∉ C }|          (count of distinct orders)
hist(j) = |tags(orders of customer) ∩ tags(j)|                 (only items never ordered)
pop(j)  = Σ quantity(j) / 100
score(j) = max( 3·co(j), 2·hist(j), 1·pop(j) )                 (best signal wins, not a sum)
```

Taking the maximum rather than a sum means a strong co-occurrence match is not
drowned out by popularity, and that each suggestion can name the single reason
that produced it - which satisfies FR-19 and makes the demo honest.

### 3.5.2 Fallbacks

The three "nothing to go on" cases are handled explicitly:

1. **Empty cart, no history** → popularity fills the strip (FR-13).
2. **Cart present, no co-occurrence** → history tags for a known customer, then
   popularity for the rest.
3. **Every candidate excluded** (the cart already contains the popular items) → the
   result is shorter, never empty-looking with filler.

Items unavailable (`available = 0`) and items already in the cart are excluded from
every signal. The function returns `[(item_row, reason)]`, and the templates render
the reason as a badge under each suggestion.

### 3.5.3 Cost

All three signals are single SQL queries over the order tables; there is no model,
no training step and no background job. On the seeded database the menu page costs
1.4 ms p50 and the item page 1.2 ms p50 locally (`docs/performance.md`). A learned
ranker would add a fitting pipeline for accuracy
that a sixteen-dish catalogue cannot use; that is stated as future work in §5.2.1.

## 3.6 Calorie counter

The counter is not a separate component; it is a property of the cart and order
data:

- every dish stores `calories` and shows it on the menu, the item page and the cart
  line (FR-07);
- the cart sums `quantity × calories` for the order total (FR-08);
- the customer sets a daily target, clamped to **500–6000 kcal**, and the page
  states the difference in both directions: "1050 kcal left of your 1500 kcal
  target", or how far over the order goes (FR-09);
- at checkout the totals are **recomputed from item rows**, so a tampered session
  cannot change what was paid or eaten (FR-16).

The clamp is tested at both bounds, because an unclamped target is the easiest way
for a demo to show a nonsense number.

## 3.7 Configuration and security

Three stages share one codebase and differ only in configuration
(`docs/environments.md`, NFR-10):

| Setting | dev | uat | prod |
|---|---|---|---|
| Database | Supabase PostgreSQL if `DATABASE_URL` is set, else `data/food-dev.db` | Supabase PostgreSQL if `DATABASE_URL` is set, else `data/food-uat.db` | Supabase PostgreSQL if `DATABASE_URL` is set, else `data/food-prod.db` |
| `SECRET_KEY` | fallback is allowed | fallback is allowed | **required, else the app refuses to start** |
| Session cookie | not Secure | not Secure | Secure + HTTPS redirect |

- The secret is never in the repository (NFR-07): `config.secret_key()` reads the
  environment and raises for `prod` without one. There is no `.env` loader by
  design, so a deployment cannot silently pick up a developer's file.
- The cart session is a signed cookie (`itsdangerous`), so the client cannot forge
  quantities, and totals are recomputed anyway.
- The admin screen requires `role = 'admin'`; customers get 403 and guests are
  redirected to `/login`, which forwards to the storefront profile. Passwords are
  PBKDF2-HMAC-SHA256 hashes with a per-user
  salt (FR-20, FR-21).

## 3.8 Verification

Testing is layered, and each layer answers a different question:

| Layer | Question | Where |
|---|---|---|
| Route tests | does each requirement hold end to end? | `tests/test_menu.py`, `test_cart.py`, `test_checkout.py`, `test_roles.py` |
| Algorithm tests | does each signal fire, and in the right order? | `tests/test_recommend.py` |
| Configuration tests | do the three stages differ correctly? | `tests/test_environment.py` |
| Script tests | do the probe and the acceptance test behave? | `tests/test_scripts.py` |
| Acceptance test | does the *deployed* instance work? | `scripts/smoke_uat.py` |

Practical details that make the suite trustworthy:

- `tests/conftest.py` points `FOOD_DB` and `SECRET_KEY` at a temporary directory
  **before importing the application**, because `main.py` reads those at import
  time. Each fixture re-seeds with `db.init_db(force=True)`, so tests never touch
  `data/*.db` and never depend on each other's leftovers.
- 178 tests run in about 20 seconds in the current Linux environment; CI runs them on every push.
- Coverage of `app/` is **95%** (1447 statements, 79 missed) and CI fails below 80%
  (NFR-02). The uncovered lines are defensive branches and error paths, not the main flows.
- CI (`.github/workflows/ci.yml`) runs the suite, the coverage gate, then starts the
  application and requests `/`, so an import-time error cannot merge.

## 3.9 Performance measurement

NFR-01 ("menu page under 200 ms") is measured with `scripts/bench.py`, which sends
100–200 requests per endpoint at concurrency 1, 5 and 20 against a freshly seeded
local server.

The important methodological point is **what is measured**:

- the reported number is the `X-Response-Time-ms` header set by the application's
  middleware - time inside the app;
- the client's wall clock is recorded too, but as a diagnostic, because at
  concurrency 20 it measures the benchmark client more than the server.

This distinction was learned the hard way: the first benchmark reported 182 ms p95
and appeared to breach the target, when the application's own time was about 4 ms
(§4.3.4). The same script was later used over the public internet against the
deployed instance, where round-trip time (~140 ms) is network, not application.

## 3.10 Deployment and operations

- **Hosting.** A Render Blueprint (`render.yaml`) deploys the repository's `main`
  branch as a free-plan web service in Singapore, health-checked at `/health`.
- **Health.** `GET /health` answers `{status, env, database, items}` and returns 503
  with `"degraded"` when the database fails, so it tests the dependency rather than
  only the process.
- **Monitoring.** `.github/workflows/monitor.yml` probes the deployed `/health`
  every 30 minutes with `--timeout 90 --retries 2 --retry-delay 20`, because a free
  instance sleeps; a single failed attempt is never treated as an outage.
- **Acceptance.** `scripts/smoke_uat.py` walks a real order from the outside:
  health → menu → login → dish → cart → checkout → order page, ten checks,
  non-zero exit on the first failure. It is also available as a manual GitHub
  workflow.
- **Known constraint.** Without `DATABASE_URL`, the free plan's disk is ephemeral:
  every deploy or restart rebuilds and re-seeds the database. The app supports
  Supabase PostgreSQL when that variable is set; the SQLite fallback is acceptable
  for a demo environment and is stated as a limitation rather than hidden.

## 3.11 Usability evaluation

The usability evidence uses the **System Usability Scale** ([11]) because it is short, standardised and comparable
with the "excellent" threshold of 85 ([12]).

Protocol (`docs/usability/`): eight participants outside the group, one at a time,
10–12 minutes each. Three tasks are read aloud and not explained:

1. "Find a spicy dish and add it to your cart."
2. "You want about 1,500 calories today. Check whether this order fits."
3. "Place the order and tell me the total you paid."

Success is judged by the outcome, not the route taken. Participants then complete
the ten SUS statements alone; answers are recorded in `responses.csv` and scored by
`scripts/sus_score.py`, which applies the standard formula - odd items
`answer − 1`, even items `5 − answer`, sum × 2.5 - and prints per-participant
scores plus mean and standard deviation.

**Status.** The instrument, protocol and scorer are complete; the sessions have not
been run, so no score is reported anywhere in this document. A score without
administered tasks would not be evidence (§2.3.2).

## 3.12 Tools and Technologies

| Concern | Choice | Note |
|---|---|---|
| Language | Python 3.13 (CI, deployment) | developed locally on 3.14, kept 3.13-compatible |
| Web | FastAPI, Jinja2, uvicorn | one process, no build step |
| Data | Supabase PostgreSQL via psycopg, SQLite for local dev and tests | no ORM, SQL is visible in `db.py` |
| Tests | pytest, httpx `TestClient`, pytest-cov | 178 tests, 95% coverage |
| CI | GitHub Actions | tests → coverage gate → smoke start |
| Deployment | Render Blueprint, auto-deploy from `main` | UAT only; Prod is out of scope |
| Version control | Git, one branch and pull request per change | CI must be green before merge |

![Figure 3.2 - Technology stack: server, data stores, browser and delivery tools with their logos.](report/figures/tech-stack.png)

## 3.13 Limitations of the method

Stated here so Chapter 5 does not have to introduce them as surprises:

1. **One database, two backends.** Supabase PostgreSQL serves the deployed app;
   SQLite serves local development and tests. The SQL stays in the common subset,
   so database-specific tuning is not used.
2. **Local accounts with no verification.** Password reset and login lockout
   are built (FR-30, FR-34), using username or email and password only; there is
   no email channel and no second factor, so recovery depends on access to the
   phone.
3. **Small seed corpus.** Twelve historical orders make co-occurrence
   demonstrable, not statistically meaningful; the algorithm's behaviour on a large
   catalogue is argued, not observed.
4. **Local performance numbers.** NFR-01 is measured on a laptop; the deployed
   instance is measured separately and reported separately.
5. **Usability not yet measured.** The protocol is fixed, the participants are not.
   This is the one requirement in the report with no data behind it, and it is
   reported as such.
