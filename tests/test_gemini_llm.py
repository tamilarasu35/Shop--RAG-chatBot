from fastapi.testclient import TestClient

from app import config, llm
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_gemini_tool_loop_returns_reply_tools_and_sources(monkeypatch) -> None:
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-free-key")
    calls = 0

    def fake_post(_url: str, payload: dict, api_key: str) -> dict:
        nonlocal calls
        assert api_key == "test-free-key"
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
        # Verify functionResponse was sent back to Gemini
        last_parts = payload["contents"][-1]["parts"]
        assert "functionResponse" in last_parts[0]
        return {
            "candidates": [
                {
                    "content": {
                        "role": "model",
                        "parts": [{"text": "Your khaki chino order SD-89010 is out for delivery."}],
                    }
                }
            ]
        }

    monkeypatch.setattr(llm, "_gemini_post", fake_post)

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Where is my khaki chino order?", "history": []},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "SD-89010" in body["reply"]
    assert body["tools_used"] == [
        {"name": "get_my_orders", "input": {"since": "2026-12-16", "until": "2026-12-16"}}
    ]
    assert body["sources"] == [{"type": "order", "id": "SD-89010"}]


def test_gemini_upstream_error_returns_502_without_key_leak(monkeypatch) -> None:
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "SECRET_GEMINI_KEY_XYZ")

    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        raise RuntimeError("SECRET_GEMINI_KEY_XYZ upstream failure")

    monkeypatch.setattr(llm, "_gemini_post", fake_post)

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hello", "history": []},
    )
    assert resp.status_code == 502
    assert resp.json()["error"] == "upstream_llm_error"
    assert "SECRET_GEMINI_KEY_XYZ" not in resp.text
