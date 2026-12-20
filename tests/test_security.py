import logging
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, llm
from app.logging_utils import RedactionFilter
from app.main import app
from app.ratelimit import rate_limiter

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    rate_limiter.reset()
    yield
    rate_limiter.reset()


def _fake_llm_ok(captured_messages: list[str] | None = None):
    def handler(**kwargs):
        if captured_messages is not None:
            captured_messages.append(kwargs["messages"][-1]["content"])
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="OK")],
        )

    return SimpleNamespace(messages=SimpleNamespace(create=handler))


def test_21st_request_returns_429_with_retry_after(monkeypatch) -> None:
    monkeypatch.setattr(llm, "client", _fake_llm_ok())

    for _ in range(20):
        resp = client.post(
            "/chat",
            headers={"X-User-Id": "rate_user_a"},
            json={"message": "Hello", "history": []},
        )
        assert resp.status_code == 200

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "rate_user_a"},
        json={"message": "Hello again", "history": []},
    )
    assert resp.status_code == 429
    body = resp.json()
    assert body["error"] == "rate_limited"
    assert isinstance(body["retry_after_s"], int)
    assert int(resp.headers["Retry-After"]) >= 1


def test_different_customer_not_affected_by_other_limit(monkeypatch) -> None:
    monkeypatch.setattr(llm, "client", _fake_llm_ok())

    for _ in range(20):
        resp = client.post(
            "/chat",
            headers={"X-User-Id": "rate_user_1"},
            json={"message": "Hello", "history": []},
        )
        assert resp.status_code == 200

    blocked = client.post(
        "/chat",
        headers={"X-User-Id": "rate_user_1"},
        json={"message": "Blocked", "history": []},
    )
    assert blocked.status_code == 429

    other = client.post(
        "/chat",
        headers={"X-User-Id": "rate_user_2"},
        json={"message": "Allowed", "history": []},
    )
    assert other.status_code == 200


def test_disallowed_origin_gets_no_cors_header(monkeypatch) -> None:
    monkeypatch.setattr(config, "CORS_ALLOWED_ORIGINS", ["https://shop.example"])
    resp = client.get("/health", headers={"Origin": "https://evil.example"})
    assert resp.status_code == 200
    assert "Access-Control-Allow-Origin" not in resp.headers


def test_allowed_origin_echoes_exact_origin_not_wildcard(monkeypatch) -> None:
    monkeypatch.setattr(config, "CORS_ALLOWED_ORIGINS", ["https://shop.example"])
    resp = client.get("/health", headers={"Origin": "https://shop.example"})
    assert resp.status_code == 200
    assert resp.headers.get("Access-Control-Allow-Origin") == "https://shop.example"
    assert resp.headers.get("Access-Control-Allow-Origin") != "*"


def test_security_headers_present_on_root_and_chat(monkeypatch) -> None:
    monkeypatch.setattr(llm, "client", _fake_llm_ok())

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert root_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert root_resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert root_resp.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in root_resp.headers

    chat_resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hello", "history": []},
    )
    assert chat_resp.status_code == 200
    assert chat_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert chat_resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert chat_resp.headers.get("X-Frame-Options") == "DENY"


def test_control_characters_removed_from_message(monkeypatch) -> None:
    captured: list[str] = []
    monkeypatch.setattr(llm, "client", _fake_llm_ok(captured))

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hello\x00\x07\x1f\tworld\n!", "history": []},
    )
    assert resp.status_code == 200
    assert captured == ["Hello\tworld\n!"]


def test_log_filter_masks_email_phone_and_api_key() -> None:
    filt = RedactionFilter()
    record = logging.LogRecord(
        name="shopdemo.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Contact %s or %s with key %s",
        args=("alice@example.com", "9876543210", "sk-ant-test123456"),
        exc_info=None,
    )
    assert filt.filter(record) is True
    rendered = record.getMessage()
    assert "alice@example.com" not in rendered
    assert "9876543210" not in rendered
    assert "sk-ant-test123456" not in rendered
    assert "[REDACTED_EMAIL]" in rendered
    assert "[REDACTED_PHONE]" in rendered
    assert "[REDACTED_KEY]" in rendered


def test_unknown_route_returns_404_with_error_shape() -> None:
    resp = client.get("/nonexistent-endpoint")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"] == "not_found"
    assert "detail" in body
