# Smart Food storefront

The public home page of the Smart Food Ordering System. It is a responsive,
dependency-free storefront: home feed, store menus, customisable dishes, cart,
checkout and orders, laid out for phones, tablets and desktops.

The FastAPI app serves this folder at `/` (`index.html`, with `/css`, `/js` and
`/assets` mounted from here). Start the app and open <http://127.0.0.1:8000/>.
The header and footer link to the ordering app at `/menu` (accounts, orders,
admin, recommendation).

## What is here

| Area | Behaviour |
|---|---|
| Region picker | Cambodian regions, remembered in `localStorage` |
| Home feed | 3 banner cards, 20 circular category shortcuts, brand tiles, "Lunch Must-Haves" dish rail, Recommend / Brand / New Store / Free Delivery tabs |
| Search | matches stores, categories, tags and dish names, recent searches |
| Store page | cover, rating, distance, time, coupons, sticky category rail on desktop |
| Dish page | photo, USD + KHR, reviews, kcal per serving and for the quantity, quantity and option pricing |
| Customisation | required spec, spice, free toppings (radio groups with price deltas) |
| Cart | items, options, quantity, fees, calorie counter (daily goal 500-6000, presets 1500/2000/2500, meal tip); persisted in `localStorage`; USD and KHR |
| Checkout | address, delivery time, payment panel with a demo QR and a Pay now button (both open a sample video, not a payment) and a Continue button that places the order; voucher; promo codes `SAVE5` / `FREESHIP` |
| Orders | status (Preparing, Delivering, Arrived) and receipt, total calories against the goal at checkout, reorder |
| Account | demo login (any name and phone); orders and favourites stay in this browser |
| Look and feel | dark mode switch (saved, follows the system by default), Home and Back-to-top buttons bottom right, light CSS motion that respects `prefers-reduced-motion` |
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
- dark palette through `[data-theme="dark"]`; the moon/sun button in the top bar
  flips it and stores the choice

Screenshots are in `docs/` (desktop home and store page).

## Structure

```text
storefront/
  index.html          app shell, inline SVG icon sprite
  css/styles.css      design system and all breakpoints
  js/data.js          stores, dishes, options, offers, reviews
  js/app.js           hash router, state, cart, checkout, views
  assets/img/         product images
  assets/img/feed/    offer tiles, category icons, brand logos, dish and store photos
  docs/               screenshots
```

No framework, no build step, no npm install. State is one object in
`localStorage` under `smart-food-storefront-v1`.

## Notes and limits

- **Demo only.** There is no server connected to this storefront and no real
  payment. The login form accepts any phone number and password, and the checkout
  QR code and Pay now button open a sample video; do not enter real credentials.
  Branding is Smart Food only, with the logo in `assets/img/logo.png`.
- **Demo catalogue.** Eight stores have menus. The 20 category shortcuts run a
  search, and six of them (Vietnamese Food, Japan Food, World food, Hot Pot,
  Fruit, Flower & Gift) find no store in the demo yet and show the normal empty
  state. Store reviews are the same demo reviews for every store.
- **Assets.** Photos in `assets/img/feed/` are demo images for this learning
  project; all trademarks belong to their owners.
- **Prices** are demo values stored as integer cents; KHR is displayed at the
  fixed rate 1 USD = 4075 KHR.
- **Order status** is simulated from the time since the order was placed
  (0-2 min Preparing, 2-10 min Delivering, then Arrived) because there is no
  kitchen or rider backend. Real orders live in the Smart Food app at `/menu`.
