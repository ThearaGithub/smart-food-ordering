# WOWNOW rebuild

A responsive, dependency-free rebuild of the WOWNOW food-delivery app at
`https://fd.wownow.net/app/home`. The original is a mobile web app pinned to a
phone-sized frame; this version is rebuilt for **phones, tablets and desktops**.

Open `index.html` through a local server (browsers block `file://` fetches for
some APIs) or double-click `run.bat`.

```bat
run.bat
```

Then open <http://127.0.0.1:8099/>.

## What is rebuilt

| Area | Original | This rebuild |
|---|---|---|
| Region picker | 7 Cambodian regions, remembered | Yes, bottom sheet, remembered in `localStorage` |
| Home feed | banner strip, circular categories, brand tiles, Recommend / Brand / New Store / Free Delivery | Yes, swipeable banner strip, horizontal categories, filterable store list |
| Search | dish and store search | Yes, matches stores, tags and dish names, recent searches |
| Store page | cover, rating, distance, time, coupons, category rail | Yes, overlay info card, sticky rail on desktop, chips on mobile |
| Dish page | photo, USD + KHR, sold count, reviews | Yes, plus quantity and option pricing |
| Customisation | required spec, spice, free toppings | Yes, radio groups with price deltas |
| Cart | items, options, quantity, fees | Yes, persisted in `localStorage`, USD and KHR |
| Checkout | address, delivery time, payment, voucher | Yes, with validation and promo codes `WOW5` / `FREESHIP` |
| Orders | live status and receipt | Yes, status advances with elapsed time, reorder |
| Account | SMS login, password rules, profile | Demo login only (any name and phone); orders and favourites are per browser |
| Responsive | fixed mobile frame | Desktop 3-column store grid and 2-column menu, tablet 2-column, mobile bottom tab bar |

## Design fidelity

The layout follows the live app rather than a generic food-delivery template.
Values were measured from `fd.wownow.net` at a 390 px viewport:

- brand red `#fc2040`, page `#f6f7fa`, text `#333`, Arial
- two-row header: location + language on top, pill search with a red Search
  button, favourites and cart below
- horizontal banner strip, circular category shortcuts, five brand tiles per row
- black "Recommend" tab with a red underline, secondary
  Categories / Picked for you / Find more bar
- compact store rows (square thumb, name, red star rating, tags, delivery fee)
- store page with a full-bleed cover, overlapping white info card, coupon strip,
  dense dish rows and red Customize / add buttons
- three-tab bottom bar (Home, Order, Mine) and the dismissible $5 delivery bubble

On desktop the same components stretch into a 3-column store grid, a sticky
store category rail, a two-column menu and a two-column dish page. Screenshots
are in `docs/`.

## Structure

```text
wownow-rebuild/
  index.html          app shell, inline SVG icon sprite
  css/styles.css      design system and all breakpoints
  js/data.js          stores, dishes, options, banners, reviews
  js/app.js           hash router, state, cart, checkout, views
  assets/img/         product and banner images
  run.bat             one-command local server
```

No framework, no build step, no npm install. State is a single object in
`localStorage` under `wownow-rebuild-v1`.

## Responsive behaviour

- **>= 1025 px** - three-column store grid, sticky store category rail, sticky
  order summary, two-column dish page.
- **821-1024 px** - two-column store grid, reduced hero.
- **<= 820 px** - single-column layouts, bottom tab bar, sticky add-to-cart bar.
- **<= 560 px** - compact header, 3-column category shortcuts, stacked checkout.

Tested in Chrome at 390x844, 768x1024 and 1440x1000.

## Notes and limits

- **Demo only.** There is no server, no real SMS login and no payment. The login
  form accepts any phone number and password; do not enter real credentials.
- **Assets.** Product, brand and banner images were copied from the public
  WOWNOW CDN and bundled in `assets/img/` for a learning rebuild. All trademarks
  belong to their owners; this project is not affiliated with WOWNOW.
- **Prices** are demo values stored as integer cents; KHR is displayed at the
  fixed rate 1 USD = 4075 KHR, matching the live app.
- **Order status** is simulated from the time since the order was placed
  (0-2 min preparing, 2-10 min on the way, then delivered) because there is no
  kitchen or rider backend.
