# QA Bug Log (Phase 8)

## BUG-001
- **Severity:** low
- **Status:** Fixed (`daba756`)
- **Steps to reproduce:** Open `http://127.0.0.1:<port>/` in Chromium/Chrome and inspect the browser console.
- **Expected:** Zero console errors on page load.
- **Actual:** Browser logged `Failed to load resource: the server responded with a status of 404 (Not Found)` for `/favicon.ico` because `static/index.html` had no favicon link.
- **Fix:** Added `<link rel="icon" href="data:,">` to `static/index.html` (permitted by existing `img-src 'self' data:` CSP).
- **Verification:** `tests/test_browser_ui.py::test_viewports_render_without_console_errors_or_overflow` passed across `1280x800`, `768x1024`, and `390x844` viewports with zero console errors.
