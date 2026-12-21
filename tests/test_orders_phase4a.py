import json

from app import orders


def test_sd89010_has_expected_shipment_and_item_product_id() -> None:
    user_orders = orders.list_orders("user_123")
    sd89010 = next(o for o in user_orders if o["id"] == "SD-89010")

    assert sd89010["items"][0]["product_id"] == "P-1032"
    assert sd89010["items"][0]["size"] == "32"
    assert sd89010["items"][0]["url"] == "/product/P-1032"

    shipment = sd89010["shipment"]
    assert shipment["carrier"] == "DemoExpress"
    assert shipment["tracking_number"] == "DX1234509876"
    assert shipment["status"] == "Out for delivery"
    assert shipment["delivered_on"] is None
    assert shipment["expected_delivery"] == "2026-12-18"
    assert len(shipment["events"]) == 3


def test_user_123_and_user_456_order_counts() -> None:
    ids_123 = {o["id"] for o in orders.list_orders("user_123")}
    ids_456 = {o["id"] for o in orders.list_orders("user_456")}

    assert ids_123 == {"SD-88421", "SD-88107", "SD-87650", "SD-89010", "SD-88990"}
    assert ids_456 == {"SD-88502"}


def test_injected_user_456_record_is_dropped(tmp_path) -> None:
    data = {
        "user_123": [
            {
                "id": "SD-89010",
                "customer_id": "user_123",
                "placed_on": "2026-12-16",
                "status": "Out for delivery",
                "items": [
                    {"description": "Khaki", "product_id": "P-1032", "size": "32", "quantity": 1}
                ],
                "total_inr": 1499,
                "shipment": {
                    "carrier": "DemoExpress",
                    "tracking_number": "DX1234509876",
                    "status": "Out for delivery",
                    "delivered_on": None,
                    "expected_delivery": "2026-12-18",
                    "events": [],
                },
            },
            {
                "id": "SD-88502",
                "customer_id": "user_456",
                "placed_on": "2026-12-15",
                "status": "Packed",
                "items": [],
                "total_inr": 699,
                "shipment": {
                    "carrier": "DemoExpress",
                    "tracking_number": "DX7788990011",
                    "status": "Packed",
                    "delivered_on": None,
                    "expected_delivery": "2026-12-19",
                    "events": [],
                },
            },
        ]
    }
    tmp_file = tmp_path / "orders.json"
    tmp_file.write_text(json.dumps(data), encoding="utf-8")

    result = orders.list_orders("user_123", orders_path=tmp_file)
    assert [o["id"] for o in result] == ["SD-89010"]


def test_returned_records_only_allowed_fields() -> None:
    allowed = {"id", "placed_on", "status", "total_inr", "items", "shipment"}
    for record in orders.list_orders("user_123"):
        assert set(record.keys()) == allowed
