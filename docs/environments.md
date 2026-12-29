# Environments: Dev / UAT / Prod

One codebase, three stages, selected by a single variable `FOOD_ENV`. Everything
that differs lives in `app/config.py`; routes never check the environment.

| | **Dev** | **UAT** | **Prod** |
|---|---|---|---|
| Who uses it | the group, on a laptop | reviewers and usability participants | (not released yet) |
| `FOOD_ENV` | `dev` | `uat` | `prod` |
| Database | Supabase PostgreSQL when `DATABASE_URL` is set, else `data/food-dev.db` | Supabase PostgreSQL when `DATABASE_URL` is set, else `data/food-uat.db` | Supabase PostgreSQL when `DATABASE_URL` is set, else `data/food-prod.db` |
| Seed data | demo menu, 14-store/80-dish storefront catalogue and 12 historical orders | same demo seed, disposable | **would** be real data; never seeded by hand |
| `SECRET_KEY` | fallback key is allowed | fallback key is allowed | **required** - startup fails without it |
| Session cookie `Secure` | off | off (plain HTTP on the laptop) | on (`SESSION_HTTPS_ONLY=1`) |
| `--reload` | on | off | off |
| Where it runs | `localhost:8000` | Render web service, free plan - <https://smart-food-ordering-uat.onrender.com> | Render standard plan |

Set `DATABASE_URL` in the host or shell to the Supabase PostgreSQL connection
string, and the app uses PostgreSQL through psycopg instead of the SQLite file.
Unset it for local demos and for `pytest`, which always runs on a temporary SQLite
database.

A database file per stage means a UAT test order can never appear in the data you
demo, and rebuilding one stage (`python -c "from app import db; db.init_db(force=True)"`)
does not touch the others. Do not run that command against the Supabase URL unless
you really want to drop and re-seed its tables.

## Run each stage locally

```bash
# Dev - the default
./run.sh                       # or: FOOD_ENV=dev python -m uvicorn app.main:app --reload --port 8000

# UAT replica - same build settings as the deployed service, separate database
FOOD_ENV=uat SECRET_KEY=local-uat-key python -m uvicorn app.main:app --port 8001

# Prod smoke test - refuses to start without a real key, Secure cookies
FOOD_ENV=prod SECRET_KEY=... python -m uvicorn app.main:app --port 8002
```

`GET /health` answers `{"status":"ok","env":"uat",...}` so you can always tell
which stage a URL is.

## Deploying UAT (Render)

**Done on 2026-12-07.** The Blueprint `smart-food-ordering` was imported from
`ThearaGithub/smart-food-ordering` (branch `main`) and created the service
`smart-food-ordering-uat` (id `srv-dcb4h72vcj2c73c1ia30`), live at
<https://smart-food-ordering-uat.onrender.com>.

`docs/deploy.md` is the step-by-step runbook; this is the summary. `render.yaml`
in the repository root defines the service, and the import creates:

- `smart-food-ordering-uat`, branch `main`, start command
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- `FOOD_ENV=uat`, `SECRET_KEY` generated and stored by Render
- health check path `/health`, so a broken build is not promoted

Then verify it from the outside instead of trusting the dashboard:

```bash
python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com
```

That walks one order through health → menu → cart → checkout → order page and
exits non-zero if any step is broken. `gh variable set UAT_URL --body <url>` turns
on the 30-minute probe so the same URL is watched afterwards.

Note the free plan's filesystem is ephemeral: without `DATABASE_URL` the SQLite
file is rebuilt and re-seeded on each deploy or restart. To keep data across
restarts, add `DATABASE_URL` to the Render environment with the Supabase
connection string. The schema and demo seed are created on first start.

## Promotion

`main` is what UAT runs. Promotion to Prod is a tag plus a Render deploy hook;
nothing is edited by hand on a server:

1. PR into `main`, CI green (tests, coverage gate, app serves).
2. Render rebuilds UAT from `main`; `/health` must return `ok`.
3. Tag `vX.Y.Z`, trigger the Prod deploy, check `/health` for `"env":"prod"`.
