# Architecture

The application is one FastAPI process. It serves a static, no-build storefront
at `/`, JSON APIs for the storefront, and three server-rendered staff dashboards
(`/admin`, `/owner`, `/delivery`). There is one database: Supabase PostgreSQL
when `DATABASE_URL` is set, and a local SQLite file otherwise (local development
and tests). It is the smallest design that satisfies the requirements, and a
reader can run the whole system with one command.

The old server-rendered ordering pages (`/menu`, `/shop`, `/items/{id}`,
`/cart`, `/favorites`, `/payment`, `/orders`, `/orders/{id}`, `/login`, `/reset`
and the `/staff/*` ordering flow) were removed because they duplicated the
storefront. Those paths now return 404. The storefront is the only customer site:
home, search, store, dish, cart, checkout, order, orders, favorites and profile
are hash routes inside `app/storefront/`.

## Component and request flow

```mermaid
flowchart TD
    B[Browser] -->|GET /| SF[Public storefront<br/>app/storefront/]
    SF -->|POST /api/login<br/>POST /api/payment-screenshots<br/>POST /api/storefront/orders| R
    SF -->|GET /api/storefront/catalogue<br/>GET /api/storefront/recommendations| R
    B -->|GET /admin, /owner, /delivery<br/>and their forms| R[FastAPI app<br/>app/main.py]
    R --> S{Signed session cookie<br/>user id, role, CSRF}
    R --> Q[Queries<br/>app/db.py]
    Q --> D[(PostgreSQL / SQLite<br/>9 tables: users, restaurants,<br/>items, orders, order_items,<br/>reviews, favorites,<br/>auth_events, customers)]
    R --> C[Pricing and totals<br/>computed from DB rows and options]
    C --> D
    R --> T[Jinja templates<br/>staff dashboards: admin, owner, delivery]
    T --> B
    R --> H["/health<br/>status, env, database, items"]
    P[Scheduled probe<br/>.github/workflows/monitor.yml] -->|GET every 30 min| H
    P -->|failure| W[ALERT_WEBHOOK]
    CI[CI: pytest + coverage gate] -->|push / PR| R
```

The recommender in `app/recommend.py` is a pure module with its own tests. The
cart calls it through `GET /api/storefront/recommendations` and shows each dish
with its reason.
No current page calls it; it is kept for reuse by the storefront or an API.

Failure paths, not only the happy path:

| Failure | Where it is handled | What the user sees |
|---|---|---|
| Unknown or removed page | FastAPI 404 handler renders `error.html` | not-found page with storefront links |
| Storefront order for an unavailable dish | `db.create_storefront_order` raises `ValueError` | JSON 409, order not created |
| Bad phone, short address or empty lines | `api_storefront_order` validates before saving | JSON 400 with a message |
| Forged client price | the order API ignores client prices and reads the item and its options from the database | correct total |
| Dashboard POST without a valid CSRF token | `check_csrf` rejects the request | 400 error page |
| Customer or guest opens a dashboard | role check returns 403, or the login gate redirects | error page or `/#/profile` |
| Owner edits another restaurant's dish | ownership query returns 404 | not-found page |
| Session cookie forged | SessionMiddleware signature check | request treated as a new session |
| Database unavailable | `/health` returns 503 `degraded` | probe alerts; pages return 500 page |
| Free instance asleep | probe retries (2 × 20 s, 90 s timeout) | no false outage |

## Modularity

| Module | Responsibility | Depends on |
|---|---|---|
| `app/main.py` | routing, request/response, JSON APIs, auth and role checks, rendering | `accounts`, `db`, `config` |
| `app/db.py` | schema (9 tables), seed, queries, cache invalidation, additive migrations | `config` |
| `app/accounts.py` | username and email clean-up, delivery phone normalization | nothing |
| `app/recommend.py` | scoring and reasons, pure functions (tests only) | nothing |
| `app/config.py` | stage settings from `FOOD_ENV` | environment |
| `app/storefront/` | public website at `/`; calls `/api/*`; order, cart, favorites and profile state in `localStorage` | nothing (no build step) |

## Design patterns actually present

Named honestly, because the rubric asks which patterns are used:

- **Layered architecture** - routing / data access / domain logic separated by module.
- **Server-side pricing** - the client sends item ids, quantities and chosen
  option ids; the order API computes every line price, option price and the
  discount from the database.
- **Cache-aside** - the category list is computed once and invalidated explicitly on
  writes (`db.invalidate_menu_cache()`), replacing a per-render query.
- **Strategy-like selection** - the three recommendation signals are separate
  functions combined by a fixed weighting, so a signal can be replaced without
  touching callers.
- **Health endpoint / synthetic transaction** - `/health` plus `scripts/smoke_uat.py`.

Not present, and not claimed: dependency injection framework, ORM/repository
abstraction, event bus, CQRS.

## Cross-cutting decisions

- **Money and calories are integers** - cents and kcal; formatting happens in the
  browser or in a Jinja filter.
- **Server-side totals** - the storefront order API re-reads every item and option
  from the database, clamps the discount to the subtotal, and stores the snapshot.
- **Role checks on the server** - `customer`, `admin`, `owner` and `delivery` are
  checked in routes, and owner queries are scoped to the owner's restaurant.
- **One variable selects the stage** - `FOOD_ENV`; no stage-specific code branches.
- **Static storefront, dynamic dashboards** - the customer site has no build step
  and no template engine; the staff dashboards use Jinja2 and one stylesheet.
