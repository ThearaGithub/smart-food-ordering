# Appendices

## Appendix A - Requirements summary

Functional requirements, all implemented and traced in `docs/rtm.md`:

| ID | Requirement | MoSCoW |
|---|---|---|
| FR-01 | Browse the menu by category with price and calories | Must |
| FR-02 | Search by name or tag, filter by category | Must |
| FR-03 | Item detail page | Must |
| FR-04 | Add to cart, repeat adds accumulate | Must |
| FR-05 | Change quantity, remove a line | Must |
| FR-06 | Cart shows running money and calorie totals | Must |
| FR-07 | Calories shown on menu, item page and cart line | Must |
| FR-08 | Order-wide calorie total | Must |
| FR-09 | Daily calorie target with remaining/over | Must |
| FR-10 | Recommend items co-ordered with the cart | Must |
| FR-11 | Recommend by tag overlap with history | Should |
| FR-12 | Recommendations on the item page | Should |
| FR-13 | Popularity fallback, never empty | Should |
| FR-14 | Checkout: persist order, empty cart, confirm | Must |
| FR-15 | Order history for the signed-in account | Must |
| FR-16 | Totals recomputed from the database at checkout | Must |
| FR-17 | Unavailable item refused | Should |
| FR-18 | Admin: recent orders, hide/show items | Could |
| FR-19 | Each recommendation states its reason | Should |
| FR-20 | Accounts: sign up, log in, log out; gate protected pages | Must |
| FR-21 | Admin screen limited to the admin role | Must |
| FR-22 | Sort menu by delivery, distance or rating | Should |
| FR-23 | Rating, delivery and distance on menu cards | Could |
| FR-24 | Choose a payment method on a payment page before placing the order | Must |
| FR-25 | Styled error pages for 400, 403, 404 and 409 | Should |
| FR-26 | Top bar location menu with device location and map picker | Should |
| FR-27 | Heart button on each dish and favorites page | Should |
| FR-28 | Demo amount sold under each dish name | Could |
| FR-29 | Scrollable restaurant bar between banner and dishes | Could |
| FR-30 | Set or reset a password with no verification | Should |
| FR-31 | Save favorites per account; guest favorites move on login | Should |
| FR-32 | Order again from a past order, skipping unavailable items | Should |
| FR-33 | Collect and store delivery phone and address at checkout | Should |
| FR-34 | Order privacy, CSRF tokens, rate limits and password login lockout | Must |
| FR-35 | Demo promo code (SAVE5, FREESHIP) at checkout and discount on the order | Should |
| FR-36 | Admin sets an order status and the customer sees the progress steps | Should |
| FR-37 | Fixed phone cart bar with item count and total | Should |
| FR-38 | One review per customer and dish, with an average dish rating | Should |
| FR-39 | Calorie goal presets and a meal tip in the cart | Could |
| FR-40 | Recommended for you row with reasons on the home page | Should |
| FR-41 | Restaurant owner page: own dishes, hide/show, own orders, preparing or delivering | Should |
| FR-42 | Delivery page: delivering orders and Mark arrived | Should |
| FR-43 | Owner edits the restaurant profile shown on the menu strip | Should |
| FR-44 | Owner adds a dish to its own restaurant | Should |
| FR-45 | Owner edits a dish of its own restaurant; other restaurants get 404 | Should |

Non-functional requirements: ten, in `docs/requirements-nfr.md` (storefront home
under 200 ms at p95; 80% coverage gate; phone layout; SUS >= 85; 3NF; one-command
start; no secret in the repository; exact money and calories; alert on failure;
one codebase for three stages).

## Appendix B - HTTP surface

27 application routes, plus four static mounts (`/static`, `/assets`, `/css`, `/js`)
and FastAPI's documentation routes. The old server-rendered ordering pages
(`/menu`, `/shop`, `/items/{id}`, `/cart`, `/favorites`, `/payment`, `/orders`,
`/login`, `/reset` and the `/staff/*` ordering flow) were removed and return 404.

| Method and path | Purpose |
|---|---|
| `GET /` | public storefront served from `app/storefront/` |
| `GET /api/storefront/catalogue` | seeded storefront catalogue (14 stores, 80 dishes) |
| `GET /api/storefront/recommendations` | up to six recommended storefront dishes for the cart, each with its reason |
| `POST /api/storefront/orders` | save a storefront checkout as a database order; prices lines and options from the database |
| `POST /api/login` | storefront JSON login; returns the account role and starts the session |
| `POST /api/payment-screenshots` | upload the required checkout payment screenshot (JPG/PNG/WEBP, max 5 MB) |
| `POST /logout` | log out (dashboard form, CSRF) |
| `GET /admin` | KPIs, charts, recent orders, menu management and review moderation |
| `POST /admin/orders/{order_id}/status` | set an order status |
| `POST /admin/items/{item_id}/availability` | hide or show a dish |
| `GET /admin/items/new` | add-dish form for a shop or storefront dish |
| `POST /admin/items/new` | create a dish; storefront dishes can be marked New |
| `GET /admin/items/{item_id}/edit` | edit-dish form |
| `POST /admin/items/{item_id}/edit` | save dish changes |
| `POST /admin/items/{item_id}/delete` | delete a dish; with order history it is hidden instead |
| `POST /admin/reviews/{review_id}/delete` | remove a review and refresh the dish rating |
| `GET /owner` | restaurant owner page: own dishes, orders and profile |
| `POST /owner/profile` | edit the owner's restaurant profile |
| `GET /owner/items/new` | new dish form |
| `POST /owner/items/new` | add a dish to the owner's restaurant |
| `GET /owner/items/{item_id}/edit` | edit form for an own dish |
| `POST /owner/items/{item_id}/edit` | save changes to an own dish |
| `POST /owner/items/{item_id}/availability` | hide or show an own dish |
| `POST /owner/orders/{order_id}/status` | move an own order to preparing or delivering |
| `GET /delivery` | delivery page: delivering orders |
| `POST /delivery/orders/{order_id}/arrived` | mark an order arrived |
| `GET /health` | status, env, database, item count |

## Appendix C - Artefact index

| Artefact | Path |
|---|---|
| Requirements (FR) | `docs/requirements-fr.md`, `docs/requirements.md` |
| Requirements (NFR) | `docs/requirements-nfr.md` |
| Traceability matrix | `docs/rtm.md` |
| ERD and normalisation | `docs/erd.md` |
| Architecture and failure paths | `docs/architecture.md` |
| Roles and responsibilities | `docs/team-roles.md` |
| Performance measurement | `docs/performance.md` |
| Environments | `docs/environments.md` |
| Usability instrument | `docs/usability/` |
| Presentation scripts | `docs/presentation_scripts.md` |
| Slides | `docs/slides/Group06_Smart_Food_Ordering.pptx` |
| Technology logos | `docs/logos/` |
| Technology stack figure | `docs/report/figures/tech-stack.png` |
| Dish photo credits | `app/static/img/dishes/CREDITS.md` |
