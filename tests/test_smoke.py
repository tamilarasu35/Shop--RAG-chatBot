import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_app_exists() -> None:
    assert (ROOT / "app" / "__init__.py").is_file()
    assert (ROOT / "app" / "main.py").is_file()


def test_faq_exists_and_non_empty() -> None:
    faq_path = ROOT / "data" / "faq.md"
    assert faq_path.is_file()
    content = faq_path.read_text(encoding="utf-8")
    assert content.strip()


def test_orders_exists_and_parses() -> None:
    orders_path = ROOT / "data" / "orders.json"
    assert orders_path.is_file()
    data = json.loads(orders_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert len(data) > 0
