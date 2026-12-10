# Requirements traceability matrix

Every functional requirement traced to the code and to the test that proves it.
Run `python -m pytest -q --cov=app` to check the last column.

| ID | Requirement | Where it lives | Test | Status |
|---|---|---|---|---|
| FR-01 | Browse menu by category | `app/main.py::menu`, `templates/menu.html` | `test_menu.py::test_menu_lists_seeded_items`, `::test_category_filter` | Done |
| FR-02 | Search and filter | `app/db.py::list_items` | `test_menu.py::test_search_filters_by_name`, `::test_search_matches_tags` | Done |
| FR-03 | Item detail page | `app/main.py::item_detail` | `test_menu.py::test_item_detail_shows_calories` | Done |
| FR-04 | Add to cart, quantities accumulate | `app/main.py::cart_add` | `test_cart.py::test_add_to_cart_shows_count_and_totals`, `::test_add_same_item_twice_accumulates` | Done |
| FR-05 | Change quantity, remove line | `app/main.py::cart_update`, `::cart_remove` | `test_cart.py::test_update_quantity`, `::test_update_to_zero_removes_item`, `::test_remove_item` | Done |
| FR-06 | Cart totals in money and calories | `app/main.py::cart_view`, `templates/cart.html` | `test_cart.py::test_add_to_cart_shows_count_and_totals` | Done |
| FR-07 | Calories shown per item | `templates/menu.html`, `templates/item.html` | `test_menu.py::test_item_detail_shows_calories` | Done |
| FR-08 | Order calorie total | `app/main.py::totals` | `test_cart.py::test_add_same_item_twice_accumulates` | Done |
| FR-09 | Daily calorie target | `app/main.py::cart_target`, `templates/cart.html` | `test_cart.py::test_calorie_target_can_be_changed`, `::test_target_is_clamped`, `::test_over_target_is_reported` | Done |
| FR-10 | Suggest items ordered with the cart | `app/recommend.py::co_occurrence_scores` | `test_recommend.py::test_co_occurrence_scores_from_seed_history`, `test_cart.py::test_cart_suggests_items_from_the_cart` | Done |
| FR-11 | Suggest from the customer's history | `app/recommend.py::history_scores` | `test_recommend.py::test_history_signal_uses_customer_orders`, `::test_customer_history_beats_popularity` | Done |
| FR-12 | Recommendations on the item page | `app/main.py::item_detail` | `test_menu.py::test_item_detail_shows_calories` | Done |
| FR-13 | Popular fallback | `app/recommend.py::popularity_scores` | `test_recommend.py::test_cold_start_falls_back_to_popularity` | Done |
| FR-14 | Place order, confirmation | `app/main.py::checkout`, `templates/order.html` | `test_checkout.py::test_checkout_creates_order_and_clears_cart` | Done |
| FR-15 | Order history for the account | `app/main.py::orders` | `test_checkout.py::test_order_appears_in_history`, `::test_history_is_per_account` | Done |
| FR-16 | Totals recomputed server-side | `app/db.py::create_order` | `test_checkout.py::test_order_totals_are_computed_server_side` | Done |
| FR-17 | Unavailable items are blocked | `app/main.py::cart_add`, `::checkout` | `test_cart.py::test_unavailable_item_cannot_be_added`, `test_checkout.py::test_unavailable_item_blocks_checkout` | Done |
| FR-18 | Admin: orders and availability | `app/main.py::admin`, `::admin_availability` | `test_checkout.py::test_admin_lists_orders_and_toggles_availability` | Done |
| FR-19 | Recommendations show a reason | `app/recommend.py::recommend` | `test_recommend.py::test_recommendations_are_explained` | Done |
| FR-20 | Accounts: sign up, log in, log out; gate protected pages | `app/main.py::login_submit`, `::signup_submit`, `::require_login` | `test_auth.py::test_sign_up_creates_an_account_and_opens_the_menu`, `::test_login_rejects_a_wrong_password`, `::test_buying_requires_login`, `::test_logout_returns_to_login` | Done |
| FR-21 | Admin-only admin screen | `app/main.py::require_admin`, `::admin_availability` | `test_auth.py::test_customer_cannot_open_admin`, `::test_admin_sees_the_link_and_can_open_the_screen` | Done |
| FR-22 | Menu sorting by delivery, distance and rating | `app/db.py::SORTS`, `::list_items`, `app/main.py::menu` | `test_menu.py::test_sort_by_fastest_delivery`, `::test_sort_by_distance`, `::test_sort_by_top_rated`, `::test_unknown_sort_falls_back_to_relevance` | Done |
| FR-23 | Rating, delivery and distance on cards | `templates/menu.html`, `app/main.py::rating`, `::distance` | `test_menu.py::test_menu_lists_seeded_items` | Done |

| ID | Non-functional | Evidence | Status |
|---|---|---|---|
| NFR-01 | Fast pages | measured: menu p50 3.9 ms, p95 6.1 ms at rest, p95 75.9 ms at concurrency 20 (`docs/performance.md`) | Done |
| NFR-02 | CI with a coverage gate | `.github/workflows/ci.yml` (`--cov-fail-under=80`) | Done |
| NFR-03 | Responsive | `static/style.css`, single column below 560 px, filters collapse to chips; checked at 390×844 in Chrome | Done, not on a physical phone |
| NFR-04 | Usable without training | three-step path menu → cart → order | Done, no user test yet |
| NFR-05 | 3NF | `docs/erd.md` | Done |
| NFR-06 | Integer money and calories | `price_cents`, `calories` columns | Done |
| NFR-07 | No secrets in the repo | `SECRET_KEY` env var, `.env` ignored | Done |
| NFR-08 | One-command start | `lifespan` creates and seeds the schema, `run.bat` | Done |
| NFR-09 | Health check and alerting | `app/main.py::health`, `scripts/monitor.py`, `.github/workflows/monitor.yml` | Done: probe green against the deployed URL (run 47759632983); a live webhook alert has not been fired |
| NFR-10 | Three environments | `app/config.py`, `docs/environments.md`, `render.yaml` | Done: UAT live at `https://smart-food-ordering-uat.onrender.com`, `/health` reports `env: uat` |

Remaining gap, to be honest about in the report: usability has not been tested
with real users, so there is no SUS score. The UAT service is deployed and its
acceptance test passes (`docs/deploy.md`).
