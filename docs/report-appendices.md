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

Non-functional requirements: ten, in `docs/requirements-nfr.md` (menu page under
200 ms at p95; 80% coverage gate; phone layout; SUS ≥ 85; 3NF; one-command start;
no secret in the repository; exact money and calories; alert on failure; one
codebase for three stages).

## Appendix B - HTTP surface

| Method and path | Purpose |
|---|---|
| `GET /` | menu, search, category filter |
| `GET /items/{id}` | item detail with recommendations |
| `GET /items/{id}/3d` | removed before submission (kept out of the route table) |
| `POST /cart/add` | add an item |
| `GET /cart` | cart with totals and recommendations |
| `POST /cart/update` | change quantity |
| `POST /cart/remove` | remove a line |
| `POST /cart/target` | set the calorie target |
| `GET /payment` | choose a payment method |
| `POST /checkout` | place the order with the chosen payment method |
| `GET /orders` | orders placed by the signed-in account |
| `GET /orders/{id}` | one order |
| `GET /admin` | recent orders |
| `POST /admin/items/{id}/availability` | hide or show a dish |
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
| Demo script | `docs/demo-script.md` |
| Slides | `docs/slides/Group06_Smart_Food_Ordering.pptx` |
| Dish photo credits | `app/static/img/dishes/CREDITS.md` |
