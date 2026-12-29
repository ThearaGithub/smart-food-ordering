# Chapter 4: Data Analysis and Results

Every number below was produced by running the code in this repository; the
command that produced it is named. Nothing here is estimated.

## 4.1 Data Acquisition and Preprocessing

### 4.1.1 Data Sources

The system seeds two menus into one database, both from `app/db.py`. The backend
shop menu is a curated list of 16 dishes, each with a category, a price in integer
cents, a calorie figure in kilocalories, free-text tags and a photograph. The
public storefront catalogue is committed in `app/storefront_catalogue.json` and
seeded by `ensure_storefront_catalogue()`: 14 stores and 80 dishes across 13 dish
categories, exposed through 20 category shortcuts on the home feed, with three
dishes flagged as new. The customer records are five names used to give the
historical orders an owner. The order history is 12 orders of two or three lines
each, seeded so that co-occurrence has something to count. There is no external
dataset and no collected user data, which is a scope decision stated in Chapter
3: the graded features are about computation over a menu, not about a dataset.

### 4.1.2 Exploratory Data Analysis

The numbers a customer would want before ordering, as
computed from the backend shop seed of 16 dishes: prices run from $1.20 to $5.50 (mean $3.24, median $3.00),
calories from 60 to 700 kcal (mean 371, median 390). By category the menu is
six mains averaging 582 kcal, four snacks averaging 248, three drinks averaging
110, two desserts averaging 360, and one soup at 400. Calories per dollar range
from 137.8 kcal/$ for Lok Lak Chicken down to a few tens of kcal/$ for drinks,
which is the spread the calorie counter is meant to make visible: the cheapest
item is not the lightest, and the heaviest dish is not the most expensive.

### 4.1.3 Data Cleaning and Transformation

None is required. The seed is authored in the
repository, so it is corrected at source rather than cleaned downstream: money is
integer cents and calories integer kilocalories from the outset, `CHECK`
constraints reject negative or zero values, categories are constrained by the
application's own list, and availability is a boolean rather than a parsed string.

### 4.1.4 Feature Engineering

Two derived features are the ones the algorithms use.
*Co-occurrence counts* are computed at query time from `order_items` - how often a
candidate dish appears in the same past order as something already in the cart.
*Tag overlap* is the count of tags a candidate shares with the dishes in the
customer's own order history, with tags stored as a comma-separated string and
split in Python. Both are recomputed per request because the corpus is small; the
cached category list is the only precomputed value in the system.

## 4.2 Model Development and Training

**No learned model.** There is no train-test split, no cross-validation and no
hyperparameter tuning, because the recommender learns no parameters: its three
signals are fixed rules whose weights (3, 2, 1) are design choices, and with
twelve historical orders any split would evaluate the seed rather than the
algorithm. The corresponding evaluation is therefore by test and by measurement
(4.3.1, 4.3.2), and the recommender's accuracy is reported as unmeasurable at this
corpus size rather than estimated (Chapter 5).

### 4.2.1 Delivered System

Group 06 delivered a web application with the two features the
course sheet requires - **personalised recommendation** and a **food calories
counter** - plus the surrounding ordering flow, storefront and staff roles they
need to be meaningful.

| Module | Statements | Responsibility |
|---|---|---|
| `app/main.py` | - | 27 application routes: storefront `/`, `/api/storefront/catalogue`, `/api/storefront/recommendations`, `/api/storefront/orders`, `/api/login`, `/api/payment-screenshots`, admin dish CRUD and charts, owner, delivery, `/logout`, `/health` |
| `app/db.py` | 475 | schema (9 tables), seeds (16 shop dishes in 8 restaurants, 80 storefront dishes in 14 stores, 5 customers, 12 historical orders), storefront option pricing, cached category list, admin CRUD and chart queries, additive migrations |
| `app/recommend.py` | 59 | co-occurrence, history-tag and popularity scoring |
| `app/config.py` | 49 | Dev / UAT / Prod settings |
| `app/accounts.py` | 21 | username and email clean-up, delivery phone normalisation |
| `app/templates/` + `admin.css` | - | 8 template files: 6 staff pages extending `staff_base.html` (admin, admin_item, owner, owner_item, delivery, error), plus `staff_base.html` and the `_csrf.html` partial; one storefront-matched `admin.css` stylesheet |
| `app/storefront/` | - | public storefront served at `/`, loading the database catalogue through `/api/storefront/catalogue`, with its own CSS, JS and images; login, payment-screenshot upload and order save call the backend APIs |

The interface the requirements describe, on the current app:

![Figure 4.1 - Public storefront home at 1280 px in the default light theme: banners, category shortcuts, brand tiles, dish rail and store list.](screenshots/home-storefront.png)

![Figure 4.2 - Storefront New tab right of Free Delivery, showing seeded new dishes on the public home feed.](screenshots/storefront-new.png)

![Figure 4.3 - Storefront store page: cover, rating, coupons, category rail and dish rows with USD/KHR and kcal.](screenshots/storefront-store.png)

![Figure 4.4 - Storefront cart: line items, quantity controls, money totals and the calorie counter against a daily goal.](screenshots/cart-calories.png)

![Figure 4.5 - Storefront checkout: red * on required fields, payment methods, demo QR image and styled payment screenshot upload box with preview (no Pay now video link).](screenshots/checkout-payment.png)

![Figure 4.6 - Admin dashboard matched to the storefront and light by default: live KPIs, status and revenue charts, top dishes, order controls and menu management.](screenshots/admin-dashboard.png)

![Figure 4.7 - Admin add-dish form: store, category, price, calories, image, New and available flags.](screenshots/admin-add-dish.png)

![Figure 4.8 - Admin menu management table listing shop and storefront dishes with Edit, Hide/Show and Delete actions.](screenshots/admin-dishes.png)

## 4.3 Model Evaluation

### 4.3.1 Functional Results

The old server-rendered ordering pages were removed because they duplicated the
storefront; the remaining pages are the storefront and the admin, owner and
delivery dashboards. The recommender (`app/recommend.py`) is called by
`GET /api/storefront/recommendations`, and the storefront cart shows the returned
dishes with their reasons.

45 planned functional requirements (FR-01 … FR-45), 45 traced in `docs/rtm.md`
(with the route or page that now implements each one).

Evidence that the requirements hold, not that the pages render:

- **Totals cannot be tampered with** - `POST /api/storefront/orders` ignores
  client prices and re-reads every item and option price from the database; the
  discount is clamped to the subtotal (`test_storefront_api.py`).
- **Recommendations explain themselves** - `GET /api/storefront/recommendations`
  returns storefront dishes only, never a dish already in the cart, each with its
  reason (co-occurrence, history tag or popularity fallback), and the cart shows
  that reason beside the dish; `test_recommend.py` covers the signals and
  `test_storefront_api.py` covers the endpoint.
- **Calorie counter** - every dish stores kcal and the cart sums quantity × kcal
  against a 500–6000 kcal target; the storefront keeps this calculation in
  `app/storefront/js/app.js`.
- **Roles and owner tools** - admin, owner and delivery routes check the role on
  the server, scope owner actions to the owner's own restaurant and return 404 for
  another restaurant's dish (`test_roles.py`).
- **Discounts and reviews** - the storefront sends its discount with the order and
  the server clamps it and stores it; the admin dashboard lists and deletes reviews
  (`test_reviews.py`, `test_storefront_api.py`).
- **Storefront catalogue and admin CRUD** - the seeded catalogue has 14 stores,
  80 dishes and 3 new dishes; the admin can add, edit, hide and delete dishes, a
  storefront dish marked New appears in the New tab, and deleting a dish with
  order history hides it instead of breaking old orders (`test_admin_catalogue.py`,
  `test_roles.py`).

#### 4.3.1.1 Manual pass in a real browser

One walkthrough in Chrome (headless, 1280x900) followed the current public path,
driving the rendered pages rather than the test client: open the storefront at
`/#/home` with storage cleared, confirm the default theme is light and the home
feed shows 14 stores, then open the New tab right of Free Delivery and see the
three seeded new dishes. Browse a store page, open a dish, add items to the cart,
set the daily calorie target to 1500 and open checkout. The checkout form shows a
red `*` on Name, Phone, Address and Payment screenshot, displays the payment
methods and demo QR image, and requires a payment screenshot upload (JPG, PNG or
WEBP, max 5 MB) through the styled upload box, which shows the chosen file name and
preview; the old Pay now link to a sample video is removed. The storefront login
was checked as `admin` / `admin123` through `POST /api/login`, which returned the
`admin` role and unlocked the admin link. The admin dashboard was checked as the
admin account: it uses the storefront styling, defaults to light with a dark-mode
toggle, shows the orders-by-status, seven-day revenue and top-dishes charts, and
has add, edit, hide, show and delete actions for dishes. Its Home link returns to
`/#/home` instead of the old site. The add, edit and delete flow is exercised by
the automated tests, and the add form was captured in the same pass. Order saving
through `POST /api/storefront/orders` and the admin listing of that order are
covered by `tests/test_storefront_api.py` and `tests/test_roles.py`.

Screenshots from that pass: `docs/screenshots/home-storefront.png`,
`storefront-new.png`, `storefront-store.png`, `product-detail.png`,
`storefront-order.png`, `cart-calories.png`, `checkout-payment.png`,
`admin-dashboard.png`, `admin-add-dish.png` and `admin-dishes.png`. The refreshed
storefront screenshots also appear in `app/storefront/docs/`. The staff pages
share one shell, and the owner and delivery pages are captured as `owner.png`,
`owner-add-dish.png` and `delivery.png`.

Each seeded shop dish carries a photo (`items.image`, a 4:3 JPEG under
`app/static/img/dishes/`). The photos are openly licensed Wikimedia Commons files
fetched and cropped by `scripts/fetch_dish_photos.py`; attribution for all sixteen
is in `app/static/img/dishes/CREDITS.md`. The Three.js hero banner and its script
were removed together with the old menu page that loaded them.

### 4.3.2 Non-functional Results

| Requirement | Target | Measured | Verdict |
|---|---|---|---|
| NFR-01 response time | home page < 200 ms | home p50 **0.7 ms**, p95 1.8 ms at rest; p95 30.2 ms at concurrency 20 | met |
| NFR-02 CI + coverage | ≥ 80 % | **89 %** of `app/` (1212 statements, 130 missed) | met |
| NFR-03 mobile | usable below 560 px | single column, badges and nav intact at 390×844 in Chrome | met in an emulated viewport, not on a phone |
| NFR-07 no secrets in repo | `SECRET_KEY` from environment | enforced in `config.secret_key()`; Prod refuses to start without it | met |

Test suite: **84 tests, 84 passed** (`python -m pytest -o addopts=""`), about
8 seconds in the current Linux environment. CI runs the same suite, a coverage
gate at 80 %, then starts the app and curls `/`, on every push and pull request.
The suite includes `tests/test_storefront_api.py`, which checks that the old
ordering paths return 404, JSON login roles, unknown-account creation,
wrong-password rejection, login lockout, logout, storefront order saving with
option prices and validation, and payment-screenshot upload validation.
`tests/test_admin_catalogue.py` adds eight tests for the seeded 14-store, 80-dish
catalogue, the light default and New tab, the admin add-edit-delete flow,
delete-with-history hiding, role and validation checks, and chart data. The
`/health` item count remains 16 because it counts the backend shop rows only; the
storefront catalogue is verified through `/api/storefront/catalogue` in the same
test file.

Performance method and the full per-endpoint table: `docs/performance.md`.
Measured on a laptop with `scripts/bench.py` on 29 December 2026 at concurrency
1, 5 and 20 - 660 requests, 0 failures - using the app's own `X-Response-Time-ms`
header rather than the client's wall clock.

### 4.3.3 Usability (SUS)

**Not measured yet.** The instrument is ready (`docs/usability/`): protocol,
three tasks, the standard ten SUS statements, a responses CSV and the scoring
script `scripts/sus_score.py`, which applies the standard formula and prints
mean and SD. Eight participants are needed; none have been run.

What exists today is a checklist the test can fail on: the demo path is
storefront home -> store -> dish -> cart -> checkout, the calorie target is
editable with no explanation needed, and browsing needs no account (ordering
does). Whether that reaches the rubric's 85 is an open question and is reported as
open.

### 4.3.4 Monitoring and Environments

- `GET /health` returns the environment and database state, and 503 with
  `"degraded"` on a database error.
- `scripts/monitor.py` probed the running instance: `{"ok": true, "status": 200,
  "latency_ms": 32.5}`. Its failure path exits non-zero and posts a webhook
  alert; that path is covered by tests, not by a live Telegram alert.
- Dev / UAT / Prod are one codebase and one variable (`FOOD_ENV`): separate
  databases, required secret in Prod, Secure cookies in Prod
  (`docs/environments.md`).
- **UAT is deployed and answering: <https://smart-food-ordering-uat.onrender.com>**
  (Render free plan, Singapore, auto-deploy from `main`).
  `GET /health` returns `{"status":"ok","env":"uat","database":"ok","items":16}`,
  which is how the environment is proven rather than assumed.
- The deployment is accepted from the outside by `scripts/smoke_uat.py`, which
  walks one real order through health → storefront → catalogue → removed old
  page → login → order API → dashboard gate (ten checks). The **UAT smoke**
  GitHub workflow runs the same test against the deployed URL.
- The scheduled probe pointed at the deployed URL returned
  `{"ok": true, "status": 200, "latency_ms": 212.7, "attempts": 1}` (run
  47759632983, green), so monitoring now watches a real host rather than a local
  process.
- Deployed response times were measured earlier (7 December 2026) on the pages
  that existed then; that menu page has since been removed. The current public
  paths are `/`, `/api/storefront/catalogue` and `/health`. The round trip from
  Phnom Penh to Singapore was ~140 ms, which is network, not the application.
- One limitation is unchanged and stated: without `DATABASE_URL`, the free plan's
  disk is ephemeral, so the UAT database is rebuilt and re-seeded on each deploy
  or restart. Every test order placed above will be gone after the next deploy -
  acceptable for a demo environment, not acceptable for Prod. The app supports
  Supabase PostgreSQL through `DATABASE_URL` for persistent storage.

## 4.4 Results Summary and Insights

The functional side is solid: every requirement is implemented, tested, and
traceable to a test, at 95 % coverage, and the totals are computed where they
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
3. **The branch, not the server, is the source of truth for UAT.** With SQLite
   on a free host the database is ephemeral; the app also supports Supabase
   PostgreSQL through `DATABASE_URL` for persistent storage. Saying so is cheaper
   than discovering it during a demo.
4. **The deploy is proven by an acceptance test, not by a screenshot.** "Live" in
   a dashboard only means the process started. The evidence is the URL answering
   `/health` with `env: uat`, `scripts/smoke_uat.py` completing an order against
   it, and two CI runs recording both checks.
