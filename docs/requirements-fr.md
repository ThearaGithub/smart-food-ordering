# Functional Requirements - Smart Food Ordering System

Structure follows `Functional Requirements Template.docx` (the instructor's file):
cover data, version history, authorisation memorandum, 1.0 Introduction,
2.0 Business Requirements Overview, 3.0 Functional Requirements and User Impacts,
4.0 Compliance, Appendix A, Appendix B.

> The requirement set is final and matches `docs/rtm.md`; the only blanks left are
the two signature lines in the authorisation memorandum, which are signed on paper.

## Cover page

| Field | Value |
|---|---|
| Project | Smart Food Ordering System |
| Document | Functional Requirements |
| Group | DSE Year 3, Semester 1 - Group 06 |
| Author | Khon Sotheara (Group 06) |
| Date | 29 December 2026 |
| Version | 1.5.0 |

## Version history

| Version | Approved by | Revision date | Description of change | Author |
|---|---|---|---|---|
| 0.1.0 | Group 06 | 2026-11-24 | Initial FR set after the course sheet was issued | Group 06 |
| 0.9.0 | Group 06 | 2026-12-01 | Added FR-16 (server-side totals) and FR-19 (reason shown) | Group 06 |
| 1.0.0 | Khon Sotheara, Project Manager | 8 December 2026 | Baseline delivering the two required features and the ordering flow | Group 06 |
| 1.1.0 | Group 06 | 2026-12-10 | Added FR-20 to FR-29: accounts, admin authorisation, menu sorting, payment page, styled errors, location picker, favorites, amount sold and restaurant bar | Group 06 |
| 1.2.0 | Group 06 | 2026-12-21 | Added FR-30 to FR-34: password reset by SMS, account favorites, order again, delivery details, order privacy and request hardening | Group 06 |
| 1.2.1 | Group 06 | 2026-12-26 | Added FR-35 to FR-40: promo code, order status, phone cart bar, dish reviews, calorie presets and home recommendations | Group 06 |
| 1.2.2 | Group 06 | 2026-12-27 | Added FR-41 and FR-42: restaurant owner role and delivery role | Group 06 |
| 1.2.3 | Group 06 | 2026-12-27 | Added FR-43 to FR-45: restaurant owner profile, add a dish and edit an own dish | Group 06 |
| 1.3.0 | Group 06 | 2026-12-28 | Replaced SMS login and reset with username or email and password only; added the demo payment QR; renamed the order statuses to Order placed, Preparing, Delivering and Arrived | Group 06 |
| 1.4.0 | Group 06 | 2026-12-29 | Removed the Pay now video link; added required-field stars and required payment screenshot upload to the public storefront checkout; made the storefront the only public site and matched the admin dashboard to it | Group 06 |
| 1.5.0 | Group 06 | 2026-12-29 | Added the database-backed 14-store/80-dish storefront catalogue, the New tab right of Free Delivery, light theme by default, a styled payment upload box, admin dish add/edit/delete and dashboard charts | Group 06 |

## Authorisation memorandum

I have carefully assessed the Functional Requirements Document for the **Smart
Food Ordering System**.

MANAGEMENT CERTIFICATION - check the appropriate statement.

- ______ The document is accepted.
- ______ The document is accepted pending the changes noted.
- ______ The document is not accepted.

We fully accept the changes as needed improvements and authorize initiation of
work to proceed. Based on our authority and judgment, the continued operation of
this system is authorized.

```
________________________     ______________
Khon Sotheara                DATE
Project Manager

________________________     ______________
Chea Sela                    DATE
Director (technical lead)
```

## 1.0 Introduction

### 1.1 Purpose

This document states what the Smart Food Ordering System must do, in a form that
can be verified. It is the baseline for the code in `app/`, the tests in `tests/`
and the traceability matrix in `docs/rtm.md`. Two requirements areas are fixed by
the course sheet - a personalised recommendation (FR-10 … FR-13, FR-19) and a food
calorie counter (FR-07 … FR-09) - and the remaining requirements exist because
those two are only meaningful inside a working ordering flow.

## 2.0 Business Requirements Overview

The system must let a customer order food from a small menu on a phone, see what
the order costs in money **and** in calories before committing, and be shown
dishes they are likely to want. For the vendor it must produce a durable record of
what was ordered, and give staff a way to hide a dish that has run out.

The product fits alongside, not inside, the vendor's existing channels: it holds
no payment integration, so it replaces the transcription step (a comment thread
and a hand-calculated total) rather than the point of sale. A lightweight account
keeps each customer's order history attached to the person instead of a browser.

### 2.1 Assumptions and constraints

- The backend ordering menu is small and curated (16 dishes in this release);
  the public storefront seed adds 14 stores and 80 dishes in the same database; it is not an
  open marketplace.
- Customers log in with a username or email and a password, with no
  verification step; browsing stays anonymous, while the cart, checkout and
  order history need a login.
- One host and one managed PostgreSQL database (Supabase) are sufficient at this scale; SQLite is the local test store.
- Payments, delivery tracking and a kitchen display are out of scope (stated
  in `docs/requirements.md`). Setting or replacing a password with no code is in
  scope (FR-30).

## 3.0 Functional Requirements and User Impacts

| ID | Requirement | MoSCoW |
|---|---|---|
| FR-01 | Browse the menu grouped by category with name, description, price and calories | Must |
| FR-02 | Search by dish name or tag and filter by category | Must |
| FR-03 | Open an item detail page | Must |
| FR-04 | Add an item to the cart; repeated adds accumulate | Must |
| FR-05 | Change a cart line's quantity or remove the line | Must |
| FR-06 | Cart shows the running money and calorie totals | Must |
| FR-07 | Every item displays its calories on menu, item page and cart line | Must |
| FR-08 | Cart totals the calories of the whole order | Must |
| FR-09 | Set a daily calorie target and see what is left or over | Must |
| FR-10 | Recommend items ordered in the same order as the cart | Must |
| FR-11 | Recommend items sharing tags with the customer's history | Should |
| FR-12 | Show recommendations on the item page too | Should |
| FR-13 | Fall back to popular items so the area is never empty | Should |
| FR-14 | Place an order; empty the cart; confirm lines, total and calories | Must |
| FR-15 | See the orders placed by the signed-in account | Must |
| FR-16 | Recompute totals from the database at checkout | Must |
| FR-17 | An unavailable item cannot be added or checked out | Should |
| FR-18 | Admin can see recent orders and hide/show items | Could |
| FR-19 | Recommendations state their reason in the UI | Should |
| FR-20 | Log in and log out with a username or email and a password; no verification step; gate cart, checkout, orders and admin | Must |
| FR-21 | Only the admin role can open the admin screen or change availability | Must |
| FR-22 | Sort the menu by relevance, fastest delivery, distance or rating | Should |
| FR-23 | Show rating, delivery estimate and distance on menu cards | Could |
| FR-24 | Choose a payment method on the checkout page before the order is placed; the page shows a demo QR image (no external Pay now video link); Continue places the order. The public storefront checkout marks required fields with a red `*` and requires a payment screenshot upload (JPG/PNG/WEBP, max 5 MB) saved with the order | Must |
| FR-25 | Show a styled error page for 404, 403 and 409 instead of raw JSON | Should |
| FR-26 | Top bar location menu: use the device location or pick a place on a map, then show the place name | Should |
| FR-27 | Heart button on each dish: fills when tapped, top bar heart shows the count and opens the favorites page | Should |
| FR-28 | Show a demo amount sold under each dish name | Could |
| FR-29 | Restaurant bar between the banner and the dishes, scrolls left to right | Could |
| FR-30 | Set a password for a new account or replace a forgotten one with a username or email and a new password, with no verification | Should |
| FR-31 | Save favorites per account in the database; guest favorites move to the account on login | Should |
| FR-32 | Put the lines of a past order back in the cart; skip unavailable items | Should |
| FR-33 | Collect a delivery phone and address at checkout, store them with the order and show them | Should |
| FR-34 | Show an order only to its owner or the admin; require a CSRF token on POST; rate limit failed logins | Must |
| FR-35 | Apply a demo promo code (SAVE5 or FREESHIP) on the checkout page and show the discount in the summary and on the order page | Should |
| FR-36 | Let the admin set an order status (Order placed, Preparing, Delivering, Arrived) and show the steps to the customer | Should |
| FR-37 | Show a fixed cart bar with item count and total on phone screens when the cart has items | Should |
| FR-38 | Let a signed-in customer write one review per dish with 1 to 5 stars and a comment; the dish rating is the review average | Should |
| FR-39 | Offer three calorie goal presets and show one meal tip under the calorie counter | Could |
| FR-40 | Show a Recommended for you row with reasons to a signed-in customer on the menu home page | Should |
| FR-41 | Give a restaurant owner account its own restaurant page: its dishes, hide/show for those dishes, the orders that contain them, and a status change to Preparing or Delivering | Should |
| FR-42 | Give a delivery account the list of Delivering orders and a Mark arrived action that sets the status to Arrived | Should |
| FR-43 | Let a restaurant owner edit the restaurant profile: name, cuisine, profile photo, delivery time and distance, shown on the menu strip | Should |
| FR-44 | Let a restaurant owner add a dish for sale to its own restaurant with a name, category, description, price, calories, tags, photo, delivery time and distance | Should |
| FR-45 | Let a restaurant owner edit the details of a dish that belongs to its own restaurant; another restaurant's dish gets 404 | Should |

### 3.1 Usability requirements

FR-01 … FR-05 are the browse → cart path and must remain operable without
training: one obvious action per screen, quantities editable in place. Browsing
and search need no account; adding to the cart prompts for a login, which is one
extra step and is stated on the page. FR-19 is a usability requirement in
functional clothing - a suggestion without a reason is not actionable, so the
reason is rendered with every recommendation.

### 3.2 Performance requirements

FR-01, FR-02 and FR-03 are the rendered pages measured against NFR-01 (menu page
under 200 ms). Recommendation queries (FR-10 … FR-13) run inside the item and cart
requests and must not push either page over that target; measured values are in
`docs/performance.md`.

### 3.3 Supportability requirements

FR-18 gives staff the only operational control needed in this release: hiding a
dish. FR-21 makes that control admin-only. FR-14 and FR-15 produce the record that
support questions are answered from (what was ordered, when, for how much).

### 3.4 Security requirements

FR-16 is a security requirement as much as a correctness one: the client may not
determine the price or the calories. The session stores item ids and quantities
only, and checkout re-reads every price from the database, so a tampered cart
cannot change what is paid. FR-20 and FR-21 add the identity layer: passwords are
PBKDF2 hashes, the session holds only the user id and role, and the admin routes
check that role on the server. FR-34 adds order ownership checks (another account
gets 404), a per-session CSRF token on every POST form and a rate limit on
failed password logins (see `docs/requirements.md`). FR-41 and FR-42 extend the
role checks: the owner page needs the `owner` role and acts on the owner's own
dishes and orders only; the delivery page needs the `delivery` role and moves
only a Delivering order to Arrived. FR-43 to FR-45 let an owner edit only its own restaurant
profile and its own dishes; another restaurant's dish gets 404.

### 3.5 Interface requirements

The public site is the storefront (`app/storefront/`, hash routes, localStorage
cart); the staff dashboards are server-rendered Jinja pages with one stylesheet.
Mobile layout is a single column below 560 px (NFR-03). Dish photos are
decorative, and the app has no CDN dependency; only the storefront needs
JavaScript.

### 3.6 Assumptions and constraints

- "Personalised" means co-occurrence on the order history plus tag overlap from
  the customer's own past orders; there is no learned model (rationale in report
  Ch. 3 and Ch. 5).
- Accounts are local to this application and keyed by a username or email
  address, stored in lower-case. There is no verification step: a new identifier
  creates the account at `POST /api/login`.
  Recommendation quality still depends on how much history that account has
  (FR-11).
- Recommendation reasons are constrained to three fixed strings so they can be
  asserted in tests.

## 4.0 Compliance requirements

No statutory or regulatory obligation applies to this prototype. Personal data is
limited to the username or email used to log in and a session cookie; no payment
data is processed. If the system were deployed commercially, data-protection and
consumer-protection obligations (and a privacy notice) would apply, and the admin
account would need a real password before it could hold real orders.

### 4.1 Assumptions and constraints

- Login and password reset send no code and do no verification: a new username
  or email creates an account, and an existing one must match its password.
- The system must not be presented as handling payments, because it does not.

## Appendix A: References

| Document name | Description | Location |
|---|---|---|
| `docs/requirements.md` | Full FR/NFR set with priorities and stack decisions | repository |
| `docs/rtm.md` | Requirement → code → test traceability | repository |
| `docs/erd.md` | Data model | repository |
| Course sheet (Project Practicum I) | Required features: recommendation, calorie counter | course materials |

## Appendix B: Key terms

| Term | Definition |
|---|---|
| Cart | The set of chosen item ids and quantities held in the browser localStorage by the storefront |
| Order | A persisted record of a cart at checkout, with money and calorie totals |
| Co-occurrence | Count of past orders that contained both a cart item and a candidate item |
| Calorie target | The customer's daily energy budget, clamped to 500–6000 kcal |
| Reason | The single signal that produced a recommendation, shown in the UI |
