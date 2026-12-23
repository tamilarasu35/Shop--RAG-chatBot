from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_widget_js_builds_source_links_without_innerhtml() -> None:
    js_text = (ROOT / "static" / "widget.js").read_text(encoding="utf-8")
    assert "/orders/" in js_text
    assert "/product/" in js_text
    assert "innerHTML" not in js_text


def test_store_js_has_no_innerhtml() -> None:
    store_js = (ROOT / "static" / "store" / "store.js").read_text(encoding="utf-8")
    assert "innerHTML" not in store_js
