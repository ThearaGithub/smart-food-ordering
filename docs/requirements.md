# Requirements — Smart Food Ordering System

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
| FR-15 | A customer can see the orders placed from this browser. | Must |
| FR-16 | Totals are recomputed from the database at checkout, not trusted from the client. | Must |
| FR-17 | An unavailable item cannot be added to the cart or checked out. | Should |
| FR-18 | An admin can see recent orders and hide or show menu items. | Could |
| FR-19 | Recommendations state their reason in the UI. | Should |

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

Payments, real authentication, delivery tracking, live order status for the
kitchen, a customer-facing order history across devices. The admin screen has no
login and is documented as a demo screen.

## Decisions

- **FastAPI + Jinja templates + SQLite.** One language, one process, no build
  step for the grader to reproduce; SQLite needs no server, and the schema is
  small enough to show in the report.
- **Sessions instead of accounts.** Starlette's signed cookie session keeps the
  cart and the customer identity without a login screen, which is not in the
  requirements. The trade-off is that the history follows the browser, not the
  person — noted in the report as future work.
- **Recommendation without a model.** Co-occurrence over the order history plus
  tag overlap is explainable, needs no training data and can be demonstrated
  live; a learned ranker is future work.
