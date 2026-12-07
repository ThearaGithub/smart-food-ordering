"""Poll the app's /health endpoint and alert when it stops answering.

One shot for CI, or a loop for watching a deployed stage:

    python scripts/monitor.py --url http://127.0.0.1:8000/health
    python scripts/monitor.py --url https://uat.example/health --interval 60 \
        --webhook https://api.telegram.org/bot<token>/sendMessage?chat_id=<id>

Every result is written as one JSON line to stdout and to --log (default
logs/monitor.jsonl). A failed check also posts an alert to --webhook when given,
and sets the exit status to 1 so a scheduled job turns red.

--retries covers a sleeping host: Render's free plan stops an idle instance, and
the first request after that waits for it to boot (~60 s). Only a run where every
attempt failed counts as an outage, and only the last attempt is logged.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def check(url: str, timeout: float) -> dict:
    """Request one probe; return a result record instead of raising."""
    started = time.perf_counter()
    record = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "url": url,
        "ok": False,
        "status": None,
        "latency_ms": None,
        "detail": "",
    }
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
            record["status"] = response.status
    except urllib.error.HTTPError as exc:
        record["status"] = exc.code
        record["detail"] = exc.read().decode("utf-8", "replace")[:200]
    except (urllib.error.URLError, OSError) as exc:
        record["detail"] = str(exc)
    else:
        record["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            record["detail"] = "response was not JSON"
        else:
            record["ok"] = response.status == 200 and payload.get("status") == "ok"
            record["detail"] = payload.get("status", "")
    return record


def alert(webhook: str, record: dict, timeout: float) -> bool:
    """POST the failure to the webhook; True when it was accepted."""
    message = (
        f"[smart-food-ordering] health check FAILED\n"
        f"{record['at']}  {record['url']}\n"
        f"status={record['status']}  {record['detail']}"
    )
    request = urllib.request.Request(
        webhook,
        data=json.dumps({"text": message}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, OSError):
        return False


def probe(url: str, timeout: float, retries: int, retry_delay: float) -> dict:
    """One check, retried while the host may still be waking up.

    Only the last attempt is returned: a cool-off on a free instance is not an
    outage, and one record per check keeps the log readable.
    """
    for attempt in range(retries + 1):
        record = check(url, timeout)
        if record["ok"] or attempt == retries:
            record["attempts"] = attempt + 1
            return record
        print(f"attempt {attempt + 1} failed ({record['detail'] or record['status']}); retrying",
              file=sys.stderr, flush=True)
        time.sleep(retry_delay)
    raise AssertionError("unreachable")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://127.0.0.1:8000/health")
    parser.add_argument("--interval", type=float, default=0, help="seconds; 0 = one shot")
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--retries", type=int, default=0,
                        help="extra attempts before a check counts as failed")
    parser.add_argument("--retry-delay", type=float, default=20.0,
                        help="seconds between attempts (a free instance needs ~60)")
    parser.add_argument("--log", type=Path, default=Path("logs/monitor.jsonl"))
    parser.add_argument("--webhook", default="", help="alert URL (Telegram/Discord style)")
    args = parser.parse_args(argv)

    args.log.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    while True:
        record = probe(args.url, args.timeout, max(0, args.retries), args.retry_delay)
        line = json.dumps(record)
        print(line, flush=True)
        with args.log.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
        if not record["ok"]:
            failures += 1
            if args.webhook and alert(args.webhook, record, args.timeout):
                print("alert sent", file=sys.stderr, flush=True)
            else:
                print("alert NOT sent", file=sys.stderr, flush=True)
        if args.interval <= 0:
            return 0 if record["ok"] else 1
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
