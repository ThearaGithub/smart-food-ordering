"""The usability scoring and monitoring helpers in scripts/."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from scripts import monitor, smoke_uat, sus_score


def answers(value: int) -> dict[str, int]:
    return {key: value for key in sus_score.QUESTIONS}


def test_a_straight_five_in_every_answer_is_a_neutral_50():
    # Odd questions add 4 each, even questions add 0: 20 * 2.5 = 50.
    assert sus_score.score_participant(answers(5)) == 50.0


def test_a_straight_one_in_every_answer_is_also_50():
    assert sus_score.score_participant(answers(1)) == 50.0


def test_mixed_answers_follow_the_sus_formula():
    mixed = {f"q{i}": (5 if i % 2 == 1 else 1) for i in range(1, 11)}
    assert sus_score.score_participant(mixed) == 100.0
    flipped = {f"q{i}": (1 if i % 2 == 1 else 5) for i in range(1, 11)}
    assert sus_score.score_participant(flipped) == 0.0


def test_answers_outside_the_scale_are_rejected():
    with pytest.raises(ValueError, match="outside the 1-5 scale"):
        sus_score.score_participant({**answers(3), "q4": 7})


def test_rows_and_summary():
    best = {f"q{i}": (5 if i % 2 == 1 else 1) for i in range(1, 11)}
    worst = {f"q{i}": (1 if i % 2 == 1 else 5) for i in range(1, 11)}
    rows = [{"participant": "P1", **best}, {"participant": "P2", **worst}]
    scored = sus_score.score_rows(rows)
    assert scored == [("P1", 100.0), ("P2", 0.0)]
    mean, deviation = sus_score.summarise([score for _, score in scored])
    assert mean == 50.0
    assert deviation == 50.0
    with pytest.raises(ValueError):
        sus_score.summarise([])


def test_main_scores_a_csv(tmp_path, capsys):
    path = tmp_path / "responses.csv"
    header = "participant," + ",".join(sus_score.QUESTIONS)
    path.write_text(f"{header}\nP1,5,1,5,1,5,1,5,1,5,1\n", encoding="utf-8")
    assert sus_score.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "mean SUS = 100.00" in out


def test_percentile_picks_from_the_sorted_sample():
    from scripts import bench

    assert bench.percentile([], 0.95) == 0.0
    assert bench.percentile([5.0], 0.95) == 5.0
    assert bench.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 0.5) == 3.0
    assert bench.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 0.95) == 5.0


def test_main_reports_an_empty_file(tmp_path, capsys):
    path = tmp_path / "empty.csv"
    path.write_text("participant,q1\n", encoding="utf-8")
    assert sus_score.main([str(path)]) == 1
    assert "no responses" in capsys.readouterr().err


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - stdlib naming
        body = json.dumps({"status": "ok"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture()
def live_health_url():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/health"
    server.shutdown()
    server.server_close()


def test_monitor_accepts_a_healthy_endpoint(live_health_url, tmp_path):
    log = tmp_path / "monitor.jsonl"
    assert monitor.main(["--url", live_health_url, "--log", str(log)]) == 0
    record = json.loads(log.read_text(encoding="utf-8").strip())
    assert record["ok"] is True
    assert record["status"] == 200


def test_monitor_fails_when_nothing_listens(tmp_path):
    log = tmp_path / "monitor.jsonl"
    # Port 9 (discard) is closed on a normal machine; nothing answers.
    assert monitor.main(["--url", "http://127.0.0.1:9/health", "--log", str(log)]) == 1
    record = json.loads(log.read_text(encoding="utf-8").strip())
    assert record["ok"] is False
    assert record["status"] is None


class _FlakyHandler(BaseHTTPRequestHandler):
    """A host that fails a few requests, then answers like a woken instance."""

    failures_left = 0

    def do_GET(self):  # noqa: N802 - stdlib naming
        healthy = _FlakyHandler.failures_left <= 0
        if not healthy:
            _FlakyHandler.failures_left -= 1
        body = json.dumps({"status": "ok" if healthy else "degraded"}).encode()
        self.send_response(200 if healthy else 503)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture()
def flaky_health_url():
    _FlakyHandler.failures_left = 0
    server = HTTPServer(("127.0.0.1", 0), _FlakyHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/health", _FlakyHandler
    server.shutdown()
    server.server_close()


def test_a_cold_instance_is_not_an_outage(flaky_health_url, tmp_path):
    # Render's free plan sleeps: the first request during the wake-up fails.
    url, handler = flaky_health_url
    handler.failures_left = 1
    log = tmp_path / "monitor.jsonl"
    code = monitor.main(
        ["--url", url, "--log", str(log), "--retries", "1", "--retry-delay", "0"]
    )
    assert code == 0
    lines = log.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1, "only the final attempt is logged"
    record = json.loads(lines[0])
    assert record["ok"] is True
    assert record["attempts"] == 2


def test_retries_run_out_and_the_probe_still_fails(flaky_health_url, tmp_path):
    url, handler = flaky_health_url
    handler.failures_left = 5
    log = tmp_path / "monitor.jsonl"
    code = monitor.main(
        ["--url", url, "--log", str(log), "--retries", "1", "--retry-delay", "0"]
    )
    assert code == 1
    record = json.loads(log.read_text(encoding="utf-8").strip().splitlines()[-1])
    assert record["ok"] is False
    assert record["attempts"] == 2


def test_smoke_test_needs_a_url(monkeypatch, capsys):
    monkeypatch.delenv("UAT_URL", raising=False)
    assert smoke_uat.main([]) == 2
    assert "no URL" in capsys.readouterr().err
