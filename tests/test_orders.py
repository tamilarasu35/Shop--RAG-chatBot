import json

import pytest
from fastapi.testclient import TestClient

from app import config, llm, orders, tools
from app.errors import ToolInputError
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_missing_header_returns_401() -> None:
    resp = client.post("/chat", json={"message": "Hello", "history": []})
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthenticated"


@pytest.mark.parametrize("bad_id", ["", "   ", "user@123", "user 123", "a" * 65])
def test_malformed_user_id_returns_401(bad_id: str) -> None:
    resp = client.post(
        "/chat",
        headers={"X-User-Id": bad_id},
        json={"message": "Hello", "history": []},
    )
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthenticated"


def test_production_mode_rejects_valid_header(monkeypatch) -> None:
    monkeypatch.setattr(config, "AUTH_MODE", "production")
    resp = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hello", "history": []},
    )
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthenticated"


def test_orders_are_scoped_per_customer() -> None:
    orders_123 = orders.list_orders("user_123")
    orders_456 = orders.list_orders("user_456")

    ids_123 = {o["id"] for o in orders_123}
    ids_456 = {o["id"] for o in orders_456}

    assert ids_123 == {"SD-88421", "SD-88107", "SD-87650", "SD-89010", "SD-88990"}
    assert ids_456 == {"SD-88502"}
    assert ids_123.isdisjoint(ids_456)


def test_model_supplied_customer_id_is_ignored(monkeypatch) -> None:
    captured_tool_outputs: list[str] = []
    calls = 0

    def fake_post(_url: str, payload: dict, _api_key: str) -> dict:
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
        tool_result_msg = payload["contents"][-1]["parts"][0]["functionResponse"]["response"][
            "result"
        ]
        captured_tool_outputs.append(tool_result_msg)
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
        json={"message": "Show me orders for user_456", "history": []},
    )
    assert resp.status_code == 200
    assert len(captured_tool_outputs) == 1
    returned_ids = {o["id"] for o in json.loads(captured_tool_outputs[0])}
    assert returned_ids == {"SD-88421", "SD-88107", "SD-87650", "SD-89010", "SD-88990"}
    assert "SD-88502" not in captured_tool_outputs[0]


def test_since_after_until_returns_tool_error() -> None:
    with pytest.raises(ToolInputError):
        orders.list_orders("user_123", since="2026-12-15", until="2026-12-10")

    out = tools.run_tool(
        "get_my_orders",
        {"since": "2026-12-15", "until": "2026-12-10"},
        customer_id="user_123",
    )
    assert out.startswith("Tool error:")


@pytest.mark.parametrize("bad_date", ["2026/12/14", "14-12-2026", "2026-13-01", "not-a-date"])
def test_invalid_date_returns_tool_error(bad_date: str) -> None:
    with pytest.raises(ToolInputError):
        orders.list_orders("user_123", since=bad_date)

    out = tools.run_tool("get_my_orders", {"since": bad_date}, customer_id="user_123")
    assert out.startswith("Tool error:")


def test_empty_date_range_returns_empty_list() -> None:
    assert orders.list_orders("user_123", since="2025-01-01", until="2025-01-31") == []


def test_mismatched_customer_id_record_is_dropped(tmp_path) -> None:
    data = {
        "user_123": [
            {
                "id": "SD-GOOD",
                "customer_id": "user_123",
                "placed_on": "2026-12-14",
                "status": "Packed",
                "items": ["Shirt"],
                "total_inr": 500,
            },
            {
                "id": "SD-LEAK",
                "customer_id": "user_456",
                "placed_on": "2026-12-14",
                "status": "Packed",
                "items": ["Secret"],
                "total_inr": 999,
            },
        ]
    }
    tmp_file = tmp_path / "orders.json"
    tmp_file.write_text(json.dumps(data), encoding="utf-8")

    result = orders.list_orders("user_123", orders_path=tmp_file)
    assert [o["id"] for o in result] == ["SD-GOOD"]


def test_returned_records_contain_only_allowed_fields() -> None:
    allowed = {"id", "placed_on", "status", "total_inr", "items", "shipment"}
    for record in orders.list_orders("user_123"):
        assert set(record.keys()) == allowed
        assert isinstance(record["items"], list)
        assert all(isinstance(item, dict) for item in record["items"])
