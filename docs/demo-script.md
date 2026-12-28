# Demo script - 8 minutes, live on UAT

Target: <https://smart-food-ordering-uat.onrender.com>. Two presenters is easier
than one: one drives, one talks. Rehearse twice with a timer; the numbers below
are the marks to hit.

**Before you start (5 minutes earlier).**

1. Open the URL in a normal Chrome window (not incognito) and let the free instance
   wake - it sleeps when idle and the first request can take ~20 s.
2. Leave the tab on the menu page, already scrolled to the top.
3. Have a second tab on `/health` and a third on the GitHub Actions page.
4. Terminal open in the repo, `.venv` active, ready to run the smoke test.
5. Phone or a narrow window ready for the mobile shot (§6).
6. If the room's network fails, switch to `./run.sh` locally - the demo is identical
   except the URL.

---

## 1. Framing - 40 s

> "Group 06, Smart Food Ordering System. The course sheet fixes two features:
> personalised recommendation and a calorie counter. Everything you will see runs
> on the URL on screen - it is deployed, not a local server."

Do not read the slide. Say what it is and move.

## 2. The menu - 45 s

Open `<UAT_URL>/menu` (the `/` page is the static storefront; the ordering app
lives at `/menu`): point at **Today's menu**, the dish photos, the coloured
category chips.

> "Sixteen Cambodian dishes, five categories, each with a photo and a calorie value
> on the card. The banner is a 3D model of a dish next to its real photo - it is
> decoration, and it works without it."

Click **Drinks**, then back to **All**. Type `spicy` in search, **Search**, then
clear it. Point at the **Filters** rail: sort by fastest, distance or rating, and
the cuisine chips.

**Expected:** Drinks shows three drinks; `spicy` returns Beef Skewers and Papaya
Salad (tag match, not just name).

## 3. Calorie counter - 90 s (this is graded feature #2)

Log in first: open **Log in**, type a username or email and a password (a new
one creates the account at once, with no code), or log in as the seeded admin
`admin` / `admin123`. To change a password, use **Set a password** (`/reset`).
Then open **Fish Amok** → **Add to cart** → **Cart**.

> "Every item carries its calories, and the cart totals them for the whole order."

Change the daily target to `1500` → **Update** (or the button label on screen).

> "450 kcal in this order, 1050 kcal left of a 1500 kcal target. If the order goes
> over, it says how far over - no warning colour, just the number."

Change quantity of Fish Amok to `4`, then back to `1`.

**Expected:** totals recompute on the server; the counter switches to the "over"
wording at 4 × 450 = 1800 kcal.

## 4. Recommendation - 90 s (this is graded feature #1)

With Fish Amok in the cart, look at the **Goes well with** strip on the item page
and the recommendation strip after the cart.

> "Three signals, in order: what other customers ordered in the same order as your
> cart - the Amazon 'customers also bought' idea; items that share tags with what
> you ordered before; and popularity when we know nothing yet. Every suggestion
> states which one it used, because a recommendation you cannot explain is not
> gradeable."

Read one badge aloud: *"ordered with your cart"*.

Then open **Papaya Salad** (a cold dish) and point at a different badge -
*"from your history"* or *"popular right now"* - as the fallback case.

## 5. Checkout and the record - 60 s

Cart → **Place order**, then on the payment page point at the demo QR code and
the **Pay now** button (both open a sample video, not a real payment) and press
**Continue and place order** (the account supplies the name and phone).

> "The cart is emptied and the order is confirmed with its lines, total and
> calories. The price was recomputed from the database at checkout - the session
> only stores item ids and quantities, so a tampered cart cannot change what you
> pay."

Point at **Total $5.00 · 450 kcal**, then **Orders** (the order in this account's
history, status **Order placed**) and, after logging in as the admin account,
**Admin** (the same order in the staff view). Set the status to **Delivering**
there and show it on the order page; the delivery account marks it **Arrived**, or
the admin sets **Arrived** directly.

> "The admin screen is limited to the admin role; a customer gets 403, and a guest
> is sent to the login page. Passwords are PBKDF2 hashes, never plain text."

## 6. Mobile - 30 s

Resize to a phone width, or show the phone.

> "One column below 560 px, the calorie badge stays on the item line, no hamburger."

## 7. The engineering behind it - 90 s

Switch to the terminal:

```bash
python -m pytest -o addopts="" --cov=app
```

**Expected:** `163 passed`, coverage `95%`, in under 30 seconds.

> "One hundred and sixty-three tests, 95% coverage, and CI fails the build below 80%. The whole flow is
> traceable: every requirement is in the traceability matrix with the test that
> covers it."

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

Say this plainly. Claiming a score you do not have is the fastest way to lose the
usability mark.

---

## Timings

| Section | Budget | Cumulative |
|---|---|---|
| 1 Framing | 0:40 | 0:40 |
| 2 Menu | 0:45 | 1:25 |
| 3 Calories | 1:30 | 2:55 |
| 4 Recommendation | 1:30 | 4:25 |
| 5 Checkout | 1:00 | 5:25 |
| 6 Mobile | 0:30 | 5:55 |
| 7 Tests + smoke | 1:30 | 7:25 |
| 8 Monitoring | 0:45 | 8:10 |
| 9 Close | 0:30 | 8:40 |

If time is short, cut §6 and §8; never cut §3, §4 or §7.

## If something breaks

| Symptom | Do this |
|---|---|
| UAT asleep / slow first load | keep talking about the architecture for 15 s, refresh once |
| Banner shows only the photo (no 3D) | say "no WebGL on this machine, the photo is the fallback by design" - it is not a failure |
| A test fails | do not debug live; say the suite is green in CI, show the Actions run |
| Network down | `./run.sh`, then demo locally and say the URL is identical |
| Orders look empty | free-plan disk was rebuilt on deploy; place an order live, which is better anyway |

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
- **"What happens with 100 dishes and 10 000 orders?"** The deployed app uses
  Supabase PostgreSQL, but the co-occurrence query still needs an index review at
  that size; that is stated as future work, not claimed as already solved.
