# Entity-relationship diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    ITEMS ||--o{ ORDER_ITEMS : "appears in"
    USERS ||--o{ FAVORITES : saves
    ITEMS ||--o{ FAVORITES : "saved as"
    USERS ||--o{ REVIEWS : writes
    ITEMS ||--o{ REVIEWS : "reviewed as"
    RESTAURANTS ||--o{ ITEMS : offers
    USERS ||--o| RESTAURANTS : owns

    USERS {
        integer id PK
        text    username UK
        text    password_hash
        text    role
        text    created_at
    }

    FAVORITES {
        integer user_id FK
        integer item_id FK
    }

    SMS_CODES {
        text    phone PK
        text    code
        text    expires_at
        text    created_at
        integer attempts
    }

    AUTH_EVENTS {
        integer id PK
        text    key
        text    at
    }

    REVIEWS {
        integer id PK
        integer item_id FK
        integer user_id FK
        integer rating
        text    comment
        text    created_at
    }

    CUSTOMERS {
        integer id PK
        text    name UK
    }
    RESTAURANTS {
        integer id PK
        text    name UK
        text    cuisine
        text    image
        integer rating_tenths
        integer delivery_mins
        integer distance_m
        integer owner_user_id FK
    }
    ITEMS {
        integer id PK
        text    name
        text    description
        text    category
        integer price_cents
        integer calories
        text    tags
        text    image
        integer rating_tenths
        integer delivery_mins
        integer distance_m
        integer available
        integer restaurant_id FK
    }
    ORDERS {
        integer id PK
        integer customer_id FK
        text    created_at
        integer total_cents
        integer total_calories
        text    status
        text    payment_method
        text    delivery_address
        text    delivery_phone
        integer discount_cents
        text    promo_code
    }
    ORDER_ITEMS {
        integer order_id FK
        integer item_id FK
        integer quantity
        integer unit_price_cents
        integer unit_calories
    }
```

`ORDER_ITEMS` has the composite primary key `(order_id, item_id)`: one row per
item per order, with the quantity on that row. That is what makes an item appear
once in an order and keeps the line-level price auditable.

## Normalisation

**1NF** - no repeating groups. An order is not a list of items in a column; each
line is its own row in `ORDER_ITEMS`. Every column holds a single atomic value
(the comma-separated `items.tags` is the one deliberate exception, treated as a
search hint, not as data the app reasons over - see "Known deviation").

**2NF** - every non-key column depends on the whole key. In `ORDER_ITEMS` the
key is `(order_id, item_id)`, and `quantity`, `unit_price_cents` and
`unit_calories` each describe that pair, not part of it.

**3NF** - no transitive dependencies. The price and calories of an item live in
`items`; the copies in `ORDER_ITEMS` are the historical snapshot taken at
checkout, which is required so that a later price change does not rewrite past
orders. `ORDERS.total_cents` and `total_calories` are likewise derived at
checkout and stored for the order history, which is the standard exception for
immutable financial records.

## Data dictionary notes

`users` holds the login accounts. For customer accounts `username` stores the
normalised phone number; the seeded admin keeps the username `admin`.
`password_hash` is PBKDF2-HMAC-SHA256 with a per-user salt; `role` is `customer`,
`admin`, `owner` or `delivery`. An account is matched to its order history by the `customers` row with
the same username, rather than a foreign key, so the existing order tables did not
have to change.

`sms_codes` holds one pending verification code per phone number, with an expiry
(5 minutes), a creation time and a wrong-guess counter. A code is deleted when it
is used, when it expires, or after five wrong guesses.

`favorites` links a user to the dishes they saved; the primary key is
`(user_id, item_id)`. Guest favorites live in the session cookie until login,
when they are copied into this table.

`auth_events` stores timestamped throttle keys: `sms:<phone>` for SMS requests
(5 per 15 minutes, 30 seconds apart) and `login:<identifier>` for failed password
logins (5 per 10 minutes). Events older than one hour are pruned.

`orders.delivery_address` and `orders.delivery_phone` are snapshots taken at
checkout, like the totals; both are added to existing databases in `_migrate()`.
`orders.discount_cents` and `orders.promo_code` record the promo code applied at
checkout and the amount it took off; `total_cents` stores the amount after the
discount. Both columns are added in `_migrate()`.

`reviews` holds one review per customer and dish, with a 1 to 5 star rating, an
optional comment and a timestamp. The size of the `rating` range comes from the
CHECK constraint. After each review, `items.rating_tenths` is set to the average
of the dish's reviews as integer tenths; a dish with no reviews keeps its seed
rating. The table is created by `CREATE TABLE IF NOT EXISTS`.

`restaurants` holds the eight demo restaurants. `owner_user_id` links the demo
owner account to Khmer Kitchen; an owner sees only the dishes with
`items.restaurant_id` equal to that restaurant. `items.restaurant_id` and the
table are created in `_migrate()` for older databases; the link is backfilled from
the seed list by dish name. An order belongs to a restaurant when it contains a
dish of that restaurant, so `orders` needs no restaurant column.

`orders.status` moves through the whitelist in `db.ORDER_STATUSES` (`placed`,
`preparing`, `on the way`, `delivered`). The admin can set any status, the owner
can set `preparing` or `on the way` on an order that contains its own dishes, and
the delivery account can mark an `on the way` order `delivered`. An unknown value
is rejected.

`items.rating_tenths` stores the rating as an integer (46 means 4.6), like the
money and calorie columns, so the schema has no floats. `items.delivery_mins` and
`items.distance_m` are the demo values behind the menu's "Fastest delivery" and
"Distance" sort options; they are seed data for the prototype, not live estimates.
All three are added to existing databases in `db._migrate()` with `ALTER TABLE`
and a backfill.

## Known deviation

`items.tags` is a comma-separated string. A fully normalised design would have
`tags(id, name)` and `item_tags(item_id, tag_id)`. It is kept flat because tags
are only used for search and for tag overlap in the recommender, and the
prototype is small; moving to `item_tags` is the first schema change on the
roadmap, and it is noted in the report's limitations.
