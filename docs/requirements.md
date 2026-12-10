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
| FR-20 | A visitor can create an account, log in and log out. Browsing stays public; cart, checkout, orders and admin require an account. | Must |
| FR-21 | The admin screen and availability changes are limited to the admin role; a customer gets 403. | Must |
| FR-22 | The menu can be sorted by relevance, fastest delivery, distance or top rating, keeping the current search and category. | Should |
| FR-23 | Menu cards show the rating, delivery estimate and distance for each dish. | Could |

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

Payments, delivery tracking, live order status for the kitchen, and password reset
by email. Accounts, login and the admin role are in scope as FR-20 and FR-21.

## Decisions

- **FastAPI + Jinja templates + SQLite.** One language, one process, no build
  step for the grader to reproduce; SQLite needs no server, and the schema is
  small enough to show in the report.
- **Thin accounts, not a full identity system.** A `users` table with PBKDF2
  hashes and two roles covers FR-20 and FR-21 without an external provider. The
  signed cookie still carries the cart and a session reference, so browsing stays
  public and checkout stays one page. Password reset and email verification are
  future work.
- **Recommendation without a model.** Co-occurrence over the order history plus
  tag overlap is explainable, needs no training data and can be demonstrated
  live; a learned ranker is future work.
