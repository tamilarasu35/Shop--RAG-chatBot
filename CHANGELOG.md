# Changelog

All notable changes to ShopDemo Support Assistant are documented in this file.

## [0.4.0] - Unreleased

### Added
- **Phase 0 (Repository setup):** Initialized repository layout, `.gitignore`, `pyproject.toml` (Ruff/Black), `requirements-dev.txt`, GitHub Actions CI (`.github/workflows/ci.yml`), and smoke tests (`tests/test_smoke.py`).
- **Phase 1 (Modular backend & API contract):** Split monolithic `app.py` into `app/` (`config.py`, `errors.py`, `schemas.py`, `tools.py`, `llm.py`, `main.py`), added `GET /health`, standardized JSON error responses (`400`, `413`, `502`, `500`), and request logging without message/history text.
- **Phase 2 (Server-side identity & scoped orders):** Added `app/identity.py` (`AUTH_MODE` demo vs fail-closed production, `X-User-Id` validation) and `app/orders.py` (`YYYY-MM-DD` validation, per-customer scoping, owner verification, field allow-listing).
- **Phase 3 (Retrieval with trust levels):** Added `app/retrieval.py` (`Chunk` dataclass, TF-IDF `Retriever` with audience filtering) and `data/reviews.json` (8 synthetic reviews including 3 injection cases wrapped in `<untrusted_user_content>`).
- **Phase 4 (Security controls):** Added `app/ratelimit.py` (thread-safe sliding-window per-user and per-IP rate limiting with `429` + `Retry-After`), `app/logging_utils.py` (`RedactionFilter` for emails, 7+ digit numbers, `sk-ant-` keys), strict CORS allow-list, security headers + CSP, control-character sanitization, and `404 not_found` handling.
- **Phase 4A (Demo store & source tags):** Added `data/products.json` and `app/products.py` (`search_products`), structured order items and `shipment` blocks in `data/orders.json`, `sources` tags in `POST /chat`, clarifying-question prompt rules, and `docs/demo/DEMO_STORY.md`.
- **Phase 5 & Phase 6 (Chat widget adapted from Google Stitch):** Built CSP-compliant `static/index.html`, `static/widget.css`, and `static/widget.js` with no external scripts/fonts and no `innerHTML`, matching the Stitch design tokens, standalone demo view, privacy notice, suggestion chips, inline error/rate-limit states, `?debug=1` mode, and accessibility support.
- **Phase 7 (Evaluation harness & expanded benchmark):** Extracted pure grading into `eval/grading.py`, expanded `eval/benchmark.json` to 101 cases across 10 categories (with `needs_native_review: true` on all 15 multilingual cases), added repeat runs (`--runs`), `eval/REPORT.md` generation, and `eval/README.md`.
- **Phase 8 (Multi-situation QA & bug fixing):** Added edge-case, concurrency performance, Playwright browser UI (3 viewports), and `axe-core` accessibility tests; fixed `BUG-001` (`/favicon.ico` 404 console error); documented `docs/qa/test_log.md`, `docs/qa/bug_log.md`, and `docs/qa/QA_REPORT.md`.
- **Phase 9 (Deployment readiness):** Added `Dockerfile` (`python:3.11-slim`, non-root `appuser`, `HEALTHCHECK`), `.dockerignore`, local-only `docker-compose.yml`, `docs/deployment/PRODUCTION_CHECKLIST.md`, `docs/deployment/OPTIONS.md`, and Docker run instructions in `README.md`.
- **Phase 4D (Cleanup):** Removed unused files and the Anthropic provider path.
