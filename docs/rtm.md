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
| FR-18 | Admin: orders and availability | `app/main.py::admin`, `::admin_availability`, `::admin_delete_review`, `app/db.py::admin_summary`, `::admin_top_items`, `::admin_reviews`, `::delete_review`, `templates/admin.html` | `test_checkout.py::test_admin_lists_orders_and_toggles_availability`, `test_reviews.py::test_admin_dashboard_lists_stats_and_removes_a_review` | Done |
| FR-19 | Recommendations show a reason | `app/recommend.py::recommend` | `test_recommend.py::test_recommendations_are_explained` | Done |
| FR-20 | Login by username or email and password; log out; gate protected pages | `app/main.py::login_page`, `::login_submit`, `::require_login`, `app/accounts.py::clean_username` | `test_auth.py::test_login_page_has_username_and_password_only`, `::test_a_new_username_creates_an_account_at_once`, `::test_an_email_creates_an_account_and_is_stored_lower_case`, `::test_password_login_opens_the_menu_for_an_existing_account`, `::test_password_login_rejects_a_wrong_password`, `::test_password_login_rejects_an_invalid_username`, `::test_password_login_rejects_a_short_password`, `::test_buying_requires_login`, `::test_logout_returns_to_login` | Done |
| FR-21 | Admin-only admin screen | `app/main.py::require_admin`, `::admin_availability` | `test_auth.py::test_customer_cannot_open_admin`, `::test_admin_sees_the_link_and_can_open_the_screen` | Done |
| FR-22 | Menu sorting by delivery, distance and rating | `app/db.py::SORTS`, `::list_items`, `app/main.py::menu` | `test_menu.py::test_sort_by_fastest_delivery`, `::test_sort_by_distance`, `::test_sort_by_top_rated`, `::test_unknown_sort_falls_back_to_relevance` | Done |
| FR-23 | Rating, delivery and distance on cards | `templates/menu.html`, `app/main.py::rating`, `::distance` | `test_menu.py::test_menu_lists_seeded_items` | Done |
| FR-24 | Payment method chosen before the order is placed, with a demo QR image (no Pay now video link), required-field stars and required payment screenshot upload on the storefront checkout, and a Continue button | `app/main.py::PAYMENT_METHODS`, `::payment_page`, `::upload_payment_screenshot`, `::checkout`, `app/db.py::create_order`, `templates/payment.html`, `app/storefront/js/app.js` | `test_checkout.py::test_payment_page_lists_methods`, `::test_payment_page_has_demo_qr_without_a_pay_now_link`, `::test_order_saves_and_shows_payment_method`, `::test_checkout_needs_a_known_payment_method`, `test_storefront_api.py::test_upload_payment_screenshot_saves_and_serves_the_image` | Done |
| FR-25 | Styled error pages for 400, 403, 404, 409 | `app/main.py::http_error`, `templates/error.html` | `test_checkout.py::test_unknown_order_returns_404` | Done |
| FR-26 | Top bar location menu with device location and map picker | `templates/staff_base.html`, `templates/_staff_tools.html`, `static/js/location.js`, `static/admin.css` | `test_location.py::test_topbar_has_location_menu` | Done |
| FR-27 | Heart button on each dish and favorites page | `app/main.py::favorites_toggle`, `::favorites_view`, `templates/favorites.html`, `templates/menu.html` | `test_favorites.py::test_toggle_adds_and_removes_a_favorite`, `::test_favorite_button_shows_on_each_menu_card` | Done |
| FR-28 | Demo amount sold under each dish name | `app/main.py::sold`, `templates/menu.html`, `templates/item.html`, `templates/favorites.html` | `test_menu.py::test_each_card_shows_amount_sold` | Done |
| FR-29 | Scrollable restaurant bar between banner and dishes | `app/main.py::RESTAURANTS`, `templates/menu.html`, `static/admin.css` | `test_menu.py::test_restaurant_bar_sits_between_banner_and_food` | Done |
| FR-30 | Set or reset a password with no verification | `app/main.py::reset_page`, `::reset_submit`, `app/db.py::update_password`, `templates/reset.html` | `test_auth.py::test_reset_creates_a_password_login_for_a_new_username`, `::test_reset_replaces_a_forgotten_password`, `::test_reset_checks_the_username_and_password_rules`, `::test_reset_page_shows_no_sms_step` | Done |
| FR-31 | Favorites saved per account | `app/main.py::get_favorites`, `::favorites_toggle`, `::start_session`, `app/db.py::favorite_ids`, `::toggle_favorite`, `::add_favorite` | `test_auth.py::test_favorites_follow_the_account_across_sessions`, `::test_guest_favorites_move_to_the_account_on_login`, `test_favorites.py::test_toggle_adds_and_removes_a_favorite` | Done |
| FR-32 | Order again from a past order | `app/main.py::order_reorder`, `templates/order.html`, `templates/orders.html` | `test_checkout.py::test_order_again_puts_the_lines_back_in_the_cart`, `::test_order_again_skips_unavailable_items` | Done |
| FR-33 | Delivery phone and address at checkout | `app/main.py::payment_page`, `::checkout`, `app/db.py::create_order`, `templates/payment.html`, `templates/order.html` | `test_checkout.py::test_checkout_needs_a_delivery_address`, `::test_checkout_needs_a_valid_phone`, `::test_order_shows_the_delivery_details` | Done |
| FR-34 | Order privacy, CSRF tokens, rate limits | `app/main.py::owned_order`, `::check_csrf`, `::login_throttle_error`, `app/db.py::auth_event_times` | `test_checkout.py::test_another_customer_cannot_open_my_order`, `::test_admin_can_open_any_order`, `test_auth.py::test_login_form_needs_the_session_csrf_token`, `::test_post_with_a_bad_csrf_token_is_rejected`, `::test_password_login_locks_after_five_wrong_tries` | Done |
| FR-35 | Promo code at checkout | `app/main.py::PROMO_CODES`, `::discount_for`, `::payment_page`, `::payment_promo`, `::checkout`, `app/db.py::create_order`, `templates/payment.html`, `templates/order.html` | `test_checkout.py::test_promo_code_lowers_the_total`, `::test_percent_promo_unknown_code_and_removal` | Done |
| FR-36 | Order status set by the admin (Order placed, Preparing, Delivering, Arrived) | `app/main.py::admin_order_status`, `::order_detail`, `app/db.py::ORDER_STATUSES`, `::STATUS_LABELS`, `::set_order_status`, `templates/order.html`, `templates/admin.html` | `test_checkout.py::test_order_status_changes_only_by_admin`, `::test_order_status_rejects_unknown_status`, `::test_order_page_lists_status_steps` | Done |
| FR-37 | Sticky phone cart bar | `app/main.py::page`, `templates/staff_base.html`, `app/static/admin.css` | `test_cart.py::test_sticky_cart_bar_shows_count_and_total` | Done |
| FR-38 | Dish reviews and average rating | `app/main.py::render_item`, `::item_review_add`, `::mask_name`, `app/db.py::save_review`, `::refresh_item_rating`, `::item_reviews`, `templates/item.html` | `test_reviews.py::test_review_saves_and_updates_the_dish_rating`, `::test_review_needs_a_valid_rating`, `::test_review_from_the_same_user_replaces_the_old_one`, `::test_reviewer_name_is_masked`, `::test_two_reviews_give_the_average_rating`, `::test_guests_are_asked_to_log_in_to_review` | Done |
| FR-39 | Calorie presets and meal tip | `app/main.py::CALORIE_PRESETS`, `::meal_tip_for`, `::cart_view`, `templates/cart.html` | `test_cart.py::test_calorie_presets_and_meal_tip`, `::test_meal_tip_warns_when_over_target` | Done |
| FR-40 | Recommended for you on the home page | `app/main.py::menu`, `app/recommend.py::recommend`, `templates/menu.html` | `test_menu.py::test_recommended_row_shows_for_signed_in_user`, `::test_guest_does_not_see_recommended_row` | Done |
| FR-41 | Restaurant owner role and page (Preparing or Delivering) | `app/main.py::require_role`, `::owner_home`, `::owner_availability`, `::owner_order_status`, `app/db.py::restaurant_for_owner`, `::restaurant_items`, `::restaurant_orders`, `::restaurant_order_lines`, `::OWNER_STATUSES`, `templates/owner.html` | `test_roles.py::test_owner_page_shows_only_its_restaurant`, `::test_owner_hides_and_shows_an_own_dish`, `::test_owner_changes_status_of_an_order_with_own_dish`, `::test_owner_cannot_change_an_order_without_own_dish`, `::test_seeded_owner_and_delivery_accounts_and_restaurants` | Done |
| FR-42 | Delivery role and page (Delivering to Arrived) | `app/main.py::require_role`, `::delivery_home`, `::delivery_arrived`, `app/db.py::orders_ready_for_delivery`, `::order_status`, `templates/delivery.html` | `test_roles.py::test_delivery_lists_and_delivers_delivering_orders`, `::test_customer_and_guest_cannot_open_staff_pages`, `::test_owner_and_delivery_cannot_open_each_other_pages` | Done |
| FR-43 | Owner edits the restaurant profile | `app/main.py::owner_profile`, `::owner_home`, `app/db.py::update_restaurant`, `::all_restaurants`, `templates/owner.html` | `test_roles.py::test_owner_edits_restaurant_profile`, `::test_owner_rejects_bad_profile_input` | Done |
| FR-44 | Owner adds a dish for sale | `app/main.py::owner_item_new`, `::owner_item_create`, `app/db.py::add_item`, `templates/owner_item.html` | `test_roles.py::test_owner_adds_a_dish_for_sale`, `::test_owner_rejects_bad_dish_input` | Done |
| FR-45 | Owner edits an own dish | `app/main.py::owner_item_edit`, `::owner_item_update`, `app/db.py::update_item`, `templates/owner_item.html` | `test_roles.py::test_owner_edits_an_own_dish`, `::test_owner_cannot_edit_another_restaurants_dish` | Done |

| ID | Non-functional | Evidence | Status |
|---|---|---|---|
| NFR-01 | Fast pages | measured: menu p50 1.4 ms, p95 1.6 ms at rest, p95 65.3 ms at concurrency 20 (`docs/performance.md`) | Done |
| NFR-02 | CI with a coverage gate | `.github/workflows/ci.yml` (`--cov-fail-under=80`) | Done |
| NFR-03 | Responsive | `static/admin.css` and storefront CSS, single-column cards below 560 px, filter chips below 860 px; checked at 390×844 in Chrome | Done, not on a physical phone |
| NFR-04 | Usable without training | three-step path menu → cart → order | Done, no user test yet |
| NFR-05 | 3NF | `docs/erd.md` | Done |
| NFR-06 | Integer money and calories | `price_cents`, `calories` columns | Done |
| NFR-07 | No secrets in the repo | `SECRET_KEY` env var, `.env` ignored | Done |
| NFR-08 | One-command start | `lifespan` creates and seeds the schema, `./run.sh` | Done |
| NFR-09 | Health check and alerting | `app/main.py::health`, `scripts/monitor.py`, `.github/workflows/monitor.yml` | Done: probe green against the deployed URL (run 47759632983); a live webhook alert has not been fired |
| NFR-10 | Three environments | `app/config.py`, `docs/environments.md`, `render.yaml` | Done: UAT live at `https://smart-food-ordering-uat.onrender.com`, `/health` reports `env: uat` |

Remaining gap, to be honest about in the report: usability has not been tested
with real users, so there is no SUS score. The UAT service is deployed and its
acceptance test passes (`docs/deploy.md`).
