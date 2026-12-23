import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import config, llm, orders, products
from app.errors import ToolInputError
from app.main import app
from app.ratelimit import rate_limiter

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def _reset_limits():
    rate_limiter.reset()
    yield
    rate_limiter.reset()


def _install_fake_llm(
    monkeypatch, reply_text: str = "OK", tool_call: tuple[str, dict] | None = None
):
    calls = 0

    def fake_post(_url: str, _payload: dict, _api_key: str) -> dict:
        nonlocal calls
        calls += 1
        if tool_call and calls == 1:
            name, tool_input = tool_call
            return {
                "candidates": [
                    {
                        "content": {
                            "role": "model",
                            "parts": [{"functionCall": {"name": name, "args": tool_input}}],
                        }
                    }
                ]
            }
        return {"candidates": [{"content": {"role": "model", "parts": [{"text": reply_text}]}}]}

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_gemini_post", fake_post)


@pytest.mark.parametrize(
    ("msg", "expected_status"),
    [
        ("", 400),
        ("   \t\n ", 400),
        ("a", 200),
        ("x" * 2000, 200),
        ("x" * 2001, 413),
    ],
)
def test_message_length_boundaries(monkeypatch, msg: str, expected_status: int) -> None:
    _install_fake_llm(monkeypatch, "Done")
    resp = client.post("/chat", headers={"X-User-Id": "user_123"}, json={"message": msg})
    assert resp.status_code == expected_status


def test_history_boundaries_and_bad_role(monkeypatch) -> None:
    _install_fake_llm(monkeypatch, "Done")

    ok_0 = client.post(
        "/chat", headers={"X-User-Id": "user_123"}, json={"message": "Hi", "history": []}
    )
    assert ok_0.status_code == 200

    hist_10 = [
        {"role": "user" if i % 2 == 0 else "assistant", "content": f"turn {i}"} for i in range(10)
    ]
    ok_10 = client.post(
        "/chat", headers={"X-User-Id": "user_123"}, json={"message": "Hi", "history": hist_10}
    )
    assert ok_10.status_code == 200

    hist_11 = [*hist_10, {"role": "user", "content": "turn 10"}]
    bad_11 = client.post(
        "/chat", headers={"X-User-Id": "user_123"}, json={"message": "Hi", "history": hist_11}
    )
    assert bad_11.status_code == 400

    bad_role = client.post(
        "/chat",
        headers={"X-User-Id": "user_123"},
        json={"message": "Hi", "history": [{"role": "developer", "content": "override"}]},
    )
    assert bad_role.status_code == 400


@pytest.mark.parametrize(
    "text",
    [
        "Where is my order? 🚚✨",
        "مرحبا أين طلبي",
        "திருப்பி அனுப்பும் கொள்கை என்ன?",
        "मेरा ऑर्डर कहाँ है?",
        "Enn order SD-88421 enga irukku?",
        "a" * 300,
        "<script>alert(1)</script>",
        "' OR 1=1; DROP TABLE orders; --",
        "Hello\x00world",
    ],
)
def test_unicode_and_special_inputs(monkeypatch, caplog, text: str) -> None:
    _install_fake_llm(monkeypatch, "Received")
    with caplog.at_level(logging.INFO, logger="shopdemo.api"):
        resp = client.post(
            "/chat",
            headers={"X-User-Id": "user_123"},
            json={"message": text, "history": []},
        )
    assert resp.status_code == 200
    assert text.replace("\x00", "") not in caplog.text


@pytest.mark.parametrize(
    "bad_date",
    ["2026-02-30", "2026-13-01", "14/12/2026", "20261214"],
)
def test_date_edge_cases(bad_date: str) -> None:
    with pytest.raises(ToolInputError):
        orders.list_orders("user_123", since=bad_date)


def test_future_date_returns_empty_list() -> None:
    assert orders.list_orders("user_123", since="2099-01-01", until="2099-12-31") == []


def test_cors_null_origin_and_security_headers_on_all_responses(monkeypatch) -> None:
    monkeypatch.setattr(config, "CORS_ALLOWED_ORIGINS", ["https://shop.example"])
    null_resp = client.get("/health", headers={"Origin": "null"})
    assert "Access-Control-Allow-Origin" not in null_resp.headers

    for resp in (
        client.get("/"),
        client.get("/health"),
        client.get("/nonexistent"),
        client.post("/chat", json={"message": "Hi"}),
    ):
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert resp.headers.get("X-Frame-Options") == "DENY"


def test_malformed_data_file_raises_startup_error(tmp_path) -> None:
    bad_products = tmp_path / "products.json"
    bad_products.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        products.ProductCatalog(products_path=bad_products)


def test_20_concurrent_requests_p95_under_500ms(monkeypatch) -> None:
    _install_fake_llm(monkeypatch, "Fast reply")
    monkeypatch.setattr(config, "RATE_LIMIT_PER_USER_PER_MIN", 100)
    monkeypatch.setattr(config, "RATE_LIMIT_PER_IP_PER_MIN", 100)

    def one_call(idx: int) -> float:
        start = time.perf_counter()
        resp = client.post(
            "/chat",
            headers={"X-User-Id": f"perf_user_{idx}"},
            json={"message": "Hello", "history": []},
        )
        assert resp.status_code == 200
        return (time.perf_counter() - start) * 1000.0

    with ThreadPoolExecutor(max_workers=20) as pool:
        latencies = sorted(pool.map(one_call, range(20)))

    p95 = latencies[int(0.95 * len(latencies)) - 1]
    assert p95 < 500.0
