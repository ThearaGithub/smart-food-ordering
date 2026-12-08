# Team roles and responsibilities

The project rubric scores role clarity, task–skill fit, a backup plan (bus factor)
and proof of work. This page is the artefact for those criteria.

> **Proposed split.** The assignment below is a starting point: if a name does not
> match who actually did the work, swap it. The rubric compares this table with the
> commit history, so the table and the history must agree.

## Members

Khon Sotheara · Chea Sela · Khann Udomviak · Theng Sivcheng (Group 06, DSE Year 3
Semester 1)

## Roles

| Role | Owner | Responsibility | Where the work is visible |
|---|---|---|---|
| Project manager / integrator | Khon Sotheara | scope, schedule, merges, report assembly | merge commits, PR descriptions |
| Backend and data | Chea Sela | `app/db.py`, `app/config.py`, schema, seed, migrations | commits touching `app/db.py` |
| Features (recommendation, calories) | Khann Udomviak | `app/recommend.py`, cart and checkout logic | commits touching `recommend.py`, `main.py` |
| Frontend and design | Theng Sivcheng | templates, `style.css`, banner, mobile layout | commits touching `app/templates`, `app/static` |
| QA, testing and CI | Khann Udomviak (tests), Chea Sela (coverage gate) | test suite, coverage gate, smoke and benchmark scripts | commits touching `tests/`, `scripts/`, `.github/` |
| Deployment and operations | Theng Sivcheng (Render), Khon Sotheara (probe, docs) | environments, probe, runbook | `docs/environments.md`, `render.yaml`, workflow files |

## Right person for the task

Each area was assigned to the member who had the relevant prior course:
backend and data to the database course, frontend to the web course, QA to the
testing course, deployment to the systems course. Where a task was done by someone
outside their area, the pull request that contains it says so.

## Backup plan (bus factor)

Target: at least two people able to cover every key task. Coverage today:

| Key task | Primary | Backup | Evidence the backup can do it |
|---|---|---|---|
| Run the system locally | Khon Sotheara | Theng Sivcheng | `README.md` quick start, used by the backup |
| Change the schema safely | Chea Sela | Khann Udomviak | `db._migrate()` documented; additive change landed by the backup |
| Recommendation logic | Khann Udomviak | Chea Sela | `tests/test_recommend.py` describes the behaviour without the author |
| Test and CI maintenance | Khann Udomviak | Khon Sotheara | workflow edits made by the backup |
| Deploy and roll back | Theng Sivcheng | Khon Sotheara | `docs/environments.md` checklist |
| Run a usability session | Khon Sotheara | Theng Sivcheng | `docs/usability/facilitator-guide.md` is written for a second person |

The weakest link is the usability session: the facilitator script exists precisely
so that a second person can run it without the first.

## Communication

- Weekly meeting; decisions recorded in `docs/` rather than in chat.
- Every change arrives through a pull request whose description states what
  changed, why, and how it was verified; CI must be green before merge.
- Anything the report quotes (response times, coverage, environments) comes from a
  document in `docs/` that was written when the number was produced.

## Proof of work

The commit history is the evidence: each area above maps to merged pull requests,
and the descriptions show what was verified. `docs/rtm.md` links requirements to
the tests that prove them, which is the strongest available evidence that the work
described here was actually done.
