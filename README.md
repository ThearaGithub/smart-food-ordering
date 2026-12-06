# Smart Food Ordering System

Project Practicum I (DSE Year 3, Semester 1) — **Group 06**.

A web application where customers browse a menu, order food, and get suggestions, with a calorie counter for the items they order.

## Status

Planning stage. No application code yet — this repository currently holds the project definition and the checklist the assessment is scored against. The topic, category and required features are fixed by the course's Grader/Marker sheet.

## Scope (as registered)

| | |
|---|---|
| Project title | Smart Food Ordering System |
| Category | Web Application |
| Required features | Personalized recommendation; food calories counter |
| Reviewed by | Group 01 and Group 07 |
| We review | Group 04 (Intelligent University Room Booking, LLM chatbot), Group 07 (Khmer word segmentation, BiLSTM) |

## Planned product

- **Customer:** menu browsing and search, item detail with calories, cart, checkout, order status.
- **Recommendation:** suggestions from order history and item tags (e.g. "customers who ordered this also ordered…"), with a cold-start fallback to popular items.
- **Calorie counter:** per item and per order total, with a daily target.
- **Admin:** manage menu items, prices, availability and orders.

Not yet decided: stack, hosting, database. That is the first group decision, and it is recorded here before any code is written.

## Deliverables

- [ ] Application meeting the functional requirements documented in this repo
- [ ] Functional and non-functional requirement documents (course templates)
- [ ] Requirements traceability matrix
- [ ] ERD, normalised to 3NF
- [ ] Automated tests plus a Dev/UAT/PROD pipeline
- [ ] Final report in the RUPP template (6 chapters, IEEE references)
- [ ] Presentation slides
- [ ] Peer reviews of Group 04 and Group 07

## Assessment weighting

**Project (five criteria, 20% each):** functional requirement completion, application of tools (how far the Dev/UAT/PROD pipeline goes), innovation, teamwork, clarity of output.

**Report:** methodology and tools 30%, results 20%, introduction 15%, discussion and conclusion 15%, literature review 10%, formatting 10%.

**Presentation (five criteria, 20% each):** technical substance, structure, visuals, demo and delivery, Q&A.

The detailed rubric scores things teams usually skip: build success ≥ 95%, code coverage ≥ 80%, automated tests, monitoring and alerts, version-control branching, ERD clarity, requirement traceability, usability score, and a "bus factor" of three or more people able to cover each task.

## Layout

```text
README.md                      this file
docs/                          requirements, ERD, traceability, report drafts
app/                           application code (to be created)
```

## Team

Group 06 — Khon Sotheara, Khann Udomvirak, Chea Sela, Theng Sivchheng.
