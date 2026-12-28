# WOWNOW rebuild

A responsive, dependency-free rebuild of the WOWNOW food-delivery app at
`https://fd.wownow.net/app/home`. The original is a mobile web app pinned to a
phone-sized frame; this version is rebuilt for **phones, tablets and desktops**.

This folder is the home page of the Smart Food Ordering app. Start the FastAPI
app and open <http://127.0.0.1:8000/>: `GET /` returns `index.html`, and
`/assets`, `/css` and `/js` are mounted from this folder. The header and footer
link to the real ordering app at `/menu`.

The storefront is a static demo (state in `localStorage`, no server calls). The
graded app (accounts, cart, orders, admin) is the Smart Food app at `/menu`.

The live app stays pinned to a 500 px phone frame even on a desktop screen, which
is why this rebuild lays the same content out for desktop:

![Live home feed inside a phone frame on a 1440 px desktop](docs/live-home-phone-frame.png)

## What is rebuilt

| Area | Original | This rebuild |
|---|---|---|
| Region picker | 7 Cambodian regions, remembered | Yes, bottom sheet, remembered in `localStorage` |
| Home feed | 4 offer tiles, 20 circular categories, brand tiles, "Lunch Must-Haves" dish rail, Recommend / Brand / New Store / Free Delivery | Yes: 4 real offer tiles, 20 real category icons, real brand logos, the live rail with 15 real dishes, filterable store list |
| Home feed data | offer tiles, 20 categories, 46 brand tiles, rail, 10+ stores near Saint 310 | Offer tiles, all 20 categories, 6 brands and the rail are copied from the live feed; 8 stores with menus form the demo catalogue |
| Search | dish and store search | Yes, matches stores, categories, tags and dish names, recent searches |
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

On desktop the same components stretch into a 4-column offer row, a 10-column
category grid, a 6-column brand row, a 5-column dish rail, a 3-column store
grid, a sticky store category rail, a two-column menu and a two-column dish
page. Screenshots are in `docs/`.

## Structure

```text
wownow-rebuild/
  index.html          app shell, inline SVG icon sprite
  css/styles.css      design system and all breakpoints
  js/data.js          stores, dishes, options, banners, reviews
  js/app.js           hash router, state, cart, checkout, views
  assets/img/         product and banner images
  assets/img/wow/     real WOWNOW offer, category, brand, dish and store images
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
- **Demo catalogue.** Eight stores have menus. The 20 category shortcuts run a
  search, and six of them (Vietnamese Food, Japan Food, World food, Hot Pot,
  Fruit, Flower & Gift) find no store in the demo yet, so they show the normal
  empty state. Store reviews are the same demo reviews for every store.
- **Assets.** Offer, category, brand, dish and store images were copied from the
  public WOWNOW CDN into `assets/img/wow/` for a learning rebuild, and the earlier
  product photos stay in `assets/img/`. All trademarks belong to their owners;
  this project is not affiliated with WOWNOW.
- **Prices** are demo values stored as integer cents; KHR is displayed at the
  fixed rate 1 USD = 4075 KHR, matching the live app.
- **Order status** is simulated from the time since the order was placed
  (0-2 min preparing, 2-10 min on the way, then delivered) because there is no
  kitchen or rider backend.
