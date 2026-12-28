# Demo script - 8 minutes, live on UAT

Target: <https://smart-food-ordering-uat.onrender.com>. Two presenters is easier
than one: one drives, one talks. Rehearse twice with a timer; the numbers below
are the marks to hit.

**Before you start (5 minutes earlier).**

1. Open the storefront home at `/#/home` in a normal Chrome window (not
   incognito) and let the free instance wake - it sleeps when idle and the first
   request can take ~20 s.
2. Leave the tab at the top of the storefront home. Have a second tab on `/shop`
   for the backend recommendation demo and a third on `/admin`.
3. Have `/health` and the GitHub Actions page ready in two more tabs.
4. Terminal open in the repo, `.venv` active, ready to run the smoke test.
5. Phone or a narrow window ready for the mobile shot (section 6).
6. If the room's network fails, switch to `./run.sh` locally - the demo is identical
   except the URL.

---

## 1. Framing - 40 s

> "Group 06, Smart Food Ordering System. The course sheet fixes two features:
> personalised recommendation and a calorie counter. Everything you will see runs
> on the URL on screen - it is deployed, not a local server."

Do not read the slide. Say what it is and move.

## 2. The public storefront - 45 s

Open `<UAT_URL>/#/home` (the old `/menu` address now redirects here): point at the
banner cards, the 20 category shortcuts, the "Lunch Must-Haves" dish rail and the
store list. Open a store page.

> "The public site is the storefront served at `/`: categories, stores, dish
> pages with photos and calories, cart and checkout. The backend ordering app is
> kept at `/shop` for staff features and the recommender."

Point at the store page: rating, distance, delivery time, coupons and the dish
rows reading price in USD and KHR plus kcal per dish.

## 3. Calorie counter - 90 s (this is graded feature #2)

On the storefront, open a dish and add it to the cart, then open **Cart**.

> "Every dish carries its calories, and the cart totals them for the whole order
> against a daily goal."

Show the Calorie counter card: change the daily goal to `1500` (or tap the 1500
preset), then change quantity and point at the "kcal left" or "over" wording.
The goal is clamped to 500-6000.

Then switch to `/shop` for the server-rendered flow: log in with username/email
and password (new identifier creates the account at once; no code), open **Fish
Amok**, **Add** and **Cart**. Set the target to 1500 and point at
`450 kcal in this order - 1050 kcal left of your 1500 kcal target`.

**Expected:** at 4 x 450 = 1800 kcal the counter switches to the over wording;
totals are recomputed on the server at checkout.

## 4. Recommendation - 90 s (this is graded feature #1)

On `/shop`, with Fish Amok in the cart, look at the **Goes well with** strip on
the item page and the recommendation strip after the cart.

> "Three signals, in order: what other customers ordered in the same order as your
> cart - the Amazon 'customers also bought' idea; items that share tags with what
> you ordered before; and popularity when we know nothing yet. Every suggestion
> states which one it used, because a recommendation you cannot explain is not
> gradeable."

Read one badge aloud: *"ordered with your cart"*. Open **Papaya Salad** and point
at a different badge - *"from your history"* or *"popular right now"* - as the
fallback case.

## 5. Checkout and the admin record - 60 s

On the storefront, open **Checkout**. Point at the red `*` on the required fields
(Name, Phone, Address, Payment screenshot). Show the payment methods, the demo
QR image, and the required **Payment screenshot** upload (JPG/PNG/WEBP, max 5 MB).
There is no Pay now video link: the QR is an image only and **Continue and place
order** is the action.

> "The required fields are marked in red, and the payment screenshot is mandatory.
> The upload goes to the server and the order keeps the screenshot URL. Totals
> are recomputed from the database at checkout, so a tampered cart cannot change
> what you pay."

Then open `/admin` after logging in as `admin` / `admin123`. Point at the
storefront-styled dashboard: red/white cards, dark-mode toggle, KPIs, order
pipeline, recent orders with status controls, menu availability and review
moderation. Click **Home** or the logo: it returns to the storefront, not the old
site. On `/shop`, place a backend order and show the same order in the admin list;
set the status to **Delivering** and show it moving to **Arrived** from the
delivery account or admin.

> "The admin screen is limited to the admin role; a customer gets 403 and a guest
> is sent to the login page. Passwords are PBKDF2 hashes, never plain text. The
> storefront login calls the backend `/api/login` and shows admin, owner and
> delivery panels for staff accounts."

## 6. Mobile - 30 s

Resize to a phone width, or show the phone.

> "One column below 560 px, the calorie badge stays on the item line, no hamburger."

## 7. The engineering behind it - 90 s

Switch to the terminal:

```bash
python -m pytest -o addopts="" --cov=app
```

**Expected:** `169 passed`, coverage `95%`, in about 4 minutes locally (faster in CI).

> "One hundred and sixty-nine tests, 95% coverage, and CI fails the build below
> 80%. The whole flow is traceable: every requirement is in the traceability
> matrix with the test that covers it."

Then:

```bash
python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com
```

**Expected:** `10/10 checks passed` - it places a real order against the live site.

> "This is how we accept a deployment: not 'the dashboard says live', but ten
> checks that place an order from outside the process."

## 8. Monitoring and performance - 45 s

Open `/health`.

> "`env: uat`, database ok, sixteen items. A GitHub probe hits this every thirty
> minutes from outside, so an outage is noticed without a user telling us."

> "The menu page costs 1.4 ms median and 1.6 ms at p95 locally, measured from the
> app's own header, not the client's clock - that distinction caught a wrong
> conclusion earlier in the project."

## 9. Honest close - 30 s

> "One thing is not finished: the SUS usability sessions - the instrument and the
> scorer exist, the eight participants have not been run, so we do not quote a
> score. The system itself is deployed, tested and measured."

Also state the storefront limit plainly if asked: storefront orders stay in
browser `localStorage`, while backend `/shop` orders are stored in the database
and shown in the admin dashboard.

Say this plainly. Claiming a score you do not have is the fastest way to lose the
usability mark.

---

## Timings

| Section | Budget | Cumulative |
|---|---|---|
| 1 Framing | 0:40 | 0:40 |
| 2 Storefront | 0:45 | 1:25 |
| 3 Calories | 1:30 | 2:55 |
| 4 Recommendation | 1:30 | 4:25 |
| 5 Checkout and admin | 1:00 | 5:25 |
| 6 Mobile | 0:30 | 5:55 |
| 7 Tests + smoke | 1:30 | 7:25 |
| 8 Monitoring | 0:45 | 8:10 |
| 9 Close | 0:30 | 8:40 |

If time is short, cut section 6 and section 8; never cut sections 3, 4 or 7.

## If something breaks

| Symptom | Do this |
|---|---|
| UAT asleep / slow first load | keep talking about the architecture for 15 s, refresh once |
| Banner shows only the photo (no 3D) | say "no WebGL on this machine, the photo is the fallback by design" - it is not a failure |
| A test fails | do not debug live; say the suite is green in CI, show the Actions run |
| Network down | `./run.sh`, then demo locally and say the URL is identical |
| Orders look empty | free-plan disk was rebuilt on deploy; place an order live, which is better anyway |
| Admin opens old styling after deploy | hard-refresh with Ctrl+F5 to reload the new templates/CSS |

## Questions to expect

- **"Is the recommendation machine learning?"** No, and deliberately: co-occurrence
  + tag overlap on twelve orders: explainable, no training, no cold-start hole. ML
  is future work, and it needs an offline evaluation first.
- **"Why not React?"** One process, no build step, everything reproducible by the
  assessor; the client-side alternative doubles the surface for no requirement it
  satisfies.
- **"Is it secure?"** Passwords are PBKDF2 hashes, the signed cookie cannot be
  forged, totals are server-side, the admin screen checks the role, and the secret
  comes from the environment.
- **"Where are storefront orders stored?"** Cart, favourites and storefront orders
  use browser `localStorage`; payment screenshots are uploaded to the server;
  backend `/shop` orders are stored in SQLite/PostgreSQL and appear in the admin
  dashboard.
- **"What happens with 100 dishes and 10 000 orders?"** The deployed app uses
  Supabase PostgreSQL, but the co-occurrence query still needs an index review at
  that size; that is stated as future work, not claimed as already solved.
