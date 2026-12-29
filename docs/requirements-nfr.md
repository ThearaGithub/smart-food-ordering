# Non-Functional Requirements - Smart Food Ordering System

Structure follows `Non-FunctionalRequirementsTemplate.docx`: document history,
an introduction, an overview of the five requirement fields, referenced
documents, then one five-field block per requirement - **Scenario, Requirement,
Constraints, Verification Method, Notes** - grouped by category (Performance,
Security, Compatibility, Maintainability, Operational), and Appendix A.

Each block keeps its original ID (`NFR-xx`) so `docs/rtm.md` still traces it, with
the template's group ID in front.

## Document history

| Date | Version | Revision description | Author |
|---|---|---|---|
| 2026-11-24 | 0.1 | Initial NFR set | Group 06 |
| 2026-12-07 | 1.0 | Targets fixed after the first measurement; verification methods named | Group 06 |
| 2026-12-22 | 1.1 | Updated metrics; aligned section structure with the template | Group 06 |
| 2026-12-29 | 1.2 | Re-measured suite: 177 tests, 94% coverage; noted the storefront catalogue in the NFR-01 and NFR-02 scenarios | Group 06 |

## 1. Introduction

This document specifies the non-functional requirements for the Smart Food
Ordering System. The requirements were elicited from the project scope and the
course sheet, then analysed and formatted into a standard structure so that each
one can be verified.

## 2. Overview

Each non-functional requirement in this document consists of five fields:

| Field | Content |
|---|---|
| **Scenario** | Who or what initiates the scenario, the event, and the system conditions. |
| **Requirement** | The measurable quality the system shall possess. |
| **Constraints** | Limitations and boundaries that apply to the scenario or requirement. |
| **Verification Method** | How the requirement is tested or verified. |
| **Notes** | Additional context, measurements, or known gaps. |

## 3. Referenced Documents

- ISO/IEC/IEEE 24765 - systems and software engineering vocabulary.
- ISO 9241-11:2018 - usability definitions (used for NFR-04).
- `docs/performance.md` - measurement method and results for NFR-01.
- `docs/environments.md` - stage configuration for NFR-10.

## 4. Non-functional Requirements

### 4.1 Performance

#### NF-PU-01 (NFR-01) - Menu page response time

| Field | Content |
|---|---|
| **Scenario** | A customer opens the menu on the demo laptop with the seeded backend menu (16 dishes, 12 historical orders); the storefront catalogue has 14 stores and 80 dishes in the same database. The application is in normal operation, one process, local SQLite, and the browser is the only client. Load is applied at concurrency 1, 5 and 20. |
| **Requirement** | The menu page shall respond in under 200 ms, measured as time inside the application, for at least 95% of requests at concurrency up to 20. |
| **Constraints** | Network time and browser rendering are outside the measurement; the figure reported is the application's own `X-Response-Time-ms` header. A free cloud instance adds a network hop and is reported separately, not counted against this requirement. |
| **Verification Method** | `python scripts/bench.py --url http://127.0.0.1:8000 --requests 100 --concurrency 1|5|20`, which reads the response-time header and prints p50/p95/max per endpoint. Results recorded in `docs/performance.md`. |
| **Notes** | Measured p50 1.4 ms / p95 1.6 ms at rest; p95 65.3 ms at concurrency 20. The first attempt measured client wall-clock and appeared to breach the target - see the note in `docs/performance.md`. |

---

### 4.2 Security

#### NF-SA-01 (NFR-07) - No secret in the repository

| Field | Content |
|---|---|
| **Scenario** | A developer runs the application in any of the three stages, and the repository is public. Another party reads the repository. |
| **Requirement** | The session-signing secret shall never be read from a file in the repository; it shall come from the process environment, and `FOOD_ENV=prod` shall refuse to start when it is absent. |
| **Constraints** | Development and UAT may use a documented fallback so the app starts with one command; production may not. Cookie `Secure` and `HttpOnly` flags are set in production only. |
| **Verification Method** | Code review of `app/config.py` (`secret_key()`, `https_only()`); `tests/test_environment.py` asserts prod raises without the variable; `git grep` for the fallback value in tracked files returns nothing; `.env` and `*.db` are gitignored. |
| **Notes** | There is no `.env` loader by design, so a deployment cannot silently inherit a developer's file. |

#### NF-SE-01 (NFR-06) - Money and calories are exact

| Field | Content |
|---|---|
| **Scenario** | A customer adds items, changes quantities and checks out; totals are displayed and stored. |
| **Requirement** | Money shall be stored and computed in integer cents and calories in integer kcal; no floating-point value shall be used for either. |
| **Constraints** | Values are formatted for display only (`money` filter); the database columns are `INTEGER` with `CHECK` constraints. |
| **Verification Method** | Schema review (`app/db.py`); `tests/test_cart.py` and `tests/test_checkout.py` assert exact integer totals at boundary quantities. |
| **Notes** | Eliminates rounding disagreement between page and database. |

---

### 4.3 Compatibility

#### NF-CB-01 (NFR-03) - Usable on a phone

| Field | Content |
|---|---|
| **Scenario** | A customer opens the deployed UAT URL on a 390×844 viewport in Chrome, and on a desktop viewport. |
| **Requirement** | The layout shall remain usable below 560 px: single column, navigation intact without a hamburger, calorie badge on the item line, no horizontal scrolling. |
| **Constraints** | Verified in an emulated viewport, not on physical phones. Decorative content (3D banner) may be reduced or absent; ordering must be unaffected. |
| **Verification Method** | Screenshots at 1280×900 and 390×844 (`docs/screenshots/menu-desktop.png`, `menu-mobile.png`); manual pass recorded in report Ch. 4. |
| **Notes** | Accessibility (contrast, focus order) has not been audited; stated as a limitation. |

#### NF-CB-02 (NFR-10) - Same code, three stages

| Field | Content |
|---|---|
| **Scenario** | The same commit is started with `FOOD_ENV` set to `dev`, `uat` or `prod` on a developer machine and on the host. |
| **Requirement** | Stage-specific settings (database path, secret policy, cookie policy) shall be selected by one variable, with no code change and no stage-specific branch in a route. |
| **Constraints** | Only configuration differs; behaviour must be identical. Production cookie policy assumes HTTPS. |
| **Verification Method** | `tests/test_environment.py` starts each stage and asserts the database path, the prod secret requirement and the cookie flags; `docs/environments.md` records the matrix; the deployed instance reports `env: uat` from `/health`. |
| **Notes** | Dev/UAT share a documented fallback secret; prod does not. |

---

### 4.4 Maintainability

#### NF-MT-01 (NFR-02) - Automated tests gate the build

| Field | Content |
|---|---|
| **Scenario** | A change is pushed to a branch and a pull request is opened against `main`. |
| **Requirement** | The pipeline shall run the full test suite on every push and pull request, and shall fail when line coverage of `app/` falls below 80%. |
| **Constraints** | CI runs Python 3.13 (container) while developers may run 3.14 locally; code must stay 3.13-compatible. Tests must not depend on `data/*.db`. |
| **Verification Method** | `.github/workflows/ci.yml` (`pytest --cov=app --cov-fail-under=80`) then a smoke start that requests `/`; run history on the pull requests. |
| **Notes** | Current state: 177 tests, 94% coverage (1418 statements, 79 missed), suite about 20 seconds in the current Linux environment. |

#### NF-MT-02 (NFR-05) - Normalised data

| Field | Content |
|---|---|
| **Scenario** | A reviewer inspects the schema while adding a feature that touches orders. |
| **Requirement** | The schema shall be in third normal form, with every departure documented and justified. |
| **Constraints** | `order_items` deliberately snapshots unit price and calories at checkout so history is immutable; `items.tags` is a comma-separated string used only for search. |
| **Verification Method** | `docs/erd.md` - ERD plus the 1NF/2NF/3NF argument and the named deviation; schema review in `app/db.py`. |
| **Notes** | Normalising `tags` into `item_tags` is the first change on the roadmap. |

#### NF-MT-03 (NFR-08) - Starts with one command, no manual setup

| Field | Content |
|---|---|
| **Scenario** | A reviewer clones the repository on a clean machine and starts the application. |
| **Requirement** | The application shall create its schema and seed data on first start and serve the menu without any manual database step. |
| **Constraints** | Requires Python and the packages in `requirements.txt`; no ORM, no migration tool, no frontend build. `DATABASE_URL` is optional: without it a local SQLite file is used. |
| **Verification Method** | `python -m uvicorn app.main:app` against a fresh `data/` directory; CI does the same and curls `/`; `./run.sh` automates it on Linux. |
| **Notes** | Schema changes after first start are handled by the additive `db._migrate()`. |

---

### 4.5 Operational

#### NF-OP-01 (NFR-04) - Usable without training

| Field | Content |
|---|---|
| **Scenario** | A first-time participant who has not seen the system is asked to complete three tasks on the deployed instance: find a spicy dish and add it, check an order against a 1,500 kcal target, place the order and state the total. |
| **Requirement** | Each task shall be completable without instruction beyond the task wording, and the System Usability Scale score shall reach 85 or above. |
| **Constraints** | Post-test administration of SUS is required; eight participants outside the group; the score may not be reported from fewer than eight valid responses. |
| **Verification Method** | `docs/usability/README.md` (protocol, tasks, statements), `docs/usability/facilitator-guide.md` (session script), `python scripts/sus_score.py docs/usability/responses.csv` (standard formula, mean and SD). |
| **Notes** | **Not yet measured.** Instrument and scorer are complete; no participants have been run, so no score is claimed anywhere in this project. |

#### NF-OP-02 (NFR-09) - Failure is noticed without a user reporting it

| Field | Content |
|---|---|
| **Scenario** | The deployed UAT instance fails or sleeps: either the process is down, or the database is unavailable while the process is up. No user reports it. |
| **Requirement** | A scheduled probe shall detect the failure within 30 minutes and raise an alert; the health endpoint shall report database state, not just process liveness, and return 503 when degraded. |
| **Constraints** | Free-tier instances sleep, so a single failed attempt is never treated as an outage: the probe retries (timeout 90 s, 2 retries, 20 s apart). Network time is excluded from latency figures. |
| **Verification Method** | `GET /health` returns `{status, env, database, items}`; `.github/workflows/monitor.yml` runs every 30 minutes; `tests/test_scripts.py` covers the probe's success and failure paths; the failure path posts to `ALERT_WEBHOOK` when set. |
| **Notes** | The alert path is tested but has never been fired at a real chat, because no webhook URL is configured. Stated as a gap. |

## Appendix A: Considerations

This is a custom implementation, so all non-functional requirement categories
apply. The design assumes a single host and one database (Supabase PostgreSQL in
deployment, SQLite for tests); a commercial deployment would still need backups,
HTTPS-only cookies, email verification, and a privacy notice. Accessibility and contrast have not been audited,
and usability has not yet been measured with real participants.
