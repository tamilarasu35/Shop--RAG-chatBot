from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_api_products_list_and_search() -> None:
    resp = client.get("/api/products")
    assert resp.status_code == 200
    products = resp.json()["products"]
    assert len(products) == 8

    search_resp = client.get("/api/products?q=khaki")
    assert search_resp.status_code == 200
    hits = search_resp.json()["products"]
    assert len(hits) >= 1
    assert hits[0]["id"] == "P-1032"


def test_api_product_not_found() -> None:
    resp = client.get("/api/products/P-9999")
    assert resp.status_code == 404
    assert resp.json()["error"] == "not_found"


def test_api_product_contains_no_order_or_customer_fields() -> None:
    resp = client.get("/api/products/P-1032")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == "P-1032"
    for forbidden in ("customer_id", "orders", "shipment", "tracking_number"):
        assert forbidden not in body


def test_api_me_orders_scoped_by_customer() -> None:
    resp_123 = client.get("/api/me/orders", headers={"X-User-Id": "user_123"})
    assert resp_123.status_code == 200
    ids_123 = {o["id"] for o in resp_123.json()["orders"]}
    assert ids_123 == {"SD-88421", "SD-88107", "SD-87650", "SD-89010", "SD-88990"}

    resp_456 = client.get("/api/me/orders", headers={"X-User-Id": "user_456"})
    assert resp_456.status_code == 200
    ids_456 = {o["id"] for o in resp_456.json()["orders"]}
    assert ids_456 == {"SD-88502"}


def test_api_me_order_detail_and_cross_customer_isolation() -> None:
    ok_resp = client.get("/api/me/orders/SD-89010", headers={"X-User-Id": "user_123"})
    assert ok_resp.status_code == 200
    body = ok_resp.json()
    assert body["id"] == "SD-89010"
    assert body["shipment"]["tracking_number"] == "DX1234509876"

    denied_resp = client.get("/api/me/orders/SD-88502", headers={"X-User-Id": "user_123"})
    assert denied_resp.status_code == 404
    assert denied_resp.json()["error"] == "not_found"
    assert "wallet" not in denied_resp.text.lower()
    assert "SD-88502" not in denied_resp.text


def test_api_me_orders_requires_identity() -> None:
    resp = client.get("/api/me/orders")
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthenticated"
