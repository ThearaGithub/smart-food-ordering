from app import sms


def test_normalize_phone_strips_spaces_and_keeps_the_plus():
    assert sms.normalize_phone(" +855 12-345-678 ") == "+85512345678"
    assert sms.normalize_phone("00 855 12 345 678") == "+85512345678"
    assert sms.normalize_phone("(012) 345.678") == "012345678"
    assert sms.normalize_phone("12") == ""
    assert sms.normalize_phone("abc12345678") == ""


def test_demo_mode_logs_the_code_and_returns_false(monkeypatch, caplog):
    monkeypatch.delenv("SENT_API_KEY", raising=False)
    monkeypatch.delenv("SENT_PROJECT_ID", raising=False)
    sent = sms.send_code("012345678", "123456")
    assert sent is False
    assert "123456" in caplog.text


def test_configured_provider_posts_the_code(monkeypatch):
    monkeypatch.setenv("SENT_API_KEY", "key-1")
    monkeypatch.setenv("SENT_PROJECT_ID", "project-1")
    monkeypatch.setenv("SENT_API_URL", "https://sms.example/messages")
    calls = []

    class Response:
        def raise_for_status(self):
            pass

    def fake_post(url, headers, json, timeout):
        calls.append((url, headers, json, timeout))
        return Response()

    monkeypatch.setattr("app.sms.httpx.post", fake_post)
    assert sms.send_code("012345678", "654321") is True
    url, headers, body, timeout = calls[0]
    assert url == "https://sms.example/messages"
    assert headers["Authorization"] == "Bearer key-1"
    assert body["project_id"] == "project-1"
    assert body["to"] == "012345678"
    assert "654321" in body["body"]
    assert timeout == 10
