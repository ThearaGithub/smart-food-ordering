# Requirements - Smart Food Ordering System

Group 06, Project Practicum I. Two features are fixed by the course sheet and
drives everything else: **personalised recommendation** (FR-10 … FR-13) and a
**food calorie counter** (FR-07 … FR-09).

## Functional requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| FR-01 | A customer can browse the menu, grouped by category, with name, description, price and calories. | Must |
| FR-02 | A customer can search the menu by dish name or tag and filter by category. | Must |
| FR-03 | A customer can open an item's detail page. | Must |
| FR-04 | A customer can add an item to the cart, and quantities accumulate for repeated adds. | Must |
| FR-05 | A customer can change the quantity of a cart line, or remove it. | Must |
| FR-06 | The cart shows the running total in money and in calories. | Must |
| FR-07 | Every item displays its calorie value on the menu, the item page and the cart line. | Must |
| FR-08 | The cart totals the calories of the whole order. | Must |
| FR-09 | A customer can set a daily calorie target; the cart shows how much is left or how far the order goes over. | Must |
| FR-10 | The app recommends items that other customers ordered in the same order as the current cart ("ordered with your cart"). | Must |
| FR-11 | The app recommends items that share tags with what the customer ordered before ("from your history"). | Should |
| FR-12 | Recommendations also appear on the item page. | Should |
| FR-13 | With no cart and no history the app recommends popular items, so the area is never empty. | Should |
| FR-14 | A customer can place an order; the cart is emptied and a confirmation shows the lines, total and calories. | Must |
| FR-15 | A signed-in customer can see the orders placed by that account. | Must |
| FR-16 | Totals are recomputed from the database at checkout, not trusted from the client. | Must |
| FR-17 | An unavailable item cannot be added to the cart or checked out. | Should |
| FR-18 | An admin can see recent orders and hide or show menu items. | Could |
| FR-19 | Recommendations state their reason in the UI. | Should |
| FR-20 | A visitor can log in and log out with a username or an email address and a password; there is no verification step, and a new username or email creates the account at once. Password login works the same for usernames and emails. Browsing stays public; cart, checkout, orders and admin require an account. | Must |
| FR-21 | The admin screen and availability changes are limited to the admin role; a customer gets 403. | Must |
| FR-22 | The menu can be sorted by relevance, fastest delivery, distance or top rating, keeping the current search and category. | Should |
| FR-23 | Menu cards show the rating, delivery estimate and distance for each dish. | Could |
| FR-24 | The checkout page lets the customer pick a payment method; the order stores it and shows it. The page also shows a demo QR image (no external video link or Pay now button) and Continue places the order. The public storefront checkout marks required fields with a red `*` and requires a payment screenshot upload (JPG/PNG/WEBP, max 5 MB) stored by the server and attached to the order. | Must |
| FR-25 | Not-found, access-denied and order-conflict errors show a styled page inside the app layout, not raw JSON. | Should |
| FR-26 | The top bar location is clickable: "Use your location" reads the device position, "Select your location" opens a map to pick a place, and the chosen place name shows in the top bar. | Should |
| FR-27 | Each dish has a heart button near Add; a tap fills the heart, saves the dish to favorites, and the top bar heart shows the count and opens the favorites page. | Should |
| FR-28 | Each dish shows an amount sold under its name, rounded down to tens with a plus (for example "130+"). The number is demo data, fixed per dish. | Could |
| FR-29 | The menu page shows a restaurant bar between the banner and the dishes. The bar scrolls from left to right. The restaurants are demo data. | Could |
| FR-30 | A visitor can set a password (new account) or replace a forgotten password with a username or email and a new password, with no verification step. An existing account gets the new password; a new username or email creates an account. | Should |
| FR-31 | A signed-in customer's favorites are saved in the database and follow the account across browsers; guest favorites move to the account on login. | Should |
| FR-32 | A customer can put the lines of a past order back into the cart ("Order again"); unavailable items are skipped. | Should |
| FR-33 | Checkout asks for a delivery phone number and address, stores them with the order and shows them on the order page. | Should |
| FR-34 | Order pages are visible only to the owning account or the admin; POST forms carry a CSRF token; failed password logins are rate limited. | Must |
| FR-35 | The checkout page has a promo code field. A valid demo code (SAVE5 or FREESHIP) lowers the order total, and the discount shows in the summary and on the order page. | Should |
| FR-36 | The admin can set an order status: Order placed, Preparing, Delivering or Arrived. The order page shows the progress steps, and the customer sees the status. | Should |
| FR-37 | When the cart has items, a fixed cart bar on phone screens shows the item count and the total, and opens the cart. | Should |
| FR-38 | A signed-in customer can give a dish one review with 1 to 5 stars and an optional comment. The dish rating becomes the average of its reviews, and reviewer names are masked. | Should |
| FR-39 | The cart offers three calorie goal presets (Light 1500, Normal 2000, High 2500) and shows one meal tip under the calorie counter. | Could |
| FR-40 | A signed-in customer sees a Recommended for you row on the menu home page, with the reason for each suggestion. The row hides when a search or category filter is on. | Should |
| FR-41 | A restaurant owner account sees only its own restaurant: its dishes, a hide/show control for those dishes, and the orders that contain them. The owner can set the order status to Preparing or Delivering. Other accounts get 403, and other restaurants' dishes and orders get 404. | Should |
| FR-42 | A delivery account sees the orders with status Delivering, with the customer, address, phone and lines. The delivery account marks one Arrived, which moves the status to Arrived. A customer or owner gets 403, and an order that is not being delivered cannot be marked Arrived. | Should |
| FR-43 | A restaurant owner can edit the restaurant profile: name, cuisine, profile photo, delivery time and distance. The change shows on the menu strip, and the owner's other pages use the new values. Other accounts get 403. | Should |
| FR-44 | A restaurant owner can add a dish for sale to its own restaurant with name, category, description, price, calories, tags, photo, delivery time and distance. The new dish appears on the menu, and bad input is rejected with a message. | Should |
| FR-45 | A restaurant owner can edit the details of a dish that belongs to its own restaurant. Another restaurant's dish gets 404, and other accounts get 403. | Should |

## Non-functional requirements

| ID | Requirement | Target |
|---|---|---|
| NFR-01 | Pages respond quickly on a demo laptop | menu page under 200 ms with the seeded menu |
| NFR-02 | The test suite runs on every push and the build fails below 80% coverage | GitHub Actions, `--cov-fail-under=80` |
| NFR-03 | Usable on a phone | responsive layout, single column below 560 px |
| NFR-04 | Usable without training | one obvious path: menu → cart → place order |
| NFR-05 | Data is normalised | 1NF … 3NF, see `erd.md` |
| NFR-06 | Money and calories are never floating point | integers: cents and kcal |
| NFR-07 | No secret in the repository | `SECRET_KEY` from the environment, `.env` ignored |
| NFR-08 | The app starts with one command and no manual database setup | `uvicorn app.main:app`, schema and seed created on startup |
| NFR-09 | A failing deployment is noticed without a user reporting it | `GET /health` plus `scripts/monitor.py`, every 30 min in CI, webhook alert |
| NFR-10 | Dev, UAT and Prod run the same code with different settings | `FOOD_ENV` selects database, secret and cookie policy in `app/config.py` |

## Out of scope for this version

Real online payments (the customer picks a method from a fixed list and it is
stored with the order; the QR code is shown as an image only and no money moves),
real delivery tracking (the admin, the owner or the delivery
account changes the order status by hand, FR-36, FR-41 and FR-42), and any
verification step such as an SMS code or an email confirmation (FR-30 sets a
password with no verification). Accounts, login and the admin, owner and delivery
roles are in scope as FR-20, FR-21 and FR-41 to FR-45.

## Decisions

- **FastAPI with Jinja staff dashboards and a plain JavaScript storefront, over PostgreSQL (Supabase), with SQLite for local development and tests.**
  One language, one process, no build step for the grader to reproduce. The
  deployed app stores data in Supabase PostgreSQL through the `DATABASE_URL`
  setting; when it is unset (local demo and `pytest`) the same SQL runs on a local
  SQLite file. No ORM, and the schema stays small enough to show in the report.
- **Thin accounts, not a full identity system.** A `users` table with PBKDF2
  hashes and four roles (`customer`, `admin`, `owner`, `delivery`) covers FR-20,
  FR-21 and FR-41 to FR-45. The owner and delivery demo accounts are seeded like the
  admin account (`owner` / `owner123`, `delivery` / `delivery123`), and the owner
  is linked to the demo restaurant Khmer Kitchen, whose profile and dishes the
  owner can edit and add to. Restaurant ownership is a
  `restaurants` table with `items.restaurant_id`; an order belongs to a restaurant
  when it contains one of that restaurant's dishes. The account identifier is a
  username or an email address, stored in lower-case; a phone number can still be
  used as a username. There is no SMS or email verification: a new identifier
  creates the account at `POST /api/login`. There is no password reset page any
  more. The signed cookie carries the staff session; storefront cart, favorites
  and profile stay in the browser.
- **Demo discount and demo reviews.** The storefront applies its demo code
  (`SAVE5`); the server clamps the discount to the subtotal and stores it with the
  order. The old customer review form was removed; the admin dashboard still
  moderates stored reviews and the dish rating is an integer tenth.
- **Recommendation without a model.** Co-occurrence over the order history plus
  tag overlap is explainable, needs no training data and can be demonstrated
  live; a learned ranker is future work.
