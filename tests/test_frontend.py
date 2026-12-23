from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parent.parent
client = TestClient(app, raise_server_exceptions=False)


def test_assistant_serves_html_without_inline_scripts_or_styles() -> None:
    resp = client.get("/assistant")
    assert resp.status_code == 200
    html = resp.text
    assert "<style" not in html.lower()
    assert "<script>" not in html.lower()
    assert 'href="/widget.css"' in html
    assert 'src="/widget.js"' in html

    csp = resp.headers.get("Content-Security-Policy", "")
    assert "script-src 'self'" in csp
    assert "style-src 'self'" in csp
    assert "'unsafe-inline'" not in csp


def test_debug_query_param_serves_page_and_widget_supports_debug() -> None:
    resp = client.get("/assistant?debug=1")
    assert resp.status_code == 200
    js_text = (ROOT / "static" / "widget.js").read_text(encoding="utf-8")
    assert 'get("debug") === "1"' in js_text
    assert "tools_used" in js_text


def test_static_widget_assets_are_served_with_stitch_tokens() -> None:
    css_resp = client.get("/widget.css")
    assert css_resp.status_code == 200
    for token in ("#1f7a4d", "#1f5a3d", "#d7f0e2", "#ffedea", "#fef3c7"):
        assert token in css_resp.text.lower()

    js_resp = client.get("/widget.js")
    assert js_resp.status_code == 200
    assert "DEMO_CUSTOMER_ID" in js_resp.text


def test_widget_js_has_no_innerhtml() -> None:
    js_text = (ROOT / "static" / "widget.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js_text


def test_assistant_and_css_make_no_external_requests() -> None:
    html = (ROOT / "static" / "assistant.html").read_text(encoding="utf-8")
    css = (ROOT / "static" / "widget.css").read_text(encoding="utf-8")
    assert "http://" not in html and "https://" not in html
    assert "http://" not in css and "https://" not in css
