import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("path", "expected_mode"),
    [
        ("/", "floating"),
        ("/products", "floating"),
        ("/product/P-1032", "floating"),
        ("/orders", "floating"),
        ("/orders/SD-89010", "floating"),
        ("/assistant", "standalone"),
    ],
)
def test_store_and_assistant_pages_serve_html_with_strict_csp(
    path: str, expected_mode: str
) -> None:
    resp = client.get(path)
    assert resp.status_code == 200
    assert resp.headers.get("content-type", "").startswith("text/html")

    html = resp.text
    assert f'data-mode="{expected_mode}"' in html
    assert 'src="/widget.js"' in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html, re.IGNORECASE)
    assert "style=" not in html.lower()

    csp = resp.headers.get("Content-Security-Policy", "")
    assert "script-src 'self'" in csp
    assert "style-src 'self'" in csp
    assert "'unsafe-inline'" not in csp
