# Chapter 2 — Literature Review

> **Note to the group.** The sources below are real, published works and are cited
> by author and year in the text. Before submission, check each entry against a
> library or publisher copy for edition, page range and DOI, and reformat the list
> to the RUPP template. Add any local (Cambodian) studies your supervisor expects;
> none are invented here.

This chapter reviews four bodies of work that the system depends on:
recommendation algorithms and their explainability, calorie awareness in food
software, usability evaluation with the System Usability Scale, and the
architecture and process choices behind a small web application. It ends by
stating what this project borrows, what it deliberately rejects, and where the gap
it fills actually lies.

## 2.1 Recommender systems

### 2.1.1 The three families

Recommender systems are usually described in three families
([Ricci, Rokach & Shapira, 2015](#references)):

- **Content-based** filtering recommends items similar to what a user liked
  before, using item attributes. It needs no other users, but it cannot surprise
  the user and it depends entirely on how good the attributes are.
- **Collaborative filtering (CF)** uses the behaviour of many users: "people who
  chose this also chose that". It needs no item attributes, but it needs
  interactions, and it degrades when a new user or a new item has none.
- **Hybrid** systems combine the two, most often to patch the cold-start hole on
  either side.

The two features of CF that matter for a small system are that it requires **no
domain knowledge** — no chef has to tag every dish with 30 attributes — and that
its output is **easy to explain** in the language of the interface: "customers who
ordered this also ordered that".

### 2.1.2 Collaborative filtering in practice

The item-to-item formulation of CF ([Sarwar et al., 2001](#references)) computes
similarity between *items* rather than users, from the co-occurrence of items in
user baskets. Amazon's published account of its production recommender
([Linden, Smith & York, 2003](#references)) reports that this item-based approach
scaled better than user-based neighbourhoods and produced recommendations that
customers could understand. Its core computation is exactly the one a small shop
can afford: count how often item *j* appears in the same basket as item *i*, and
normalise.

Latent-factor models take a different route, factorising a user–item matrix into
low-dimensional vectors ([Koren, Bell & Volinsky, 2009](#references)). They win
accuracy benchmarks where the matrix is dense, but they need orders of magnitude
more interactions than a sixteen-dish menu will ever see, and the resulting factors
are not directly interpretable.

The survey by [Schafer et al. (2007)](#references) is useful for a second reason:
it separates the *rating* problem from the *top-N* problem. A shop does not ask for
a predicted rating; it asks which three dishes to put in a strip under the cart.
Top-N recommendation from implicit feedback (an order is a signal, a non-order is
not) is a different and, for this purpose, easier problem.

### 2.1.3 Cold start and the explanation requirement

Every CF system has to answer "what do I show when I know nothing?" The standard
answers are popularity, recency, or content similarity
([Ricci et al., 2015](#references)). For a cart-based recommender there are
actually three different "nothing" cases, and this project treats them separately:
no cart (nothing to base co-occurrence on), a cart but no history for this
customer, and a customer with history but no co-occurrence match. Each has its own
fallback, which is why the recommendation component in this system returns a
*reason* with every item rather than a bare list.

Explanations are not decoration in the research either. [Herlocker, Konstan &
Riedl (2000)](#references) showed that explaining collaborative filtering
recommendations changes acceptance, and that explanatory styles differ in how much
they persuade. For a course assessment this has a practical consequence: the reason
string is part of the feature, not a tooltip added afterwards.

### 2.1.4 What a small system should take from this

Taken together, the literature suggests a system of this size should:

1. use **item-based co-occurrence** on baskets, because that is the computation
   whose cost scales with the catalogue rather than with the user population;
2. treat **implicit feedback** (orders) as the signal, which is all a shop
   actually records;
3. **fall back explicitly** and visibly rather than returning an empty strip;
4. **state the reason**, because explainability is part of what makes a
   recommendation usable.

That is precisely the design adopted in `app/recommend.py` (§3.5).

## 2.2 Calorie awareness in food software

Nutrition tracking research is dominated by a finding that is uncomfortable for
app designers: people abandon food journals because logging is laborious and
because the feedback is judgemental rather than useful
([Cordeiro et al., 2015](#references)). Studies of "quantified self" practice
similarly find that self-tracking survives when the data is captured
automatically or as a by-product of something the user already wanted to do
([Choe et al., 2014](#references)).

Ordering is a by-product-rich activity: the customer already selects a dish and a
quantity, which is exactly the input a calorie calculation needs. The design
consequence is to **compute rather than ask**: the system never shows a "log your
meal" form. Calories appear on the menu, accumulate in the cart, and are compared
with a target the customer sets once.

A second consequence concerns presentation. Research on nutrition interfaces
repeatedly notes that a number without a frame of reference is not actionable, and
that over-target messaging can feel punitive. This project therefore shows both
directions explicitly — "1050 kcal left of your 1500 kcal target" and, when it
happens, how far over the order goes — instead of a red warning, and the target is
capped at 6000 kcal so a typo cannot silently distort the display.

## 2.3 Usability evaluation

Usability is defined in ISO 9241-11 as the extent to which a system can be used by
specified users to achieve specified goals with effectiveness, efficiency and
satisfaction ([ISO, 2018](#references)). Nielsen's engineering treatment
([Nielsen, 1994](#references)) supplies both the definition and the practical
instruments — heuristic evaluation and user testing — that most course projects
copy.

The System Usability Scale ([Brooke, 1996](#references)) is the instrument used
here: ten statements, five-point agreement, alternating positive and negative,
scored to a single 0–100 number by a fixed formula. Its advantages for a student
project are that it is short enough to administer in ten minutes, it is free, and
it is comparable — [Bangor, Kortum & Miller (2008)](#references) analysed a large
corpus and concluded that a score above 85 corresponds to "excellent" on their
adjective scale. That is the origin of the rubric's 85 threshold.

Two methodological cautions from the same literature are relevant. SUS is a
*post-test* instrument: it measures the impression after tasks, so a score without
tasks is meaningless. And the recommended sample for a stable estimate is around
eight to twelve respondents, which is why the protocol in `docs/usability/` targets
eight participants outside the group rather than a handful of teammates.

## 2.4 Architecture and data

FastAPI is a modern Python framework built on ASGI, type hints and Pydantic
validation; its documentation positions it for APIs first and mounted applications
second. For this project the relevant property is that a synchronous endpoint,
a Jinja template and a static file mount can live in one process, which keeps the
whole system reproducible with `python -m uvicorn app.main:app` and no build step
([NFR-08](requirements.md)).

The architectural alternative — a single-page frontend calling a JSON API — is well
described in the wider literature on service-oriented design
([Fowler, 2002](#references)). It is the right default when the client is a
product in itself, but it doubles the surface a grader has to reproduce, and it
moves rendering cost to the user's device. This project keeps rendering on the
server and uses JavaScript only as decoration (§3.3), which is a deliberate
trade-off, not an oversight.

Persistence choices are discussed at length in [Kleppmann (2017)](#references),
including the observation that SQLite is a legitimate database for single-node
workloads and a poor fit for anything needing concurrent writers across hosts. The
requirement here is a menu of sixteen rows, an order history and a demo — SQLite
fits, provided the deployment accepts that its disk is ephemeral (§3.9).

Fielding's REST dissertation ([Fielding, 2000](#references)) underpins the resource
naming used throughout: `/items/{id}`, `/cart`, `/orders/{id}`. Even a
server-rendered application benefits from resources that mean something, because
it makes the acceptance test (`scripts/smoke_uat.py`) readable.

## 2.5 Process, quality and delivery

Software engineering textbooks converge on the same process skeleton: elicitation,
specification, design, implementation, verification, maintenance
([Sommerville, 2016](#references); [Pressman & Maxim, 2020](#references)). What
differs between projects is how much of it is written down and whether it is
executable.

Two ideas from practice shaped this project more than any textbook chapter. The
first is **traceability**: for every requirement, the artefact that satisfies it
and the test that checks it. Here that is `docs/rtm.md`, and the rule applied
throughout is that a feature without a test row is not done.

The second is **continuous integration as the definition of green**
([Fowler, 2006](#references); [Humble & Farley, 2010](#references)). Every change in
this repository reached `main` through a pull request whose GitHub Actions run had
to pass a test suite, a coverage gate and a smoke start of the application. The
value is not the badge; it is that "it works" stopped being an opinion.

Requirements prioritisation used MoSCoW, which
[Sommerville (2016)](#references) presents as a way to make scope negotiable
without losing the intent of a requirement. Its practical effect here is visible in
`docs/requirements.md`: seven requirements are *Should* or *Could*, and they are
still traceable, rather than being quietly dropped.

## 2.6 Synthesis and the gap this project addresses

Three conclusions follow from the review.

1. **Recommendation for a small catalogue should be item-based, implicit and
   explained.** The literature supports each of those choices individually; this
   project combines them in a system small enough to demonstrate live, with a
   reason string per suggestion.
2. **Calorie awareness should be computed from an activity the user already
   performs.** Food-journaling research explains why asking users to log meals
   fails; ordering is the activity that already produces the data.
3. **Usability must be measured, not asserted.** The 85 threshold has a published
   basis, and a SUS score without administered tasks is not evidence.

The gap is not algorithmic novelty — this is a deliberately conventional
recommender on a small dataset. The gap is **integration and evidence**: a complete
ordering flow where recommendation and calorie counting are first-class, tested
features, with a deployed instance, measured response times, traceable
requirements and a prepared usability instrument. That is what Chapters 3 and 4
describe.

## References

- Bangor, A., Kortum, P. T., & Miller, J. T. (2008). An empirical evaluation of the System Usability Scale. *International Journal of Human–Computer Interaction, 24*(6), 574–594.
- Brooke, J. (1996). SUS: A quick and dirty usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), *Usability Evaluation in Industry*. Taylor & Francis.
- Choe, E. K., Lee, N. B., Lee, B., Pratt, W., & Kientz, J. A. (2014). Understanding quantified-selfers' practices in collecting and exploring personal data. *Proceedings of CHI '14*.
- Cordeiro, F., Epstein, D. A., Thomaz, E., Bales, E., Jagannathan, A. K., Abowd, G. D., & Fogarty, J. (2015). Barriers and negative nudges: Exploring challenges in food journaling. *Proceedings of CHI '15*.
- Fielding, R. T. (2000). *Architectural Styles and the Design of Network-based Software Architectures* (Doctoral dissertation). University of California, Irvine.
- Fowler, M. (2002). *Patterns of Enterprise Application Architecture*. Addison-Wesley.
- Fowler, M. (2006). *Continuous Integration*. martinfowler.com.
- Herlocker, J. L., Konstan, J. A., & Riedl, J. (2000). Explaining collaborative filtering recommendations. *Proceedings of CSCW '00*.
- Humble, J., & Farley, D. (2010). *Continuous Delivery*. Addison-Wesley.
- International Organization for Standardization. (2018). *ISO 9241-11: Ergonomics of human–system interaction — Part 11: Usability: Definitions and concepts*.
- Kleppmann, M. (2017). *Designing Data-Intensive Applications*. O'Reilly Media.
- Koren, Y., Bell, R., & Volinsky, C. (2009). Matrix factorization techniques for recommender systems. *Computer, 42*(8), 30–37.
- Linden, G., Smith, B., & York, J. (2003). Amazon.com recommendations: Item-to-item collaborative filtering. *IEEE Internet Computing, 7*(1), 76–80.
- Nielsen, J. (1994). *Usability Engineering*. Morgan Kaufmann.
- Pressman, R. S., & Maxim, B. R. (2020). *Software Engineering: A Practitioner's Approach* (9th ed.). McGraw-Hill.
- Ricci, F., Rokach, L., & Shapira, B. (Eds.). (2015). *Recommender Systems Handbook* (2nd ed.). Springer.
- Sarwar, B., Karypis, G., Konstan, J., & Riedl, J. (2001). Item-based collaborative filtering recommendation algorithms. *Proceedings of WWW '01*.
- Schafer, J. B., Frankowski, D., Herlocker, J., & Sen, S. (2007). Collaborative filtering recommender systems. In P. Brusilovsky, A. Kobsa, & W. Nejdl (Eds.), *The Adaptive Web* (LNCS 4321). Springer.
- Sommerville, I. (2016). *Software Engineering* (10th ed.). Pearson.
