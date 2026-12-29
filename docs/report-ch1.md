# Chapter 1: Introduction

## 1.1 Background to the Study

Ordering food is now mostly a software interaction: a customer reads a menu on a
screen, builds a basket, and pays without speaking to anyone. Small food
businesses in Phnom Penh have followed their customers online, but usually with a
Facebook page and a price list rather than an ordering system. The result is a
conversation in the comments, a total calculated by hand, and no record of what was
actually ordered.

Two changes make a small ordering system worth building rather than buying. First,
the menu is a database, so it can be searched, filtered and counted; a printed
menu cannot answer "which of these is under 500 calories?". Second, customers
increasingly care about what they eat. Calorie and nutrition tracking has moved
from specialist apps into mainstream use, and the research on it is consistent
about one thing: the barrier is not missing information, it is the effort of
entering it ([1]; [2]).
An ordering system is in an unusually good position to remove that effort, because
the customer is already choosing individual dishes and quantities - the data a
calorie counter needs is a by-product of ordering.

The same is true of recommendations. A menu of sixteen dishes is browsable, but a
customer who does not know what they want benefits from "other people who ordered
this also ordered that". Recommendation is the most heavily researched part of
applied machine learning ([3]), yet almost all of it
assumes large interaction datasets and a training pipeline. A menu with a few dozen
historical orders does not support that, which is why the recommendation in this
project is built from co-occurrence and tag overlap rather than a learned model,
and why every suggestion carries a readable reason.

This project is the Project Practicum I deliverable for Group 06 of the Department
of Software Engineering (DSE), Royal University of Phnom Penh (RUPP). The course
sheet fixes two features that carry most of the marks: a **personalised
recommendation** and a **food calorie counter**. Everything else in the system
exists to make those two features meaningful - a menu to recommend from, a cart
whose calories can be counted, and a checkout that produces the order the counter
describes.

## 1.2 Problem Statement

A customer choosing a meal on a phone faces three questions that a paper menu
answers badly:

1. **What is on offer that fits what I want?** A flat list does not filter by
   category, tag or calorie value.
2. **How much is this, in money and in calories, before I commit?** Without a
   running total the customer either over-orders or gives up.
3. **What should I pick?** With no guidance, most customers re-order the same
   dish, and the business loses the chance to surface anything else.

The business side has its own problem: without a system, orders are transcribed,
totals are recomputed, and there is no reliable record of demand per dish.

The system described in this report addresses the first three directly and the
fourth incidentally, through an order history and a staff view. It does **not**
process online payments or track a live delivery; the payment method is a recorded
choice and order status is moved by hand. Those parts are out of scope and listed
as such in `docs/requirements.md`.

## 1.3 Aim and Objectives of the Study

**General objective.** Design, implement, test and deploy a web-based food
ordering system that recommends dishes to a customer and counts the calories of
the whole order, with evidence that it works.

**Specific objectives.**

| # | Objective | How it is evidenced |
|---|---|---|
| O1 | Capture requirements for the two graded features and the ordering flow around them, with priorities | 45 functional and 10 non-functional requirements, MoSCoW prioritised (`docs/requirements.md`) |
| O2 | Implement a recommendation feature that is personalised, always available, and explains itself | three signals with fallbacks, reason shown per suggestion (`app/recommend.py`, `tests/test_recommend.py`) |
| O3 | Implement a calorie counter for items, carts and orders against a daily target | per-item kcal, cart total, target comparison (`tests/test_cart.py`) |
| O4 | Make the totals trustworthy | prices and calories recomputed from the database at checkout (`tests/test_checkout.py`) |
| O5 | Verify quality with automated tests and a coverage gate in CI | 178 tests, 95% line coverage, GitHub Actions gate at 80% |
| O6 | Measure the non-functional targets rather than assert them | benchmark of the menu page against the 200 ms target (`docs/performance.md`) |
| O7 | Deploy to a UAT environment and accept it from the outside | Render deployment, `/health`, `scripts/smoke_uat.py` 10/10 |
| O8 | Evaluate usability with the System Usability Scale | instrument and scoring script prepared (`docs/usability/`); data collection outstanding |

## 1.4 Rationale of the Study

- **For the customer**, the cost of knowing what an order contains in money and
  calories drops to zero, because it is computed while they shop.
- **For a small vendor**, the system replaces a comment thread with a record: which
  dishes sell, what an order is worth, when it was placed.
- **For the group**, the project is a worked example of the engineering the course
  assesses: requirements with traceability, a justified architecture, automated
  tests, measured performance, a deployment that is verified from outside, and a
  usability evaluation rather than an opinion about usability.

## 1.5 Limitation and Scope

**In scope.** A server-rendered web application with: a public storefront served
at `/` (the old `/menu` address redirects there) with a database-backed catalogue
of 14 stores and 80 dishes, 20 category shortcuts, dish pages, search, a New tab
right of Free Delivery that shows seeded and admin-added new dishes, a light
theme by default with a saved dark option, a cart with money and calorie totals
and an editable daily calorie target, checkout with red required-field markers and
a required payment screenshot upload box, username/email and password login
through the backend API, and role-aware profile links for admin, owner and
delivery accounts. The backend ordering app at `/staff/shop` carries sixteen Cambodian
dishes, photos, category filtering and a sort rail, personalised recommendations
with stated reasons, delivery details and demo promo codes, account-based order
history and reviews. The admin dashboard uses the storefront look, is limited to
the admin role, and covers orders, status controls, dish availability, order and
revenue charts, and add/edit/delete controls for shop and storefront dishes; owner
and delivery roles have their own pages, and owners can edit dishes. Dev, UAT and
production configurations come from one codebase, with a health endpoint, a
scheduled probe, and an automated acceptance test against the deployed instance.

**Out of scope.** Online payment processing, live delivery tracking, a live
kitchen status board, multi-language content, password reset by email or SMS,
backups and any learned machine learning model. The admin, owner and delivery screens require
their respective roles; the seeded demo accounts are documented in the README and
must be changed in a real deployment.

**Beyond the course sheet.** The menu carries a photographic hero banner with an
interactive 3D model of the same dish, and dish photos throughout. These are
presentation work, not graded features, and are built so that the application
still works completely without them: the photo is plain HTML, and the 3D viewer
fails back to it.

**Limitations.** The evaluation is single-node: performance is measured on one
laptop and on a free Render instance, not under production load. The
recommendation quality cannot be measured with twelve historical orders, and
usability is not yet measured with real participants. UAT storage is ephemeral
unless `DATABASE_URL` points at Supabase PostgreSQL, and there is no backup or
recovery procedure yet.
## 1.6 Approach

The work followed a lightweight incremental process rather than a single
waterfall pass, because the two graded features interact with the ordering flow and
the requirements sheet left the details of that flow open. Requirements were
written first and given identifiers, so that every later decision could point at
one. Implementation proceeded in vertical slices - menu, then cart and calories,
then recommendations, then checkout and history, then environments and deployment
- each slice ending in tests. Each change reached `main` through a branch and a
pull request whose CI run had to pass before merge, and the deployed UAT instance
was re-checked after every merge that touched the application.

The architecture is deliberately the smallest one that satisfies the requirements:
FastAPI with Jinja templates, PostgreSQL on Supabase (SQLite for tests) for
storage, and a signed cookie for the session cart. There is no frontend build step and no ORM, so the whole system can
be read, reproduced and explained in the report - which is part of what the
assessment asks for.

## 1.7 Structure of the Study

- **Chapter 2** reviews the literature this system draws on: recommender systems
  and their explainability, calorie tracking, usability evaluation, and the web
  and data architecture choices.
- **Chapter 3** describes the methodology: requirements engineering, architecture,
  data model, algorithms, testing and measurement methods, deployment and the
  usability protocol.
- **Chapter 4** reports results: what was built, functional and non-functional
  results, the deployed instance, and the gaps that remain.
- **Chapter 5** discusses those results against the objectives and the literature,
  states the challenges and findings, and reports the limitations honestly.
- **Chapter 6** closes the report: a summary of the study, the conclusions drawn,
  and future work.

