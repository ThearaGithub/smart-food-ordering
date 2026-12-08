# Team roles and responsibilities

The project rubric scores role clarity, task–skill fit, a backup plan (bus factor)
and proof of work. This page is the artefact for those criteria. **Names must be
filled in by the group before submission** — the rubric scores evidence that the
roles match the commit history, not the table alone.

## Roles

| Role | Owner | Responsibility | Where the work is visible |
|---|---|---|---|
| Project manager / integrator | `<<name>>` | scope, schedule, merges, report assembly | merge commits, PR reviews |
| Backend and data | `<<name>>` | `app/db.py`, `app/config.py`, schema, seed, migrations | commits touching `app/db.py` |
| Features (recommendation, calories) | `<<name>>` | `app/recommend.py`, cart and checkout logic | commits touching `recommend.py`, `main.py` |
| Frontend and design | `<<name>>` | templates, `style.css`, banner, mobile layout | commits touching `app/templates`, `app/static` |
| QA, testing and CI | `<<name>>` | test suite, coverage gate, smoke and benchmark scripts | commits touching `tests/`, `scripts/`, `.github/` |
| Deployment and operations | `<<name>>` | Render setup, environments, probe, documentation | `docs/environments.md`, `render.yaml`, workflow files |

## Right person for the task

Each area above was assigned to the member who had the relevant prior course
(backend/data to the database course, frontend to the web course, QA to the
testing course). If a task was done by someone outside their area, it is recorded
in the pull request that contains it.

## Backup plan (bus factor)

Target: at least two people able to cover every key task. Current coverage:

| Key task | Primary | Backup | Evidence the backup can do it |
|---|---|---|---|
| Run the system locally | `<<name>>` | `<<name>>` | `README.md` quick start, used by the backup |
| Change the schema safely | `<<name>>` | `<<name>>` | `db._migrate()` documented; additive change landed by the backup |
| Recommendation logic | `<<name>>` | `<<name>>` | tests in `tests/test_recommend.py` describe the behaviour |
| Test and CI maintenance | `<<name>>` | `<<name>>` | workflow edits by the backup |
| Deploy and roll back | `<<name>>` | `<<name>>` | `docs/environments.md` checklist |
| Run a usability session | `<<name>>` | `<<name>>` | `docs/usability/facilitator-guide.md` |

The weakest link is the usability session: the facilitator script exists precisely
so that a second person can run it without the first.

## Communication

- Weekly meeting, minutes in `<<location>>`.
- Every change arrives through a pull request whose description states what
  changed, why, and how it was verified; CI must be green before merge.
- Decisions that affect the report are recorded in `docs/` (`performance.md`,
  `environments.md`, `usability/`), so the report quotes documents rather than
  memory.

## Proof of work

The commit history is the evidence: each area above maps to a set of merged pull
requests, and the review comments show who reviewed what. `docs/rtm.md` links
requirements to the tests that prove them, which is the strongest available
evidence that the work described here was actually done.
