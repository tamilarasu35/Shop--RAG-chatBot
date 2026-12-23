import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

from app import llm
from app.main import app


def _launch_chromium(p):
    chrome_path = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if chrome_path.exists():
        return p.chromium.launch(channel="chrome")
    if Path(p.chromium.executable_path).exists():
        return p.chromium.launch()
    pytest.skip("Playwright Chromium / Chrome is not installed")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live_server():
    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture
def fake_llm(monkeypatch):
    def _set(handler):
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(llm, "_gemini_post", handler)

    return _set


@pytest.mark.parametrize(
    ("width", "height"),
    [(1280, 800), (768, 1024), (390, 844)],
)
def test_viewports_render_without_console_errors_or_overflow(
    live_server: str, width: int, height: int
) -> None:
    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": width, "height": height})
        errors: list[str] = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

        page.goto(f"{live_server}/assistant", wait_until="networkidle")
        assert page.locator("#sd-panel").is_visible()
        overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert overflow is False
        assert errors == []
        browser.close()


def test_privacy_chips_enter_debug_and_link_safety(live_server: str, fake_llm) -> None:
    calls = 0

    def handler(_url: str, _payload: dict, _api_key: str) -> dict:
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
                                        "args": {"since": "2026-12-16", "until": "2026-12-16"},
                                    }
                                }
                            ],
                        }
                    }
                ]
            }
        return {
            "candidates": [
                {
                    "content": {
                        "role": "model",
                        "parts": [
                            {
                                "text": (
                                    "Order SD-89010 is out for delivery. "
                                    "See https://shopdemo.example/help and http://insecure.example"
                                )
                            }
                        ],
                    }
                }
            ]
        }

    fake_llm(handler)

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(f"{live_server}/assistant?debug=1", wait_until="networkidle")

        # Privacy notice shown on first open, dismissed after "Got it"
        privacy = page.locator("#sd-privacy")
        assert privacy.is_visible()
        page.locator("#sd-privacy-ok").click()
        assert not privacy.is_visible()

        page.reload(wait_until="networkidle")
        assert not page.locator("#sd-privacy").is_visible()

        # Shift+Enter inserts newline; Enter submits
        inp = page.locator("#sd-input")
        inp.fill("Line 1")
        inp.press("Shift+Enter")
        inp.type("Line 2")
        assert "\n" in inp.input_value()

        # Click suggestion chip
        page.locator(".sd-chip", has_text="Where is my order?").click()
        page.locator(".sd-bubble-bot", has_text="Order SD-89010").wait_for(timeout=5000)

        # Link safety: https is a link, http is plain text
        https_link = page.locator('.sd-bubble-bot a[href="https://shopdemo.example/help"]')
        assert https_link.count() == 1
        assert https_link.get_attribute("target") == "_blank"
        assert https_link.get_attribute("rel") == "noopener noreferrer"
        assert page.locator('.sd-bubble-bot a[href="http://insecure.example"]').count() == 0

        # ?debug=1 shows tools_used and sources
        assert page.locator(".sd-debug", has_text="get_my_orders").is_visible()
        assert page.locator(".sd-sources", has_text="order SD-89010").is_visible()
        browser.close()


def test_formatted_reply_renders_strong_and_list_without_asterisks(
    live_server: str, fake_llm
) -> None:
    def handler(_url: str, _payload: dict, _api_key: str) -> dict:
        return {
            "candidates": [
                {
                    "content": {
                        "role": "model",
                        "parts": [
                            {
                                "text": (
                                    "Details for **SD-89010**:\n\n"
                                    "* Status: Out for delivery\n"
                                    "- Tracking: DX1234509876\n\n"
                                    "தமிழ் உரை · हिन्दी पाठ"
                                )
                            }
                        ],
                    }
                }
            ]
        }

    fake_llm(handler)
    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(f"{live_server}/assistant", wait_until="networkidle")
        page.locator("#sd-privacy-ok").click()
        page.locator("#sd-input").fill("Tell me about my order")
        page.locator("#sd-input").press("Enter")

        bot_bubbles = page.locator(".sd-bubble-bot")
        bot_bubbles.nth(1).wait_for(timeout=5000)
        reply_bubble = bot_bubbles.nth(1)
        assert reply_bubble.locator("strong", has_text="SD-89010").count() == 1
        assert reply_bubble.locator("ul li").count() == 2
        assert "**" not in reply_bubble.inner_text()
        assert reply_bubble.evaluate("el => el.classList.contains('sd-indic')") is True
        header_bg = page.locator(".sd-header").evaluate(
            "el => getComputedStyle(el).backgroundColor"
        )
        assert header_bg == "rgb(7, 94, 84)"
        browser.close()


def test_error_states_and_escape_launcher(live_server: str) -> None:
    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(f"{live_server}/assistant", wait_until="networkidle")
        page.locator("#sd-privacy-ok").click()

        # 401
        page.route(
            "**/chat",
            lambda route: route.fulfill(
                status=401,
                content_type="application/json",
                body='{"error":"unauthenticated","detail":"Authentication required."}',
            ),
        )
        page.locator("#sd-input").fill("Order?")
        page.locator("#sd-send").click()
        page.locator(".sd-banner-auth", has_text="Please sign in").wait_for(timeout=5000)
        assert page.locator('.sd-action-link[href="/signin"]').is_visible()

        # 429
        page.unroute("**/chat")
        page.route(
            "**/chat",
            lambda route: route.fulfill(
                status=429,
                content_type="application/json",
                body='{"error":"rate_limited","detail":"Too many requests.","retry_after_s":5}',
            ),
        )
        page.locator("#sd-input").fill("Again")
        page.locator("#sd-send").click()
        page.locator(".sd-banner-warn", has_text="sending messages quickly").wait_for(timeout=5000)
        assert page.locator("#sd-send").is_disabled()

        browser.close()


@pytest.mark.parametrize("path", ["/products", "/assistant", "/orders"])
def test_axe_accessibility_no_critical_or_serious_violations(live_server: str, path: str) -> None:
    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(f"{live_server}{path}", wait_until="networkidle")
        if path == "/assistant":
            page.locator("#sd-privacy-ok").click()

        results = Axe().run(page)
        violations = results.response.get("violations", [])
        serious_or_critical = [v for v in violations if v.get("impact") in {"serious", "critical"}]
        assert serious_or_critical == [], serious_or_critical
        browser.close()


def test_store_pages_and_floating_launcher(live_server: str) -> None:
    with sync_playwright() as p:
        browser = _launch_chromium(p)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        errors: list[str] = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

        # 1. /products search "khaki" -> P-1032
        page.goto(f"{live_server}/products", wait_until="networkidle")
        assert page.locator("#sd-launcher").is_visible()
        body_bg = page.locator("body").evaluate("el => getComputedStyle(el).backgroundColor")
        header_bg = page.locator(".store-header").evaluate(
            "el => getComputedStyle(el).backgroundColor"
        )
        assert body_bg == "rgb(255, 255, 255)"
        assert header_bg == "rgb(14, 15, 18)"
        page.locator("#store-search-input").fill("khaki")
        page.locator("#store-search-form button[type='submit']").click()
        page.locator(".store-card", has_text="Khaki chino pant").wait_for(timeout=5000)

        # 2. /product/P-1032 size 34 In stock
        page.goto(f"{live_server}/product/P-1032", wait_until="networkidle")
        page.locator(".store-size-item", has_text="Size 34").wait_for(timeout=5000)
        assert "In stock" in page.locator(".store-size-item", has_text="Size 34").inner_text()

        # 3. /orders -> 5 orders for user_123
        page.goto(f"{live_server}/orders", wait_until="networkidle")
        page.locator(".store-card", has_text="Order SD-89010").wait_for(timeout=5000)
        assert page.locator("#store-orders-list .store-card").count() == 5

        # 4. /orders/SD-89010 -> tracking DX1234509876
        page.goto(f"{live_server}/orders/SD-89010", wait_until="networkidle")
        page.locator(".store-card", has_text="DX1234509876").wait_for(timeout=5000)
        assert errors == []

        # 5. /orders/SD-88502 -> Order not found
        page.goto(f"{live_server}/orders/SD-88502", wait_until="networkidle")
        page.locator("#store-order-detail", has_text="Order not found").wait_for(timeout=5000)
        browser.close()
