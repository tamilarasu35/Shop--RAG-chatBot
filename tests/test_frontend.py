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
    assert 'href="/theme.css"' in html
    assert 'href="/widget.css"' in html
    assert 'src="/widget.js"' in html
    assert "data-chat-theme" not in html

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


def test_static_widget_assets_are_served_with_design_tokens() -> None:
    theme_resp = client.get("/theme.css")
    assert theme_resp.status_code == 200
    for token in ("#ffffff", "#0e0f12", "#b6f23a", "#ece5dd", "#075e54", "#111b21", "#027eb5"):
        assert token in theme_resp.text.lower()

    css_resp = client.get("/widget.css")
    assert css_resp.status_code == 200
    assert "var(--chat-bg)" in css_resp.text
    assert "var(--chat-header)" in css_resp.text
    assert "--store-" not in css_resp.text

    store_css_resp = client.get("/store/store.css")
    assert store_css_resp.status_code == 200
    assert "var(--store-bg)" in store_css_resp.text
    assert "--chat-" not in store_css_resp.text

    js_resp = client.get("/widget.js")
    assert js_resp.status_code == 200
    assert "DEMO_CUSTOMER_ID" in js_resp.text


def test_widget_js_has_no_innerhtml() -> None:
    js_text = (ROOT / "static" / "widget.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js_text


def test_assistant_and_css_make_no_external_requests() -> None:
    html = (ROOT / "static" / "assistant.html").read_text(encoding="utf-8")
    theme = (ROOT / "static" / "theme.css").read_text(encoding="utf-8")
    css = (ROOT / "static" / "widget.css").read_text(encoding="utf-8")
    store_css = (ROOT / "static" / "store" / "store.css").read_text(encoding="utf-8")
    for content in (html, theme, css, store_css):
        assert "http://" not in content and "https://" not in content
