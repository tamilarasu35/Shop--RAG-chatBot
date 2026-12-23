import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_theme_css_defines_all_store_and_chat_tokens() -> None:
    theme_css = (ROOT / "static" / "theme.css").read_text(encoding="utf-8")
    expected_tokens = {
        "--store-bg": "#FFFFFF",
        "--store-surface": "#FFFFFF",
        "--store-text": "#0E0F12",
        "--store-muted": "#4B4F57",
        "--store-primary": "#0E0F12",
        "--store-on-primary": "#B6F23A",
        "--store-accent": "#B6F23A",
        "--store-header": "#0E0F12",
        "--store-on-header": "#FFFFFF",
        "--store-on-header-accent": "#B6F23A",
        "--store-border": "#D6D7D3",
        "--chat-bg": "#ECE5DD",
        "--chat-header": "#075E54",
        "--chat-header-text": "#FFFFFF",
        "--chat-out": "#DCF8C6",
        "--chat-in": "#FFFFFF",
        "--chat-text": "#111B21",
        "--chat-time": "#667781",
        "--chat-send": "#00A884",
        "--chat-input": "#F0F2F5",
        "--chat-tick": "#53BDEB",
        "--chat-link": "#027EB5",
    }
    for var_name, hex_val in expected_tokens.items():
        pattern = rf"{re.escape(var_name)}\s*:\s*{re.escape(hex_val)}\b"
        assert re.search(pattern, theme_css, re.IGNORECASE), f"Missing {var_name}: {hex_val}"


def test_store_and_chat_css_palettes_are_strictly_isolated() -> None:
    store_css = (ROOT / "static" / "store" / "store.css").read_text(encoding="utf-8")
    widget_css = (ROOT / "static" / "widget.css").read_text(encoding="utf-8")
    assert "--chat-" not in store_css
    assert "--store-" not in widget_css
    assert "data-chat-theme" not in widget_css


def test_widget_and_store_css_contain_no_hex_colors() -> None:
    hex_re = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
    for rel in ("static/widget.css", "static/store/store.css"):
        css_text = (ROOT / rel).read_text(encoding="utf-8")
        assert hex_re.findall(css_text) == [], f"Found raw hex color in {rel}"


def test_font_faces_are_relative_and_fonts_have_license() -> None:
    theme_css = (ROOT / "static" / "theme.css").read_text(encoding="utf-8")
    urls = re.findall(r"@font-face\s*\{[^}]*url\([\"']?([^\"')]+)[\"']?\)", theme_css, re.DOTALL)
    assert len(urls) >= 6
    fonts_dir = ROOT / "static" / "fonts"
    assert (fonts_dir / "OFL.txt").is_file()

    for url in urls:
        assert not url.startswith(("http://", "https://", "//", "/"))
        assert url.startswith("fonts/")
        font_file = ROOT / "static" / url
        assert font_file.is_file(), f"Missing self-hosted font: {font_file}"


def test_static_directory_contains_no_innerhtml() -> None:
    for path in (ROOT / "static").rglob("*"):
        if path.suffix in {".js", ".html", ".css"}:
            assert "innerHTML" not in path.read_text(encoding="utf-8"), f"innerHTML in {path}"


def test_widget_markdown_renderer_unit() -> None:
    node_exe = shutil.which("node")
    if not node_exe:
        try:
            from playwright._impl._driver import compute_driver_executable

            driver_node, _ = compute_driver_executable()
            node_exe = str(driver_node)
        except (ImportError, OSError):
            node_exe = None
    if not node_exe or not Path(node_exe).exists():
        pytest.skip("Node.js runtime not available")

    script = """
const { renderFormattedReply } = require("./static/widget.js");

function makeDoc() {
  return {
    createElement(tag) {
      return {
        nodeType: 1,
        tag: tag.toLowerCase(),
        children: [],
        attrs: {},
        _text: "",
        className: "",
        href: "",
        target: "",
        rel: "",
        appendChild(child) {
          this.children.push(child);
          return child;
        },
        set textContent(v) { this._text = String(v); },
        get textContent() {
          if (this.children.length === 0) return this._text;
          return this.children.map((c) => c.textContent).join("");
        },
      };
    },
    createTextNode(text) {
      return { nodeType: 3, tag: "#text", textContent: String(text), children: [] };
    },
  };
}

function findTags(node, tag) {
  let out = [];
  if (node.tag === tag) out.push(node);
  for (const child of node.children || []) {
    out = out.concat(findTags(child, tag));
  }
  return out;
}

const doc = makeDoc();
const root = doc.createElement("div");
const sample = [
  "Hello **a** and [md](https://shopdemo.example)",
  "",
  "* x",
  "- y <script>alert(1)</script>",
  "",
  "See https://shopdemo.example/help and http://insecure.example",
].join("\\n");
renderFormattedReply(root, sample, doc);

const out = {
  strongs: findTags(root, "strong").map((n) => n.textContent),
  lis: findTags(root, "li").map((n) => n.textContent),
  scripts: findTags(root, "script").length,
  links: findTags(root, "a").map((n) => ({ href: n.href, rel: n.rel, target: n.target })),
  fullText: root.textContent,
};
console.log(JSON.stringify(out));
"""
    proc = subprocess.run(
        [node_exe, "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(proc.stdout.strip())
    assert result["strongs"] == ["a"]
    assert result["lis"] == ["x", "y <script>alert(1)</script>"]
    assert result["scripts"] == 0
    assert result["links"] == [
        {
            "href": "https://shopdemo.example/help",
            "rel": "noopener noreferrer",
            "target": "_blank",
        }
    ]
    assert "[md](https://shopdemo.example)" in result["fullText"]
    assert "<script>alert(1)</script>" in result["fullText"]
