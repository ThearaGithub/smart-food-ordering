# Requirements traceability matrix

Every functional requirement is traced to the code that implements it and to the
test that proves it, where a test exists. The old server-rendered ordering pages
were removed on 29 December 2026 because they duplicated the storefront; rows
that depended on them say so. Run `python -m pytest -o addopts="" --cov=app` to
check the automated part.

| ID | Requirement | Where it lives | Test / evidence | Status |
|---|---|---|---|---|
| FR-01 | Browse menu by category | `app/storefront/js/app.js` (home category shortcuts, store, search) | manual pass in report Ch. 4 | Done in storefront |
| FR-02 | Search and filter | `app/storefront/js/app.js`; `app/db.py::list_items` | manual pass | Done in storefront |
| FR-03 | Item detail page | `app/storefront/js/app.js` (`#/product`) | `test_admin_catalogue.py::test_storefront_catalogue_is_seeded_in_the_database` | Done in storefront |
| FR-04 | Add to cart, quantities accumulate | `app/storefront/js/app.js` (localStorage cart) | manual pass | Done in storefront |
| FR-05 | Change quantity, remove line | `app/storefront/js/app.js` (cart view) | manual pass | Done in storefront |
| FR-06 | Cart totals in money and calories | `app/storefront/js/app.js` | manual pass | Done in storefront |
| FR-07 | Calories shown per item | `app/storefront/js/app.js`; `app/storefront_catalogue.json` | manual pass | Done in storefront |
| FR-08 | Order calorie total | `app/storefront/js/app.js`; `app/db.py::create_storefront_order` | `test_storefront_api.py::test_storefront_order_is_saved_with_a_discount` | Done |
| FR-09 | Daily calorie target | `app/storefront/js/app.js` (500-6000 goal) | manual pass | Done in storefront |
| FR-10 | Suggest items ordered with the cart | `app/recommend.py::co_occurrence_scores`, `app/main.py::api_storefront_recommendations` | `test_recommend.py::test_co_occurrence_scores_from_seed_history`, `test_storefront_api.py::test_storefront_recommendations_return_storefront_dishes_with_reasons` | Done in storefront cart |
| FR-11 | Suggest from the customer's history | `app/recommend.py::history_scores` | `test_recommend.py::test_history_signal_uses_customer_orders`, `::test_customer_history_beats_popularity` | Done (signal tested; storefront cart calls it without a customer id) |
| FR-12 | Show recommendations beside the dish | moved from the old item page to the cart: `app/main.py::api_storefront_recommendations`, `app/storefront/js/app.js` (`#cartRecs`) | `test_storefront_api.py::test_storefront_recommendations_return_storefront_dishes_with_reasons` | Done in the cart |
| FR-13 | Popular fallback | `app/recommend.py::popularity_scores`, `app/main.py::api_storefront_recommendations` | `test_recommend.py::test_cold_start_falls_back_to_popularity`, `test_storefront_api.py::test_storefront_recommendations_return_storefront_dishes_with_reasons` | Done in storefront cart |
| FR-14 | Place order, confirmation | `app/main.py::api_storefront_order`, `app/db.py::create_storefront_order`, `app/storefront/js/app.js` (`#/order`) | `test_storefront_api.py::test_storefront_order_is_saved_with_a_discount`, `test_roles.py::place_order` | Done |
| FR-15 | Order history for the account | `app/storefront/js/app.js` (`#/orders`, localStorage) | manual pass | Done in storefront |
| FR-16 | Totals recomputed server-side | `app/db.py::create_storefront_order`, `::storefront_unit_cents` | `test_storefront_api.py::test_storefront_order_prices_the_chosen_option` | Done |
| FR-17 | Unavailable items are blocked | `app/db.py::create_storefront_order` raises `ValueError` | `test_storefront_api.py::test_storefront_order_rejects_bad_input_and_unavailable_items` | Done |
| FR-18 | Admin: orders and availability | `app/main.py::admin`, `::admin_availability`, `::admin_delete_review`, `app/db.py::admin_summary`, `templates/admin.html` | `test_admin_catalogue.py::test_admin_dashboard_has_charts_and_crud_controls`, `test_reviews.py::test_admin_dashboard_lists_stats_and_removes_a_review` | Done |
| FR-19 | Recommendations show a reason | `app/recommend.py::recommend`, `app/main.py::api_storefront_recommendations`, `app/storefront/js/app.js` (`#cartRecs`) | `test_recommend.py::test_recommendations_are_explained`, `test_storefront_api.py::test_storefront_recommendations_return_storefront_dishes_with_reasons` | Done in storefront cart |
| FR-20 | Login by username or email and password; log out; gate protected pages | `app/main.py::api_login`, `::logout`, `::require_login`, `app/accounts.py::clean_username` | `test_storefront_api.py::test_storefront_login_returns_the_admin_role_and_session`, `::test_storefront_login_rejects_a_wrong_password`, `::test_storefront_login_creates_an_unknown_customer_account`, `::test_logout_clears_the_dashboard_session`, `test_roles.py::test_customer_and_guest_cannot_open_staff_pages` | Done |
| FR-21 | Admin-only admin screen | `app/main.py::require_admin`, `::admin_availability` | `test_roles.py::test_owner_and_delivery_cannot_open_each_other_pages`, `test_admin_catalogue.py::test_admin_item_pages_require_admin_and_validate_input` | Done |
| FR-22 | Menu sorting by delivery, distance and rating | `app/storefront/js/app.js` sorting controls | manual pass | Done in storefront |
| FR-23 | Rating, delivery and distance on cards | `app/storefront/js/app.js`, `app/main.py::rating`, `::distance` | manual pass | Done in storefront |
| FR-24 | Payment method, demo QR, required-field stars, required payment screenshot | `app/storefront/js/app.js`, `app/main.py::upload_payment_screenshot`, `::api_storefront_order` | `test_storefront_api.py::test_upload_payment_screenshot_saves_and_serves_the_image`, `::test_upload_payment_screenshot_rejects_wrong_type_and_empty_or_large_file`, `::test_storefront_order_is_saved_with_a_discount` | Done |
| FR-25 | Styled error pages for 400, 403, 404, 409 | `app/main.py::http_error`, `templates/error.html` | `test_storefront_api.py::test_old_ordering_pages_are_gone`, `test_admin_catalogue.py` (404 checks) | Done |
| FR-26 | Top bar location menu with map picker | removed with the old ordering pages (`location.js` deleted) | - | Removed |
| FR-27 | Heart button on each dish and favorites page | `app/storefront/js/app.js` (`#/favorites`, localStorage) | manual pass | Done in storefront (device only) |
| FR-28 | Demo amount sold under each dish name | `app/storefront/js/app.js`; `sold` Jinja filter in `app/main.py` | manual pass | Done in storefront |
| FR-29 | Scrollable restaurant bar between banner and dishes | removed with the old menu page; the storefront has a store grid | - | Removed |
| FR-30 | Set or reset a password with no verification | removed with `login.html` and `reset.html` | - | Removed |
| FR-31 | Favorites saved per account | storefront favorites are local; `app/db.py` favorites helpers remain | - | Device only now |
| FR-32 | Order again from a past order | `app/storefront/js/app.js` (order view) | manual pass | Done in storefront |
| FR-33 | Delivery phone and address at checkout | `app/main.py::api_storefront_order`, `app/db.py::create_storefront_order`, `app/storefront/js/app.js` | `test_storefront_api.py::test_storefront_order_rejects_bad_input_and_unavailable_items`, `test_roles.py::test_delivery_lists_and_delivers_delivering_orders` | Done |
| FR-34 | Order privacy, CSRF tokens, rate limits | `app/main.py::check_csrf`, login throttle; orders are read only on role-checked dashboards | `test_roles.py::test_customer_and_guest_cannot_open_staff_pages`, `test_storefront_api.py::test_login_locks_after_five_wrong_tries` | Done |
| FR-35 | Promo code at checkout | `app/storefront/js/app.js` (`SAVE5`, `FREESHIP`), clamped in `app/db.py::create_storefront_order` | `test_storefront_api.py::test_storefront_order_is_saved_with_a_discount` | Done |
| FR-36 | Order status set by the admin (placed, preparing, delivering, arrived) | `app/main.py::admin_order_status`, `app/db.py::ORDER_STATUSES`, `::set_order_status`, `templates/admin.html` | `test_roles.py::test_owner_changes_status_of_an_order_with_own_dish`, `test_admin_catalogue.py::test_admin_dashboard_has_charts_and_crud_controls` | Done |
| FR-37 | Sticky phone cart bar | removed with the old cart page; the storefront cart is a hash route | - | Removed |
| FR-38 | Dish reviews and average rating | admin moderation: `app/main.py::admin_delete_review`, `app/db.py::save_review`, `::refresh_item_rating`, `templates/admin.html`; the customer review form was removed | `test_reviews.py::test_admin_dashboard_lists_stats_and_removes_a_review` | Moderation only |
| FR-39 | Calorie presets and meal tip | `app/storefront/js/app.js` (presets 1500 / 2000 / 2500) | manual pass | Done in storefront |
| FR-40 | Recommended for you on the home page | removed with the old menu page | - | Not shown now |
| FR-41 | Restaurant owner role and page (Preparing or Delivering) | `app/main.py::require_role`, `::owner_home`, `::owner_availability`, `::owner_order_status`, `app/db.py::restaurant_for_owner`, `templates/owner.html` | `test_roles.py::test_owner_page_shows_only_its_restaurant`, `::test_owner_hides_and_shows_an_own_dish`, `::test_owner_changes_status_of_an_order_with_own_dish`, `::test_owner_cannot_change_an_order_without_own_dish`, `::test_seeded_owner_and_delivery_accounts_and_restaurants` | Done |
| FR-42 | Delivery role and page (Delivering to Arrived) | `app/main.py::require_role`, `::delivery_home`, `::delivery_arrived`, `app/db.py::orders_ready_for_delivery`, `templates/delivery.html` | `test_roles.py::test_delivery_lists_and_delivers_delivering_orders`, `::test_customer_and_guest_cannot_open_staff_pages`, `::test_owner_and_delivery_cannot_open_each_other_pages` | Done |
| FR-43 | Owner edits the restaurant profile | `app/main.py::owner_profile`, `::owner_home`, `app/db.py::update_restaurant`, `templates/owner.html` | `test_roles.py::test_owner_edits_restaurant_profile`, `::test_owner_rejects_bad_profile_input` | Done |
| FR-44 | Owner adds a dish for sale | `app/main.py::owner_item_new`, `::owner_item_create`, `app/db.py::add_item`, `templates/owner_item.html` | `test_roles.py::test_owner_adds_a_dish_for_sale`, `::test_owner_rejects_bad_dish_input` | Done |
| FR-45 | Owner edits an own dish | `app/main.py::owner_item_edit`, `::owner_item_update`, `app/db.py::update_item`, `templates/owner_item.html` | `test_roles.py::test_owner_edits_an_own_dish`, `::test_owner_cannot_edit_another_restaurants_dish` | Done |

| ID | Non-functional | Evidence | Status |
|---|---|---|---|
| NFR-01 | Fast pages | measured: storefront home p50 0.7 ms, p95 1.8 ms at rest, p95 30.2 ms at concurrency 20 (`docs/performance.md`) | Done |
| NFR-02 | CI with a coverage gate | `.github/workflows/ci.yml` (`--cov-fail-under=80`); current suite 83 tests, 89% | Done |
| NFR-03 | Responsive | storefront CSS and `static/admin.css`, single column below 560 px; checked at 390×844 in Chrome | Done, not on a physical phone |
| NFR-04 | Usable without training | three-step path store → dish → cart → checkout | Done, no user test yet |
| NFR-05 | 3NF | `docs/erd.md` | Done |
| NFR-06 | Integer money and calories | `price_cents`, `calories` columns | Done |
| NFR-07 | No secrets in the repo | `SECRET_KEY` env var, `.env` ignored | Done |
| NFR-08 | One-command start | `lifespan` creates and seeds the schema, `./run.sh` | Done |
| NFR-09 | Health check and alerting | `app/main.py::health`, `scripts/monitor.py`, `.github/workflows/monitor.yml` | Done: probe green against the deployed URL; a live webhook alert has not been fired |
| NFR-10 | Three environments | `app/config.py`, `docs/environments.md`, `render.yaml` | Done: UAT live at `https://smart-food-ordering-uat.onrender.com`, `/health` reports `env: uat` |

Remaining gap, to be honest about in the report: usability has not been tested
with real users, so there is no SUS score. Requirements that lived only on the
removed server-rendered ordering pages are marked Removed or Not shown now.
