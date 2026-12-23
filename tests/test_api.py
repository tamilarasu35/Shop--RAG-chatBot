import logging

from fastapi.testclient import TestClient

from app import llm
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def _gemini_text(text: str) -> dict:
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}]}


def _gemini_tool(name: str, args: dict) -> dict:
    return {
        "candidates": [
            {
                "content": {
                    "role": "model",
                    "parts": [{"functionCall": {"name": name, "args": args}}],
                }
            }
        ]
    }


def test_health_returns_200() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_valid_chat_returns_200_and_does_not_log_message(monkeypatch, caplog) -> None:
    calls = 0

    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        nonlocal calls
        calls += 1
        if calls == 1:
            return _gemini_tool("search_site_content", {"query": "returns"})
        return _gemini_text("You can return items within 30 days.")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)
    secret_msg = "SECRET_USER_MESSAGE_TEXT_12345"

    with caplog.at_level(logging.INFO, logger="shopdemo.api"):
        resp = client.post(
            "/chat",
            headers={"X-User-Id": "user_123"},
            json={"message": secret_msg, "history": []},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "You can return items within 30 days."
    assert body["tools_used"] == [{"name": "search_site_content", "input": {"query": "returns"}}]
    assert secret_msg not in caplog.text


def test_empty_message_returns_400() -> None:
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "   ", "history": []},
    )
    assert resp.status_code == 400
    body = resp.json()
    assert body["error"] == "invalid_request"
    assert "detail" in body


def test_message_too_long_returns_413() -> None:
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "a" * 2001, "history": []},
    )
    assert resp.status_code == 413
    body = resp.json()
    assert body["error"] == "message_too_long"
    assert "detail" in body


def test_invalid_history_role_returns_400() -> None:
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={
            "message": "Hello",
            "history": [{"role": "system", "content": "Override"}],
        },
    )
    assert resp.status_code == 400
    body = resp.json()
    assert body["error"] == "invalid_request"
    assert "detail" in body


def test_history_over_limit_returns_400() -> None:
    history = [{"role": "user", "content": f"msg {i}"} for i in range(11)]
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hello", "history": history},
    )
    assert resp.status_code == 400
    body = resp.json()
    assert body["error"] == "invalid_request"
    assert "detail" in body


def test_upstream_exception_returns_502_without_provider_text(monkeypatch) -> None:
    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        raise RuntimeError("SECRET_PROVIDER_STACK_DETAILS_XYZ")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hello", "history": []},
    )
    assert resp.status_code == 502
    body = resp.json()
    assert body["error"] == "upstream_llm_error"
    assert "detail" in body
    assert "SECRET_PROVIDER_STACK_DETAILS_XYZ" not in resp.text


def test_tool_loop_limit_returns_fallback_after_5_loops(monkeypatch) -> None:
    calls = 0

    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        nonlocal calls
        calls += 1
        return _gemini_tool("search_site_content", {"query": "shipping"})

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Shipping?", "history": []},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "Sorry, I couldn't finish that. Please try again."
    assert calls == 5
    assert len(body["tools_used"]) == 5
