# Monitoring and alerts

Three cheap layers, all runnable without an account.

## 1. Health endpoint

`GET /health` checks the process *and* the database:

```json
{"status": "ok", "env": "uat", "database": "ok", "items": 16}
```

A database error answers **503** with `"status":"degraded"`, which is what Render's
health check and the probe scripts key on. Covered by
`tests/test_environment.py::test_health_reports_the_environment_and_seeded_menu`
and `::test_health_returns_503_when_the_database_fails`.

## 2. Access log

Every request logs one line to stdout:

```
2026-12-07 11:16:26,037 INFO smartfood GET /health 200 11.8ms
```

The host keeps stdout, so a slow page or a burst of 5xx is visible in the Render
log stream without adding a logging service.

## 3. Probe and alert

`scripts/monitor.py` probes `/health`, appends one JSON line per check to
`logs/monitor.jsonl`, and posts an alert when the probe fails.

```bash
# one shot - exits 1 if the app is down, so CI can gate on it
python scripts/monitor.py --url https://smart-food-ordering-uat.onrender.com/health

# watch every 60 s and alert a Telegram chat
python scripts/monitor.py \
  --url https://smart-food-ordering-uat.onrender.com/health \
  --interval 60 \
  --webhook "https://api.telegram.org/bot<token>/sendMessage?chat_id=<chat id>"
```

The webhook body is `{"text": "..."}` - the shape both Telegram and Discord's
`/slack`-style endpoints accept. `.github/workflows/monitor.yml` runs the same
script every 30 minutes against the URL in the repository variable
`UAT_URL`; the job skips itself while that variable is unset, and turns red (and
emails the group) when the probe fails. `UAT_URL` is set to
`https://smart-food-ordering-uat.onrender.com`, and the first scheduled-equivalent
run against it logged
`{"ok": true, "status": 200, "latency_ms": 212.7, "attempts": 1}` (run 47759632983).

### Sleeping instances are not outages

A free Render instance stops when idle and takes around a minute to answer its
first request again. The workflow therefore calls the probe with
`--timeout 90 --retries 2 --retry-delay 20`: three attempts, a minute apart at
most, and only a run where every attempt failed alerts. Each log line carries
`"attempts"`, so a wake-up (`attempts: 2`) is distinguishable from a real outage
when the log is read later.

### Acceptance test, not just liveness

`/health` says the process and database are alive. `scripts/smoke_uat.py` says a
customer can actually order:

```bash
python scripts/smoke_uat.py --url https://smart-food-ordering-uat.onrender.com
```

It runs the menu → SMS login → cart → checkout → order-page journey against the
deployed URL and exits 1 on the first broken step, printing the server's own
`X-Response-Time-ms` per page. The **UAT smoke** workflow (Actions → UAT smoke →
Run workflow) runs it in CI after a deploy; it is manual on purpose, because each
run writes a demo phone account and one order.

### What is not monitored

- No metrics dashboard or tracing: three people maintain this, and an
  unreviewed Grafana stack is worse than a probe that someone reads.
- No alert on slow-but-successful responses. `scripts/bench.py` covers that on
  demand; see `performance.md`.
