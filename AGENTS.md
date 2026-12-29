# AGENTS.md: smart-food-ordering

Rules apply to this folder only. It is its own repo (`ThearaGithub/smart-food-ordering`);
the lakehouse project and the assessment files in `../` (`*.docx`, `*.xlsx`) are
separate. Never edit those, and never carry their Docker or Vault rules in here.

## What this is

Project Practicum I, Group 06: a food ordering system whose two graded features are
**personalised recommendation** and a **calorie counter**. Stack is decided and
defended in `docs/requirements.md`: FastAPI + Jinja2, cart in Starlette's signed
cookie, pytest with httpx `TestClient`. The database is Supabase PostgreSQL when
`DATABASE_URL` is set, and SQLite otherwise (local dev and tests). Do not add a
frontend build step or an ORM without group agreement; report Chapter 3 has to
justify the choice.

Entrypoints:

- `app/main.py`: all routes, the login gate middleware, the `X-Response-Time-ms`
  middleware, and the `lifespan` hook that runs `db.init_db()` (schema and seed on
  first start).
- `app/db.py`: schema, seed, all SQL, the category cache, `_migrate()`, the
  PBKDF2 password helpers (`hash_password` / `verify_password`), favorites and
  the auth-event throttle helpers, and the `ensure_restaurants` / `ensure_staff`
  demo-row helpers. `ensure_storefront_catalogue()` seeds the committed
  `app/storefront_catalogue.json` (14 stores, 80 dishes) as `source='storefront'`
  rows alongside the `source='shop'` seed (8 restaurants, 16 dishes); the shop
  menu queries filter to `source='shop'`. `add_item_admin`, `update_item_admin`,
  `delete_item`, `admin_restaurants`, `admin_revenue_days` back the admin CRUD
  and charts. `connect()` returns SQLite by default, or a `PgConnection`
  wrapper around psycopg when `DATABASE_URL` is set; both run the same SQL. (`ensure_restaurants` seeds only when the `restaurants` table
  is empty, so a renamed restaurant is not re-created on restart).
- `app/recommend.py`: co-occurrence, history tags, popularity fallback. No web imports.
- `app/accounts.py`: username/email clean-up (`clean_username`, stored in
  lower-case; a phone number is still a valid username) and `normalize_phone` for
  delivery phone numbers. There is no SMS or email verification.
- `app/config.py`: the only place environment variables are read.
- `app/templates/`, `app/static/admin.css`: 15 page templates extending
  `staff_base.html`, plus `_shop_nav.html`, `_staff_tools.html` and `_csrf.html`
  partials, one stylesheet shared by all staff and ordering pages. `admin_item.html` is the admin dish
  add/edit form; `owner.html` is the restaurant owner page, `owner_item.html` the
  owner dish add/edit form (FR-43 to FR-45), and `delivery.html` the delivery
  page (FR-42). `login.html` is one form:
  username or email and password (a new identifier creates the account at once).
  `reset.html` sets or replaces a password with no code. `_csrf.html` is the
  hidden token included in every POST form. `payment.html` is the payment and
  delivery page with the demo QR (`static/img/pay-qr.png`); the public storefront
  checkout has the styled payment-screenshot upload box and no Pay now video
  link. `error.html` is the styled 400/403/404/409 page, `favorites.html` the
  favorites list.
- `app/static/img/dishes/`: one 800x600 JPEG per seeded dish (~1.2 MB), path in
  `items.image`. Wikimedia Commons photos fetched and cropped by
  `scripts/fetch_dish_photos.py` (needs Pillow, not a runtime dependency); licences
  in `CREDITS.md` beside them. Real photos only, no generated images.
- `app/static/img/All_Dishes/`: 9 category photos for the menu category tiles;
  `main.PHOTO_CATEGORIES` maps each tile to a `category` or `q` filter.
- `app/static/img/icons/`: payment logos (`ACLEDA.png`, `ABA.png`, `Wing.png`,
  `Bakong.png`, `VISA_Mastercard.png`) shown by the `pay_icon` macro in
  `payment.html`. `app/static/img/logo.png` is the header logo and favicon.
- `app/static/js/banner3d.js`: 3D hero banner on the menu page only. Geometry is
  built from Three.js primitives at runtime (no `.glb`), Three.js is a pinned CDN
  ES-module import declared in `menu.html`'s import map.
- `app/static/js/reveal.js`: scroll reveal, progressive enhancement, returns early
  under `prefers-reduced-motion`.
- `app/static/js/location.js`: top bar location menu and Leaflet/OpenStreetMap
  picker. Stores the picked place in `localStorage` under `sfo_location`.
- `app/static/js/favorites.js` and `app/static/js/cart.js`: progressive enhancement
  for the heart and Add-to-cart forms. They POST with fetch so the page stays
  still (no jump to top), then update the top bar badges in place. Without
  JavaScript the forms still submit and redirect.
- Demo-only UI data lives in `app/main.py`: the `sold` Jinja filter (rounds down
  to tens, adds `+`, FR-28). The menu restaurant strip (FR-29) reads the
  `restaurants` table through `db.all_restaurants()`, so an owner profile edit
  shows there too.

## Commands

```bash
run.bat                              # Windows: create .venv, install, serve, open browser
.venv\Scripts\Activate.ps1           # PowerShell;  source .venv/bin/activate on Linux
python -m uvicorn app.main:app --reload --port 8000
$env:FOOD_ENV="uat"; $env:SECRET_KEY="x"; python -m uvicorn app.main:app --port 8001
python -m pytest                     # 178 tests, must stay green
python -m pytest --cov=app           # 1447 statements, 79 missed, 95%; CI fails below 80%
python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com
python scripts/bench.py --url http://127.0.0.1:8000 --requests 100 --concurrency 10
python scripts/monitor.py --url http://127.0.0.1:8000/health --retries 2 --retry-delay 20
python scripts/sus_score.py docs/usability/responses.csv
```

Document generators, all needing packages that are **not** in `requirements.txt`:

```bash
pip install python-docx pillow python-pptx
python scripts/build_report_figures.py   # docs/report/figures/architecture.png and tech-stack.png
python scripts/build_report.py           # docs/report/Group06_Final_Report.docx
python scripts/build_slides.py           # docs/slides/Group06_Smart_Food_Ordering.pptx
python scripts/build_requirements_docs.py # docs/requirements-fr.docx, docs/requirements-nfr.docx
python scripts/make_usability_forms.py   # docs/usability/forms/Group06_SUS_forms.docx
```

- `pytest.ini` sets `addopts = -q`, which hides the "N passed" line. Use
  `python -m pytest -o addopts=""` for counts, and
  `python -m pytest -o addopts="" tests/test_cart.py::test_remove_item` for one test.
- Nothing loads `.env` (no `python-dotenv`). Export real variables; `.env.example` is
  documentation only.
- Two storage backends, one SQL API. With `DATABASE_URL` set (Supabase
  PostgreSQL) `connect()` uses psycopg; unset means SQLite. `DATABASE_URL` is a
  secret: keep it in the host's environment, never in git or chat. It must be the
  Postgres connection string from Supabase (Connect -> Connection string, Session
  pooler or Direct); the publishable key only opens the REST API and cannot run SQL.
  `init_db()` creates the tables on the first start against an empty database. SQLite is still
  the local fallback: one file per stage, `data/food-dev.db`, `food-uat.db`,
  `food-prod.db`, gitignored. `init_db()` runs on every start: it seeds only when
  `items` is empty, keeps existing data and applies `_migrate()`. Never commit a
  database, `DATABASE_URL`, `SECRET_KEY` or `.env`.
- The agent shell is **Git Bash on Windows** (`C:\Program Files\Git\bin\bash.exe`),
  so use POSIX syntax and forward slashes. Export env vars with `FOOD_ENV=uat
  SECRET_KEY=x python ...` in bash; PowerShell uses `$env:FOOD_ENV="uat"`. Kill a
  server with `MSYS_NO_PATHCONV=1 taskkill -PID <pid> -F` (the `//PID` form fails);
  PowerShell uses `netstat -ano | Select-String ":8000 .*LISTENING"` then
  `taskkill /PID <pid> /F`.
- Run `uvicorn` as a background process; a long-lived foreground run hangs on the
  open pipe. A stale listener keeps answering with the old code, which looks like
  "my new route 404s" - check `netstat` before debugging. A server without
  `--reload` re-reads templates but not `.py` files: new HTML can show while new
  routes and seed rows are missing. Restart it after any `app/*.py` change.
- The local `.venv` is gitignored and starts without dependencies; run
  `python -m pip install -r requirements.txt` before `pytest`. The bare system
  `python` has no pytest either. Without activating, use
  `.venv\Scripts\python.exe -m pytest ...` on Windows.
- `run.bat` installs requirements only when `.venv` is missing. After editing
  `requirements.txt`, install into the existing venv yourself; otherwise the launcher
  keeps serving with the old packages.
- The suite needs no network or external services; each fixture builds a temporary
  SQLite database. `tests/conftest.py` removes `DATABASE_URL` before importing
  `app`, so a test run never touches Supabase, even when the variable is exported.
- `run.bat` stays ASCII with CRLF.

## The submitted documents

- **Never edit `docs/report/*.docx` or `docs/slides/*.pptx` by hand.** Both are
  generated; the next build overwrites them. Edit the Markdown in `docs/` and rerun
  the generator.
- Report source: `docs/report-ch1.md` ... `report-ch6.md`, plus
  `report-references.md`, `report-appendices.md` and `report-abstract-kh.md`
  (Khmer abstract on page i). `docs/report-abstract-kh-review.md` pairs each Khmer
  sentence with its intended English, for a native speaker's check.
- Chapter headings are `Chapter N: Title`. Citations are IEEE numbers `[n]`;
  `report-references.md` is ordered by first appearance, so a new source goes at the
  end and every later citation shifts by one.
- Member names and the supervisor live in `MEMBERS` / `SUPERVISOR` in
  `scripts/build_report.py` and `MEMBERS` in `scripts/build_slides.py`. Change them
  there, not in the output.
- **No em dashes anywhere.** Use ` - `, a colon or a comma. Ranges keep the en dash
  (`100–200`). The project owner reads them as machine-written text.
- After a build, open the DOCX in Word once and update fields (Ctrl+A, F9) so the
  contents and the two lists fill, or the submission looks unfinished.

## Sources of truth

- **Requirements:** `docs/requirements.md` (FR-01...FR-45, NFR-01...NFR-10). Add the
  requirement there first, then code, then a row in `docs/rtm.md`. The course
  templates are filled in `docs/requirements-fr.md` and `docs/requirements-nfr.md`;
  `scripts/build_requirements_docs.py` renders them to
  `docs/requirements-fr.docx` and `docs/requirements-nfr.docx`.
- **Traceability:** `docs/rtm.md`. A feature without a test row is not done.
- **Schema:** `docs/erd.md` (ERD and the 1NF/2NF/3NF argument move with any schema
  change). It covers `users`, `restaurants`, `items.restaurant_id` and the item
  sort/filter columns; `items.tags` is the
  one documented normalisation deviation.
- **Environments:** `docs/environments.md` plus `app/config.py`. A setting that
  differs between stages goes there, never inline in a route.
- **Operations:** `docs/monitoring.md`, `docs/performance.md`, `docs/deploy.md`.
- **Results:** `docs/report-ch4.md`. Every figure must come from a command that was
  actually run; re-measure with `scripts/bench.py`, never edit a number.
- `docs/screenshots/*.png` are cited as evidence by Chapter 4, the RTM and the README.
  Re-capture from the deployed site after a UI change.
- `docs/submission-checklist.md` tracks the gap between our artefacts and the
  lecturer's instructions; update it when a gap closes.
- If code and docs disagree, fix the docs in the same commit.

## Conventions that bite

- **Money and calories are integers** (`price_cents`, `calories`). No floats.
- **Totals come from the database**, not the client: `db.create_order` recomputes
  from item rows (FR-16).
- Templates use the Starlette 1.x signature `TemplateResponse(request, name, context)`.
  The old `(name, context)` form fails at render time, not at import.
- Session data must be JSON-serialisable and cart keys are strings; `main.py`
  converts at the edges. Quantity clamps to 1-20, the calorie target to 500-6000.
- Recommendations return `[(item_row, reason)]` and the UI shows the reason. It is
  graded; do not drop it.
- **The category list is cached** in `db.categories()`: any write to `items` must
  call `db.invalidate_menu_cache()` or the nav goes stale
  (`test_menu.py::test_hiding_the_last_item_of_a_category_refreshes_the_nav`).
- **Schema changes must be additive in `db._migrate()`.** `CREATE TABLE IF NOT EXISTS`
  does not alter an existing `data/*.db`; add a column with `ALTER TABLE` plus a
  backfill. That is how `items.image`, the sort/filter columns
  (`rating_tenths`, `delivery_mins`, `distance_m`) and `items.restaurant_id` shipped.
  New tables come from `SCHEMA` (`CREATE TABLE IF NOT EXISTS`), new demo rows from
  the `ensure_*()` helpers. A fresh seed hides the bug; an existing dev database
  does not.
- **Menu sort values are whitelisted in `db.SORTS`** (`relevance`, `fastest`,
  `distance`, `top_rated`); never interpolate an unknown `sort` query value into SQL.
  Ratings are integer tenths (`46` displays as `4.6`); the Jinja `rating` / `distance`
  filters format them. The menu is a two-column `.menu-layout`: Filters rail (sort
  radios + Cuisines) on the left, grid on the right.
- **Latency comes from `X-Response-Time-ms`** (middleware). Never quote a client-side
  wall clock as the app's response time; that mistake is written up in
  `docs/performance.md`.
- **Keep SQL valid on both backends.** `PgConnection` translates `?` to `%s`, so
  write `?` placeholders only. Use `RETURNING id` (never `.lastrowid`),
  `ON CONFLICT ... DO NOTHING` (never `INSERT OR IGNORE`), `db._columns()` for
  column checks (never `PRAGMA table_info`), and no `executescript`. `LIKE` is
  case-sensitive in PostgreSQL, so search uses `LOWER(...) LIKE LOWER(?)`. After
  a backend change, run the SQLite suite, then smoke-test against Supabase.
- **`FOOD_ENV` and `SECRET_KEY` are read at import time** (`main.py` builds the
  middleware on import). `tests/conftest.py` sets `FOOD_DB`/`SECRET_KEY` to a temp
  directory and removes `DATABASE_URL` before importing `app`, and each fixture
  re-seeds with `db.init_db(force=True)`; tests never touch `data/*.db` or Supabase.
  Monkeypatch these before that import.
- **`prefers-reduced-motion` is true on this machine.** Headless Chrome and any
  Windows box with animations off report `reduce`, so the banner does not spin or
  auto-advance. That is correct: do not hard-code motion on. The carousel advance is
  deliberately not gated on the media query; only the spin and fades are.
- **Target Python 3.13.** CI and `render.yaml` pin 3.13, and the local `.venv` is
  3.13.15. Run the tests with the venv interpreter (`.venv\Scripts\python.exe`);
  the system `python` has no pytest. Keep the code 3.13-safe.
- `FOOD_ENV=prod` without `SECRET_KEY` raises at import, by design. Do not add a
  fallback.
- Browsing is public, but `/staff/cart`, `/staff/checkout`, `/staff/payment`, `/staff/orders`, `/admin`,
  `/owner` and `/delivery`
  require an account. Guests on `/staff/*` go to `/staff/login?next=...`; guests on
  `/admin`, `/owner` or `/delivery` go to `/login`, which now redirects to the storefront
  profile at `/#/profile`. The middleware reads `PROTECTED_PREFIXES` in `app/main.py`;
  add any new private prefix there. The old public ordering paths (`/shop`, `/cart`,
  `/orders`, `/login`, `/reset`, `/favorites`, `/payment`, `/checkout` POST, `/items/{id}`)
  redirect to the storefront; the server-rendered ordering flow lives under `/staff/`.
  `/staff/favorites` and the favorite hearts are
  public; for a signed-in account favorites live in the `favorites` table, and for
  a guest in the session cookie under `favorites` (merged into the table on login).
  The gate middleware (`require_login`) is registered **before** `SessionMiddleware`
  so the session is populated; adding it after would read an empty session. The admin screen is limited to `role = 'admin'`; the account is seeded from
  `ADMIN_USERNAME`/`ADMIN_PASSWORD` (default `admin` / `admin123`), so change the
  password in a real deployment. Passwords are PBKDF2 hashes in the `users` table.
  The admin dashboard shows totals (orders, revenue, calories sold, live menu items,
  reviews), three charts (orders by status, seven-day revenue, top dishes), recent
  orders, review moderation (`POST /admin/reviews/{id}/delete` recalculates the
  dish rating; 404 if missing), and a menu table covering shop and storefront
  dishes. Admin dish CRUD is `GET/POST /admin/items/new`,
  `GET/POST /admin/items/{item_id}/edit` and `POST /admin/items/{item_id}/delete`;
  deleting a dish with order history sets `available=0` instead of deleting it.
  The dashboard defaults to the light theme.
- **Owner and delivery are roles, not extra screens.** `/owner` needs
  `role = 'owner'` and reads the restaurant linked by `restaurants.owner_user_id`;
  an owner acts only on its own dishes and on orders that contain one of those
  dishes, and may set the status to `preparing` or `delivering` only. `/delivery`
  needs `role = 'delivery'`; it lists `delivering` orders and can only move one
  to `arrived` (`POST /delivery/orders/{id}/arrived`). The demo accounts are seeded from `OWNER_USERNAME` /
  `OWNER_PASSWORD` (default `owner` / `owner123`) and `DELIVERY_USERNAME` /
  `DELIVERY_PASSWORD` (default `delivery` / `delivery123`); the owner is linked
  to Khmer Kitchen when no restaurant has an owner. A customer gets 403 on both pages.
  The owner edits the restaurant profile at `/owner/profile` and adds or edits its
  own dishes at `/owner/items/new` and `/owner/items/{id}/edit` (FR-43 to FR-45),
  and hides or shows one of its dishes with `/owner/items/{id}/availability`.
  The photo must be a file under `app/static/img/dishes/`; prices come in as USD
  text (`parse_price_cents`) and distance as km text (`parse_distance_m`), and
  both become integer cents and metres. A new dish starts at `rating_tenths = 0`
  and `available = 1`, add and edit call `invalidate_menu_cache()`, and another
  restaurant's dish gets 404.
- **Promo codes and order statuses are whitelists.** `PROMO_CODES` in
  `app/main.py` holds the demo codes only (`SAVE5` = $0.50 off, `SAVE10` = 10% off;
  the discount never exceeds the subtotal). `db.ORDER_STATUSES` is `placed`,
  `preparing`, `delivering`, `arrived`; `db.OWNER_STATUSES` is `preparing`,
  `delivering` only. Admin can set any order status. Stored values are shown as
  Order placed, Preparing, Delivering and Arrived through `db.STATUS_LABELS` and
  the `status_label` Jinja filter; `db._migrate()` maps the old values
  `on the way` and `delivered` to `delivering` and `arrived`.
- **One review per account per dish.** `db.save_review` upserts on
  `(user_id, item_id)`; the rating must be 1-5 stars, comments are trimmed to 300
  characters and public names are masked with the `mask` filter.
  `db.refresh_item_rating` rewrites `items.rating_tenths` to the review average,
  so seeded ratings change once reviews exist.
- **Every POST route calls `check_csrf`** and every POST form includes
  `_csrf.html`; tests send the token as the `X-CSRF-Token` header (the middleware
  echoes the session token on every response, and `tests/conftest.py` sets the
  header). Logout is a POST form, not a GET link. A missing or wrong token is a
  400 error page.
- **Order pages are private.** `owned_order` checks `orders.customer_id` against
  the session `customer_id` (admins may view any order); a mismatch is a 404.
  Use it for any new route that reads one order.
- **Login is username or email plus password, with no verification.** A new
  valid identifier creates the account at once; an existing one must match its
  password. Five wrong passwords lock the identifier for 10 minutes through
  `auth_events` (`login:<identifier>`). `/staff/reset` sets or replaces a password
  without a code.
- **Fetch endpoints return JSON when the request has `X-Requested-With: fetch`.**
  `POST /staff/favorites/toggle` returns `{"active", "count"}` and `POST /staff/cart/add`
  returns `{"count", "item_id"}`; normal form posts still redirect (303). Keep
  both paths working when you change these routes.
- **No real payment is taken.** `PAYMENT_METHODS` in `app/main.py` is the
  whitelist (ACLEDA, ABA KHQR, Wing, Bakong, Visa/Mastercard); an unknown method
  is rejected. The payment page also shows a demo QR (`pay-qr.png`); only the
  Continue button posts the order. The public storefront checkout requires a
  payment screenshot and has no Pay now video link. `orders.payment_method` defaults to `'ACLEDA'` and gets an additive
  `ALTER TABLE` plus backfill in `db._migrate()`. Checkout also requires a
  delivery address and a valid phone (`orders.delivery_address`, `delivery_phone`,
  both additive in `_migrate()`).
- **Error pages are HTML.** `main.py`'s `http_error` handler renders `error.html`
  for 400, 403, 404 and 409; do not let these fall back to FastAPI's JSON response.
- Accounts are keyed by `users.username`, which stores the lower-case username or
  email address (a phone number still works as a username); the seeded admin keeps
  username `admin`. A new identifier creates the account at login or at `/staff/reset`.
  Accounts are matched to order history by the `customers` row with the same
  username, not a foreign key; both rows are created together. There are 9 tables
  (no `sms_codes`).
- Test fixtures live in `tests/conftest.py`: `client` is signed in as a fresh
  customer, `admin_client` as the seeded admin, `guest` is signed out, `conn` is a
  raw DB connection, and `ids("Dish name")` looks up a seeded item id. Each fixture
  calls `db.init_db(force=True)`. `tests/test_roles.py::login_as` opens a staff client
  without re-seeding; do not call `db.init_db(force=True)` after placing an order in
  that test.

## `app/storefront/` (the public home page)

A standalone, no-build static storefront (`index.html` + `css/styles.css` +
`js/data.js` + `js/app.js`, hash routing). It is the main site: `GET /` returns
its `index.html`, and `/assets`, `/css`, `/js` are mounted from
`app/storefront/`. The old `/menu` route and the old public `/shop` paths redirect to the storefront.
The graded FastAPI ordering flow (menu, cart, recommendation, calorie counter,
accounts, orders) lives under `/staff/shop`, while `/admin`, `/owner` and
`/delivery` are the modern staff pages.

- No npm and no build step. Open http://127.0.0.1:8000/ after starting the app.
- Tests: `test_menu.py` checks that `/` serves the storefront; backend menu
  assertions use `/staff/shop`; `test_roles.py` checks the `/menu` redirect;
  `tests/test_admin_catalogue.py` covers the storefront catalogue, the New tab,
  admin dish CRUD, light default and charts. Any new backend menu link uses
  `/staff/shop`, not `/`.
- The brand in the UI is Smart Food only. Do not add the reference app name or
  links to the storefront.
- Header and footer use the Smart Food logo `assets/img/logo.png`; no
  reference-app branding remains. The storefront checkout shows
  `assets/img/pay-qr.png`, a styled payment-screenshot upload box (preview, file
  name, hidden file input) and the real "Continue and place order" button; there
  is no Pay now video link. Order ids start with `SF` and statuses are Preparing,
  Delivering and Arrived.
- Catalogue: `app/storefront_catalogue.json` holds 14 stores and 80 dishes plus
  banners, 20 category shortcuts, brands, the "Lunch Must-Haves" rail, reviews,
  payments, promos and regions. `db.ensure_storefront_catalogue()` seeds it into
  the database as `source='storefront'` rows, and `GET /api/storefront/catalogue`
  returns it at boot; the storefront replaces its `STORES` array in place and
  re-renders. `js/data.js` stays as the static fallback. Images in
  `assets/img/feed/` are demo assets.
- Home tabs: Recommend / Brand / New Store / Free Delivery / New. The New tab,
  right of Free Delivery, shows seeded new dishes (`hp-01`, `jp-01`, `fr-01`) and
  any storefront dish an admin marks New. Stores carry `cats` and may set
  `groups` and `deal`.
- Its state key is `smart-food-storefront-v1`; money is integer cents, KHR is
  display only at 4075, promo codes `SAVE5` / `FREESHIP`.
- Calorie counter: every dish shows kcal, the dish page shows kcal per serving and
  for the quantity, the cart has a Calorie counter card with a daily goal
  (500-6000, presets 1500/2000/2500) and a meal tip, and orders store
  `totalCalories` and `calorieGoal`. Non-food items show "Non-food".
- Theme: light by default. The moon/sun button toggles `data-theme="dark"` and
  saves `state.theme`; the inline script in `index.html` and `effectiveTheme()`
  only use dark when the saved choice is dark.
- A fixed `.fab-stack` at the bottom right holds a Home button (`#/home`) and a
  Back-to-top button that appears after 320 px of scroll. Motion (`riseIn`,
  `popIn`, `sheetUp`, `floaty`) is disabled under `prefers-reduced-motion`.
- Admin management: `/admin` lists shop and storefront dishes; add/edit selects
  from `dish_images`, and storefront dishes expose `is_new` and `available`.
  Storefront dishes appear in `/api/storefront/catalogue` and the store grid.
- `app/storefront/docs/*.png` are its README screenshots; re-capture from the
  current app after UI changes.

## Git

- `git pull --ff-only` before editing; if a push is rejected, pull and rebase.
  **Never force-push `main`.**
- Branch, PR, then merge only after CI is green (`gh pr merge --merge --delete-branch`).
  Branch protection is not configured on `main`, so this is convention.
- **No AI attribution**: no `Co-Authored-By`, no "Generated with", no emoji. Each
  commit says why the change was made.
- CI (`.github/workflows/ci.yml`) runs tests, a coverage gate at 80%, then starts the
  app and curls `/`.
- `.github/workflows/monitor.yml` probes the deployed `/health` every 30 minutes and
  does nothing until the `UAT_URL` repository variable exists. It uses
  `--timeout 90 --retries 2 --retry-delay 20` because a free Render instance sleeps;
  never alert on one failed attempt.
- `.github/workflows/uat-smoke.yml` is manual only: every run places a real order.
- A docs-only merge still redeploys UAT, so rerun `scripts/smoke_uat.py` after one.

## Status: do not overclaim

Delivered: FR-01...FR-45 with tests, NFR-01...NFR-10 with evidence, CI plus coverage
gate, ERD, traceability, Dev/UAT/PROD configuration, `/health` with probe and webhook
path, NFR-01 measurements, SUS instrument and scorer, report Chapters 1-6 plus a
generated DOCX in the RUPP layout, a 17-slide deck with timed speaker notes and stack logos in the README, report and slides,
printable usability forms, deploy runbook, acceptance test.

Also built after the requirements baseline: username/email accounts with password
login, an admin-only admin screen, and the menu Filters rail (sort by relevance / fastest
delivery / distance / top rated, plus cuisines) as FR-20 to FR-23; the payment
page with its demo QR, styled error pages, top bar location
picker, dish favorites, demo amount sold and the scrollable restaurant bar as
FR-24 to FR-29; password reset, account favorites, order again, delivery details,
and order privacy plus CSRF and rate-limit hardening as FR-30 to FR-34; a demo
promo code at checkout, admin order status, a sticky phone cart bar, dish reviews
with an average rating, calorie goal presets with a meal tip and a Recommended
for you row on the home page as FR-35 to FR-40; a restaurant owner role with its
own restaurant page and a delivery role with a delivering list as FR-41 and
FR-42; the owner profile
editor and owner dish add/edit forms as FR-43 to FR-45. Keep those rows and the
tests in step when the flows change. The generated report, slides and requirements
`.docx` files include FR-35 to FR-45; rerun `build_report.py`, `build_slides.py`
and `build_requirements_docs.py` after changing a count or figure, then update the
DOCX TOC field.

UAT is deployed and verified: <https://smart-food-ordering-uat.onrender.com> (free
plan, Singapore, auto-deploy from `main`, `/health` reports `env: uat`, smoke 10/10).
The free plan re-seeds the database on every deploy or restart, so never promise a
demo order survives. Storage can use Supabase PostgreSQL through `DATABASE_URL`
(psycopg); without that variable the app uses the SQLite files above.

Missing, and each one is scored. Never state that these exist:

1. **A real SUS score.** Kit, protocol, forms and scorer exist; the score needs eight
   human participants. Never invent responses, never report a mean from fewer than
   eight valid rows.
2. **A native review of the Khmer abstract.** It is written and included; only a
   Khmer speaker can confirm the wording.
3. **A rehearsal.** Deck and script exist, nobody has run the 15 minutes including
   Q&A, and the free instance sleeps.
4. **Signatures:** supervisor and member lines are blank, and the date beside each.
5. A live webhook alert: the failure path is tested, no real outage has ever been
   alerted to a real chat.

## Reviewing others

Group 06 grades Group 04 (Intelligent University Room Booking, LLM chatbot) and Group
07 (Khmer word segmentation, BiLSTM) with the same rubric. Their code is theirs:
review it, do not rewrite it.
