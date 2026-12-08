# Chapter 5 — Discussion and Conclusion

## 5.1 Objectives revisited

| # | Objective | Outcome |
|---|---|---|
| O1 | Requirements with priority | **Met.** 19 FR and 10 NFR, MoSCoW-prioritised, traced in `docs/rtm.md` |
| O2 | Personalised, always-available, explained recommendation | **Met.** three signals with explicit fallbacks; every suggestion carries its reason |
| O3 | Calorie counter for items, cart and order against a target | **Met.** per-item kcal, order total, two-way comparison with a clamped 500–6000 target |
| O4 | Trustworthy totals | **Met.** recomputed from the database at checkout, asserted by test |
| O5 | Automated verification with a gate in CI | **Met.** 70 tests, 99% line coverage, CI fails below 80% |
| O6 | Measured, not asserted, performance | **Met.** server-side p50 3.9 ms / p95 6.1 ms at rest; p95 75.9 ms at concurrency 20 — all under the 200 ms target |
| O7 | Deployed and externally accepted | **Met.** UAT live on Render, `/health` reports `env: uat`, acceptance smoke 10/10 |
| O8 | SUS usability score | **Not met.** Instrument, protocol and scorer are complete; the eight sessions have not been run, so no score is claimed |

One of eight objectives is unmet, and it is the only one that depends on other
people's time rather than on work in the repository. That distinction matters for
how the result should be read: everything that could be established by building,
testing, measuring and deploying the system has been, and the one open item is
evidence that requires participants.

## 5.2 What the results mean

**The graded features are integrated, not bolted on.** Both features are properties
of the ordering flow rather than separate pages: calories accumulate because the
cart already knows quantities, and recommendations are computed because the cart
already knows what the customer is considering. This is the structural reason the
system can demonstrate both features in a single two-minute walkthrough, and it is
what "personalised recommendation" and "food calorie counter" require in practice.

**Explainability shaped the algorithm, not just the interface.** Because every
suggestion must carry one readable reason, the three signals are combined with a
maximum over weighted scores rather than a sum. A sum ranks well but produces
suggestions whose reason is genuinely ambiguous ("a bit of everything"); the maximum
is slightly less accurate by construction and unambiguously explainable, which is
the trade the requirements (FR-19) ask for.

**Measurement corrected a conclusion.** The first benchmark suggested the
performance target was breached at 182 ms p95. Measuring the application's own time
showed ~4 ms of handler work and exposed two real defects — a connection opened and
never closed on every render, and a category query repeated per page — whose fix is
worth ~0.7 ms. The lesson, recorded in `docs/performance.md`, is methodological: a
harness can be the slowest component, and reporting the harness's number as the
system's number is a specific, common error.

**Deployment changed what "done" means.** "Done" was redefined from "the tests
pass" to "the deployed instance completes an order through its own forms". That
acceptance test (`scripts/smoke_uat.py`) is the only evidence in the project that
cannot be produced by a local run, and it found what a local run cannot: the
difference between a process that has started and a service that works.

**The free hosting tier imposes a real constraint.** Render's free plan rebuilds and
re-seeds the database on each deploy or restart. Test orders therefore do not
survive a deployment. For a demonstration environment this is acceptable and is
documented; for a production system it means the persistence layer has to move to a
managed database, which is a design consequence, not a deployment detail.

## 5.3 Relation to the literature

**Recommendation.** The system implements the item-based, implicit-feedback,
top-N formulation described by [Sarwar et al. (2001)](report-ch2.md#references) and
[Linden et al. (2003)](report-ch2.md#references) — with one difference that the
literature makes easy to overlook: there is no similarity matrix. With twelve
historical orders, the co-occurrence count *is* the similarity, and precomputing it
would add machinery without adding signal. The decision to explain every
suggestion follows [Herlocker et al. (2000)](report-ch2.md#references), and the
three explicit fallbacks correspond to the cold-start strategies surveyed in
[Ricci et al. (2015)](report-ch2.md#references). What is not implemented is the
latent-factor family ([Koren et al., 2009](report-ch2.md#references)): it needs a
denser interaction matrix than a sixteen-dish menu can produce, and its factors are
not directly presentable as a reason.

**Calorie awareness.** The design follows the empirical finding that food logging
fails on effort and on judgemental feedback ([Cordeiro et al.,
2015](report-ch2.md#references); [Choe et al., 2014](report-ch2.md#references)):
nothing is logged, calories are a by-product of ordering, and the target comparison
is phrased in both directions rather than as a warning. This is a design response to
published failure modes, which is a stronger justification than "it seemed
convenient".

**Usability.** The instrument and threshold come from [Brooke
(1996)](report-ch2.md#references) and [Bangor et al. (2008)](report-ch2.md#references),
and the protocol respects the methodological caution in §2.3 — post-task
administration with eight outside participants. The honest position in this report
is that the *design* was informed by usability literature and the *measurement* is
absent.

**Architecture.** The choice of a server-rendered monolith over a separate API and
SPA follows the reasoning in §2.4 and the discussion of single-node persistence in
[Kleppmann (2017)](report-ch2.md#references). It is a smaller solution than the
literature's default for interactive products, and it is justified by the audience:
a system that a grader, a supervisor or a teammate can run with one command.

## 5.4 Limitations

These are limitations of the delivered system, not of the report's honesty about it.

1. **No usability score.** The single largest gap. Without eight participants there
   is no evidence of perceived usability, and the rubric's 85 threshold remains
   untested. Everything else in the evaluation is machine-verifiable; this is not.
2. **Identity is a browser, not a person.** Without accounts, order history and the
   history-based recommendation signal follow the signed cookie. Clearing cookies
   loses the history; a shared laptop merges two people's orders.
3. **Small demonstration corpus.** Twelve historical orders and five customers make
   co-occurrence demonstrable and make its accuracy unmeasurable. No offline
   evaluation (precision@k, recall@k) is reported, because with this corpus any such
   number would describe the seed data rather than the algorithm.
4. **Ephemeral persistence in UAT.** Re-seeding on restart means the deployed
   instance is a demo, not a service with data continuity.
5. **The admin screen is unauthenticated.** Documented and deliberate (FR-18,
   *Could*), but it means nothing in the system should be deployed publicly with
   real data behind it.
6. **Thin operational surface.** There is a health endpoint, a scheduled probe and
   a webhook path that is tested but has never been fired at a real chat. There are
   no metrics, no tracing and no structured logs beyond the access log.
7. **Performance is single-node.** NFR-01 is met on a laptop and on the free
   instance; neither number predicts behaviour with a real catalogue, many
   concurrent users, or a database that is not local.
8. **The decorative 3D and photography add a runtime dependency for appearance
   only.** They are built to degrade, but a blocked CDN or missing WebGL changes
   what the demo looks like, which is a risk worth stating because the demo is
   graded.

## 5.5 Future work

Ordered by value per unit of effort, not by ambition:

1. **Run the SUS sessions** (8 participants, 90 minutes total). This converts the
   only unmeasured objective into data and, if the mean is below 85, produces a
   prioritised fix list from the hesitation notes.
2. **Accounts, or at least an identity cookie that survives a cleared session**, so
   history belongs to a person. This also upgrades FR-11 from a demonstration to a
   real personalisation signal.
3. **Managed database in UAT/Prod** (PostgreSQL via a managed provider) with a
   migration step, which removes the ephemeral-disk limitation and makes the
   deployment defensible beyond a demo.
4. **Offline evaluation of the recommender** on a larger synthetic or collected
   order history — precision@k and coverage — before considering a learned ranker.
   Without this, adding machine learning would be a change of architecture without
   a measurement to justify it.
5. **Admin authentication and audit trail**, which is a prerequisite for any real
   deployment (FR-18 currently *Could*).
6. **Accessibility pass** against WCAG 2.2 AA: the colour system introduced late in
   the project improves hierarchy but has not been contrast-audited, and the 3D
   banner is purely decorative and must stay `aria-hidden`.
7. **Khmer localisation**, which is a content and typography task rather than a
   framework one, and would materially affect the intended users.
8. **Operational depth**: structured logs, request metrics, alert routing to a real
   channel, and a staging environment promoted by the same pipeline.

## 5.6 Conclusion

Group 06 delivered a working food ordering system in which personalised
recommendation and calorie counting are first-class, tested features rather than
demonstrations. The two features the course sheet fixes are implemented with
explicit fallbacks and stated reasons, the ordering flow around them cannot forge a
total, and the whole system is traceable from requirement to test to deployment.

The evidence is stronger than the usual project submission in one specific way: the
claim "it works" is backed by 70 automated tests at 99% coverage, a coverage gate in
CI, a measured response time against a stated target, and an acceptance test that
places a real order against the deployed instance from outside the process. The
evidence is weaker in one specific and stated way: usability was designed for but
not measured, so the System Usability Scale score — and therefore the rubric's
usability mark — remains outstanding work with a fixed protocol and a prepared
scorer.

Stated that way, the project is a system that meets its functional and
non-functional requirements with verifiable evidence, and one evaluation activity
short of complete.
