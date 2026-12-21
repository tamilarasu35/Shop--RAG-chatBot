import json

import pytest

from app import products


def test_bad_products_file_raises_clear_startup_error(tmp_path) -> None:
    bad_file = tmp_path / "products.json"
    bad_file.write_text(
        json.dumps(
            {
                "products": [
                    {
                        "id": "P-9999",
                        "name": "Broken item",
                        "category": "pants",
                        "description": "Missing matching in_stock key.",
                        "price_inr": 500,
                        "sizes": ["30", "32"],
                        "in_stock": {"30": True},
                        "url": "/product/P-9999",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="in_stock keys"):
        products.ProductCatalog(products_path=bad_file)


def test_search_khaki_returns_p1032() -> None:
    hits = products.search_products("khaki")
    assert len(hits) >= 1
    assert hits[0]["id"] == "P-1032"
    assert hits[0]["url"] == "/product/P-1032"


def test_search_gold_watch_returns_empty_list() -> None:
    assert products.search_products("gold watch") == []


def test_product_results_contain_only_public_fields() -> None:
    allowed = {"id", "name", "category", "price_inr", "sizes", "in_stock", "url"}
    forbidden = {"customer_id", "orders", "tracking_number", "placed_on"}
    hits = products.search_products("kurta")
    assert len(hits) >= 1
    for item in hits:
        assert set(item.keys()) == allowed
        assert forbidden.isdisjoint(item.keys())
