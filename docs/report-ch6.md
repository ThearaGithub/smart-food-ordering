# Chapter 6 — Conclusion

## 6.1 Summary of the study

The project took two requirements fixed by the course sheet — a personalised food
recommendation and a food calorie counter — and built an ordering system in which
both are properties of one flow rather than separate features. Chapter 1 set out the
problem (a menu that tells a customer neither what they might want nor what an order
costs them in energy) and eight objectives; Chapter 2 established that the relevant
research is mature on recommendation and on calorie tracking, and that the gap is
integration and evidence rather than algorithmic novelty; Chapter 3 described the
design that follows from that — a server-rendered FastAPI application over SQLite,
with a signed-cookie cart, integer money and calories, three explicit recommendation
signals combined by a maximum over weighted scores, and a three-stage deployment
pipeline; Chapter 4 reported what that produced: 19 functional and 10 non-functional
requirements implemented and traced, 70 automated tests at 99% line coverage with a
coverage gate in CI, a measured p95 response time of 6.1 ms at rest against a 200 ms
target, and a deployed instance that completes an order from outside the process.

The work was carried out in twenty weeks across five stages, with the shop closed at
each stage boundary so that the next stage began from something that ran.

## 6.2 Conclusions drawn

Four conclusions are worth stating separately from the results.

**Integration, not novelty, was the achievable contribution.** A recommender on
sixteen dishes cannot beat published accuracy figures, and attempting to would have
produced a weaker system. What could be done well — and was — is placing
recommendation and calorie accounting inside an ordering flow where both are
computed from data the flow already has, and then demonstrating that with tests, a
measurement and a live deployment.

**Explainability is an architectural constraint, not a caption.** Requiring one
readable reason per suggestion ruled out the better-ranking weighted sum and the
latent-factor models, because neither can say *why* in a sentence a customer can act
on. The system is slightly less accurate by construction and reliably explainable,
which is the trade the requirements asked for.

**Measurement must be aimed at the system, not at the harness.** The first benchmark
indicated a breached performance target; measuring the application's own handler time
showed roughly 4 ms of work and two genuine defects instead. The methodological
conclusion — that a client-side timer can be the slowest component in the
measurement, and that reporting its number as the system's number is a common and
specific error — is transferable beyond this project.

**"Done" has to be defined outside the repository.** Local tests passing is not the
same claim as a deployed service completing a customer's order. Defining acceptance
as a scripted order against the live instance is what turned deployment from a step
in the plan into evidence, and it caught the class of failure that a local run cannot
show: a process that is up but not working.

One objective remains unmet: the System Usability Scale score. The instrument,
protocol, facilitator script and scorer are complete and the eight sessions have not
been run, so no score is claimed. That is a stated gap, not an omission.

## 6.3 Future works

Ordered by value per unit of effort, not by ambition.

1. **Run the SUS sessions** (8 participants, about 90 minutes total). This converts
   the only unmeasured objective into data and, if the mean falls below 85, produces
   a prioritised fix list from the facilitator's hesitation notes.
2. **Accounts, or at least an identity that survives a cleared session**, so order
   history belongs to a person. This also upgrades the history-based recommendation
   signal (FR-11) from a demonstration to real personalisation.
3. **A managed database in UAT and production** with a migration step, which removes
   the ephemeral-disk limitation and makes the deployment defensible beyond a demo.
4. **Offline evaluation of the recommender** — precision@k and catalogue coverage —
   on a larger collected or synthetic order history, before considering a learned
   ranker. Without such a measurement, adding machine learning would be a change of
   architecture with nothing to justify it.
5. **Admin authentication and an audit trail**, a prerequisite for any real
   deployment, since the admin screen is currently unauthenticated and marked
   *Could*.
6. **An accessibility pass against WCAG 2.2 AA**: the late colour system improves
   hierarchy but has not been contrast-audited, and the decorative 3D banner must
   remain `aria-hidden`.
7. **Khmer localisation**, a content and typography task rather than a framework one,
   which would materially affect the intended users.
8. **Operational depth**: structured logs, request metrics, alert routing to a real
   channel, and a staging environment promoted by the same pipeline.
