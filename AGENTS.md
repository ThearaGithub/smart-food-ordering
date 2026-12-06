# AGENTS.md — smart-food-ordering (this folder only)

Rules here apply to this repository and nothing else. The lakehouse project (`PP/Data Lakehouse/`) and the practicum's assessment files (`PP/Project Practicum I/*.docx|xlsx`) are separate: never edit them from here, never carry their Docker/Vault rules into this repo.

## What this is

Project Practicum I, **Group 06: Smart Food Ordering System** — a web application. Required features are fixed by the course sheet: **personalized recommendation** and a **food calories counter**. The topic is not negotiable.

Status: **no application code yet.** Only the README and empty `docs/`, `app/`. Treat every "requirement" as a plan, not a fact — nothing runs, nothing is tested. Do not describe features as working.

## First open decision

The stack is undecided (web framework, database, hosting). Decide it with the group, write the choice into `README.md` under "Planned product", then build. Do not silently pick one in a session — the report's Ch. 3 has to justify the choice.

## Git

- `git pull --ff-only` before editing; if a push is rejected, pull and rebase. **Never force-push `main`.**
- **No AI attribution in commit messages:** no `Co-Authored-By`, no "Generated with ..." line, no emoji signature.
- Commit in small, explained steps. The assessment scores "proof of work: commits and docs match roles", so the history should show the group's work, not one burst.
- `.env`, `*.db`, `node_modules/`, `.venv/` are ignored; keep secrets and local data out of history.

## What gets graded (and what teams skip)

- **Functional requirement completion** is the heaviest Project criterion: track every requirement as built / partial / missing, and keep the traceability matrix in `docs/` current as code lands.
- **Application of tools** wants a Dev/UAT/PROD pipeline, build success ≥ 95%, automated tests, and monitoring. Add these as the app grows, not at the end.
- **ERD** must be clear and normalised to 3NF; **code coverage ≥ 80%**; usability and responsiveness are scored.
- Report and slides follow the course templates; the report's Ch. 4 needs real results from the running app.

## Reviewing others

Group 6 grades **Group 04** (Intelligent University Room Booking, LLM chatbot) and **Group 07** (Khmer word segmentation, BiLSTM) with the same rubric. Their code is theirs — review it, do not rewrite it.
