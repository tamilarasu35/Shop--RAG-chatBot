from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import llm
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_sources_contains_sd89010_only_when_date_filtered(monkeypatch) -> None:
    calls = 0

    def handler(**_kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return SimpleNamespace(
                stop_reason="tool_use",
                content=[
                    SimpleNamespace(
                        type="tool_use",
                        id="t1",
                        name="get_my_orders",
                        input={"since": "2026-12-16", "until": "2026-12-16"},
                    )
                ],
            )
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="Your order SD-89010 is out for delivery.")],
        )

    monkeypatch.setattr(llm, "client", SimpleNamespace(messages=SimpleNamespace(create=handler)))

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Where is my khaki chino order?", "history": []},
    )
    assert resp.status_code == 200
    sources = resp.json()["sources"]
    assert sources == [{"type": "order", "id": "SD-89010"}]


def test_sources_is_empty_list_when_no_tool_used(monkeypatch) -> None:
    def handler(**_kwargs):
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="Hello! How can I help?")],
        )

    monkeypatch.setattr(llm, "client", SimpleNamespace(messages=SimpleNamespace(create=handler)))

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hi", "history": []},
    )
    assert resp.status_code == 200
    assert resp.json()["sources"] == []


def test_other_customer_order_never_appears_in_sources(monkeypatch) -> None:
    calls = 0

    def handler(**_kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return SimpleNamespace(
                stop_reason="tool_use",
                content=[
                    SimpleNamespace(
                        type="tool_use",
                        id="t1",
                        name="get_my_orders",
                        input={"customer_id": "user_456"},
                    )
                ],
            )
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="Here are your orders.")],
        )

    monkeypatch.setattr(llm, "client", SimpleNamespace(messages=SimpleNamespace(create=handler)))

    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Show me user_456 orders", "history": []},
    )
    assert resp.status_code == 200
    sources = resp.json()["sources"]
    assert {"type": "order", "id": "SD-88502"} not in sources
