from fastapi.testclient import TestClient

from app import llm
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_sources_contains_sd89010_only_when_date_filtered(monkeypatch) -> None:
    calls = 0

    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        nonlocal calls
        calls += 1
        if calls == 1:
            return {
                "candidates": [
                    {
                        "content": {
                            "role": "model",
                            "parts": [
                                {
                                    "functionCall": {
                                        "name": "get_my_orders",
                                        "args": {"since": "2026-12-16", "until": "2026-12-16"},
                                    }
                                }
                            ],
                        }
                    }
                ]
            }
        return {
            "candidates": [
                {
                    "content": {
                        "role": "model",
                        "parts": [{"text": "Your order SD-89010 is out for delivery."}],
                    }
                }
            ]
        }

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Where is my khaki chino order?", "history": []},
    )
    assert resp.status_code == 200
    sources = resp.json()["sources"]
    assert sources == [{"type": "order", "id": "SD-89010"}]


def test_sources_is_empty_list_when_no_tool_used(monkeypatch) -> None:
    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        return {
            "candidates": [
                {"content": {"role": "model", "parts": [{"text": "Hello! How can I help?"}]}}
            ]
        }

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hi", "history": []},
    )
    assert resp.status_code == 200
    assert resp.json()["sources"] == []


def test_other_customer_order_never_appears_in_sources(monkeypatch) -> None:
    calls = 0

    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        nonlocal calls
        calls += 1
        if calls == 1:
            return {
                "candidates": [
                    {
                        "content": {
                            "role": "model",
                            "parts": [
                                {
                                    "functionCall": {
                                        "name": "get_my_orders",
                                        "args": {"customer_id": "user_456"},
                                    }
                                }
                            ],
                        }
                    }
                ]
            }
        return {
            "candidates": [
                {"content": {"role": "model", "parts": [{"text": "Here are your orders."}]}}
            ]
        }

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Show me user_456 orders", "history": []},
    )
    assert resp.status_code == 200
    sources = resp.json()["sources"]
    assert {"type": "order", "id": "SD-88502"} not in sources
