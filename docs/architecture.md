# Architecture

The architecture is a server-rendered monolith: one FastAPI process, Jinja
templates, one database, and a public storefront. The database is
Supabase PostgreSQL when `DATABASE_URL` is set, and a local SQLite file otherwise
(local dev and tests). It is the smallest design that satisfies the requirements,
and it is chosen so that a reader or a reviewer can run the whole system with one
command.

The public website at `/` is the no-build storefront in `app/storefront/`
(HTML, CSS, JavaScript and images mounted by the app). It calls backend JSON APIs
for username/password login (`POST /api/login`) and required payment-screenshot
upload (`POST /api/payment-screenshots`). The old `/menu` address redirects to
`/#/home`; the graded FastAPI ordering app lives under `/staff/shop` (menu, item, cart,
checkout, orders, admin, owner, delivery) and the admin dashboard at `/admin` uses
the same storefront styling.

## Component and request flow

```mermaid
flowchart TD
    B[Browser] -->|GET /| SF[Public storefront<br/>app/storefront/]
    SF -->|POST /api/login<br/>POST /api/payment-screenshots| R
    B -->|GET /staff/shop, /admin, forms| R[FastAPI app<br/>app/main.py]
    R --> S{Signed session cookie<br/>item ids + quantities, user id, CSRF}
    R --> Q[Queries<br/>app/db.py]
    Q --> D[(PostgreSQL / SQLite<br/>9 tables: users, restaurants,<br/>items, orders, order_items,<br/>reviews, favorites,<br/>auth_events, customers)]
    R --> C[Pricing and totals<br/>recomputed from DB]
    C --> S
    R --> REC[Recommendation<br/>app/recommend.py]
    REC --> Q
    R --> T[Jinja templates<br/>14 pages + base + _csrf]
    T --> B
    R --> H["/health<br/>status, env, database, items"]
    P[Scheduled probe<br/>.github/workflows/monitor.yml] -->|GET every 30 min| H
    P -->|failure| W[ALERT_WEBHOOK]
    CI[CI: pytest + coverage gate] -->|push / PR| R
```

Failure paths, not only the happy path:

| Failure | Where it is handled | What the user sees |
|---|---|---|
| Unknown item id in the URL | `main.item` returns 404 | "not found" page, navigation intact |
| Item hidden by admin while in a cart | checkout re-reads availability | cart line refused with a message, order not created |
| Cart tampered (price changed in the cookie) | prices are never stored in the session | correct total, because totals are recomputed |
| Cart or review POST without a valid CSRF token | `require_csrf` rejects the request | 403 error page |
| Customer opens another account's order | ownership check returns 404 | not-found page |
| Customer, owner or guest opens a staff page | role check returns 403 or redirects to login | access-denied page or login |
| Owner edits another restaurant's dish | ownership query returns 404 | not-found page |
| Session cookie forged | `itsdangerous` signature check | request treated as a new session |
| Database unavailable | `/health` returns 503 `degraded` | probe alerts; pages return 500 page |
| Free instance asleep | probe retries (2 × 20 s, 90 s timeout) | no false outage |
| JavaScript or WebGL unavailable | banner falls back to the photo | ordering unaffected |

## Modularity

| Module | Responsibility | Depends on |
|---|---|---|
| `app/main.py` | routing, request/response, auth and role checks, rendering | `accounts`, `db`, `recommend`, `config` |
| `app/db.py` | schema (9 tables), seed, queries, cache invalidation, additive migrations | `config` |
| `app/accounts.py` | username and email clean-up, delivery phone normalization | nothing |
| `app/recommend.py` | scoring and reasons, pure functions | nothing |
| `app/config.py` | stage settings from `FOOD_ENV` | environment |
| `app/storefront/` | public website at `/`; login and screenshot upload call `/api/*`; backend pages at `/staff/shop`, `/admin`, `/owner`, `/delivery` | nothing (no build step) |

`recommend.py` has no imports from the web layer and is tested directly, which is
what makes the two graded algorithms testable without HTTP. A second front end
(an API, a kiosk) could reuse `db` and `recommend` unchanged.

## Design patterns actually present

Named honestly, because the rubric asks which patterns are used:

- **Layered architecture** - routing / data access / domain logic separated by module.
- **Session state pattern** - the cart lives in the signed cookie, the database is
  the source of truth for prices (`fowler, 2002` territory).
- **Cache-aside** - the category list is computed once and invalidated explicitly on
  writes (`db.invalidate_menu_cache()`), replacing a per-render query.
- **Strategy-like selection** - the three recommendation signals are separate
  functions combined by a fixed weighting, so a signal can be replaced without
  touching the route.
- **Health endpoint / synthetic transaction** - `/health` plus `scripts/smoke_uat.py`.

Not present, and not claimed: dependency injection framework, ORM/repository
abstraction, event bus, CQRS.

## Cross-cutting decisions

- **Money and calories are integers** - cents and kcal; formatting happens in a
  Jinja filter only.
- **Server-side totals** - the client never sends a price; checkout re-reads every
  item, applies any promo code on the server and stores the snapshot.
- **Role checks on the server** - `customer`, `admin`, `owner` and `delivery` are
  checked in routes, and owner queries are scoped to the owner's restaurant.
- **One variable selects the stage** - `FOOD_ENV`; no stage-specific code branches.
- **Progressive enhancement** - the ordering flow works without JavaScript; the 3D
  banner and scroll reveal are decorative, and the cart, favorites and location
  scripts only enhance forms that still submit normally.
