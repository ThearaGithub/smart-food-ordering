# Smart Food storefront

The public home page of the Smart Food Ordering System. It is a responsive,
dependency-free storefront: home feed, store menus, customisable dishes, cart,
checkout and orders, laid out for phones, tablets and desktops.

The FastAPI app serves this folder at `/` (`index.html`, with `/css`, `/js` and
`/assets` mounted from here). Start the app and open
<http://127.0.0.1:8000/#/home>. This is the only public website now: the old
`/menu` address redirects here, and the admin, owner and delivery dashboards
link back to the storefront home.

## What is here

| Area | Behaviour |
|---|---|
| Region picker | Cambodian regions, remembered in `localStorage` |
| Home feed | 3 banner cards, 20 circular category shortcuts, brand tiles, "Lunch Must-Haves" dish rail, Recommend / Brand / New Store / Free Delivery / New tabs (the last shows seeded and admin-added new dishes) |
| Search | matches stores, categories, tags and dish names, recent searches |
| Store page | cover, rating, distance, time, coupons, sticky category rail on desktop |
| Dish page | photo, USD + KHR, reviews, kcal per serving and for the quantity, quantity and option pricing |
| Customisation | required spec, spice, free toppings (radio groups with price deltas) |
| Cart | items, options, quantity, fees, calorie counter (daily goal 500-6000, presets 1500/2000/2500, meal tip); persisted in `localStorage`; USD and KHR |
| Checkout | required fields marked with red `*` (name, phone, address, payment screenshot); delivery time; payment methods with a demo QR; styled payment screenshot drop zone (JPG/PNG/WEBP, max 5 MB) with file name and preview, saved by the server and attached to the order; voucher; promo codes `SAVE5` / `FREESHIP` |
| Orders | status (Preparing, Delivering, Arrived) and receipt, payment screenshot, total calories against the goal at checkout, reorder |
| Account | username/email + password login through the backend `/api/login`; recognizes admin, owner and delivery roles and links to their dashboards; orders and favourites stay in this browser |
| Look and feel | light theme by default, dark mode switch (saved; only a saved dark choice enables dark), Home and Back-to-top buttons bottom right, light CSS motion that respects `prefers-reduced-motion` |
| Layout | desktop 4-column offers, 10-column categories, 5-column dish rail, 3-column store grid, 2-column menu; tablet 2-column; mobile bottom tab bar |

## Design

- brand red `#fc2040`, page `#f6f7fa`, text `#333`, Arial
- two-row header: location and language on top, pill search with a red Search
  button, favourites and cart below
- horizontal category shortcuts, brand tiles, "Lunch Must-Haves" dish rail
- black "Recommend" tab with a red underline, Categories / Picked for you /
  Find more bar
- compact store rows (square thumb, name, red star rating, tags, delivery fee)
- store page with a full-bleed cover, overlapping white info card, coupon strip,
  dense dish rows and red Customise / add buttons
- three-tab bottom bar (Home, Order, Mine) on phones
- light palette by default; dark palette through `[data-theme="dark"]`; the
  moon/sun button in the top bar flips it and stores the choice

Screenshots are in `docs/` (`home-desktop.png`, `store-desktop.png` and
`checkout-desktop.png`).

## Structure

```text
storefront/
  index.html          app shell, inline SVG icon sprite
  css/styles.css      design system and all breakpoints
  js/data.js          fallback stores, dishes, options, offers, reviews
  js/app.js           hash router, state, cart, checkout, views, catalogue fetch
  assets/img/         product images
  assets/img/feed/    offer tiles, category icons, brand logos, dish and store photos
  docs/               screenshots
```

No framework, no build step, no npm install. State is one object in
`localStorage` under `smart-food-storefront-v1`.

## Notes and limits

- **Demo only, partial backend.** There is no real payment; the checkout QR code
  is an image only (the old Pay now video link was removed). Login calls the
  backend `POST /api/login` (demo accounts: `admin` / `admin123`, `owner` /
  `owner123`, `delivery` / `delivery123`), and the required payment screenshot is
  uploaded to `POST /api/payment-screenshots`. Cart, favourites, profile and
  placed orders stay in this browser's `localStorage`, so they are not yet shown
  in the admin dashboard; the storefront catalogue itself is in the database and
  admins manage its dishes from `/admin`. Branding is Smart Food only, with the
  logo in `assets/img/logo.png`.
- **Catalogue.** The app seeds 14 stores and 80 dishes from
  `app/storefront_catalogue.json` into the database on first start, and the
  storefront loads them from `GET /api/storefront/catalogue` (the arrays in
  `js/data.js` remain a static fallback). The 20 category shortcuts run a search;
  any category without a seeded dish shows the normal empty state. Three seeded
  dishes start in the New tab, right of Free Delivery, and any storefront dish an
  admin marks New appears there too. Store reviews are the same demo reviews for
  every store.
- **Assets.** Photos in `assets/img/feed/` are demo images for this learning
  project; all trademarks belong to their owners.
- **Prices** are demo values stored as integer cents; KHR is displayed at the
  fixed rate 1 USD = 4075 KHR.
- **Order status** is simulated from the time since the order was placed
  (0-2 min Preparing, 2-10 min Delivering, then Arrived) because there is no
  kitchen or rider backend. Server-side orders live in the backend app at `/staff/shop`
  and appear in `/admin`.
