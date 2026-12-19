# Phase 4: Security controls

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-04-security-controls
Depends on: Phase 1 and Phase 2 merged into main.

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Protect the API from abuse and from browser-based attacks, and make sure logs and errors do not expose personal data.

## Functionality for this phase
- Each customer and each client IP has a request limit per minute. Going over it returns `429` with a `Retry-After` header.
- Only origins in an allow-list may call the API from a browser.
- Responses include basic security headers.
- Logs never contain message text, customer IDs in clear text beyond what is needed, or contact details.

## Tasks
1. `app/ratelimit.py`:
   - An in-memory sliding-window limiter with two buckets: per customer ID and per client IP.
   - Limits from config: `RATE_LIMIT_PER_USER_PER_MIN` (default 20) and `RATE_LIMIT_PER_IP_PER_MIN` (default 60).
   - Going over a limit returns `429`, code `rate_limited`, body `{"error": "rate_limited", "detail": "...", "retry_after_s": <int>}`, and header `Retry-After`.
   - Apply it to `POST /chat` only.
   - Use a lock so it is safe with multiple threads. Document in the module docstring that a shared store (for example Redis) is needed when running several server processes.
2. CORS (`app/main.py`):
   - Read `CORS_ALLOWED_ORIGINS` (comma-separated). Empty means no CORS headers are added.
   - Allow methods `GET` and `POST`, header `Content-Type` and `X-User-Id`. Do not allow credentials unless the config sets it explicitly (add `CORS_ALLOW_CREDENTIALS`, default false).
   - Never use `*` as an origin.
3. Security headers on every response:
   - `X-Content-Type-Options: nosniff`
   - `Referrer-Policy: strict-origin-when-cross-origin`
   - `X-Frame-Options: DENY`
   - `Content-Security-Policy` for HTML pages: `default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'`. The `unsafe-inline` entries are temporary because the widget is still one HTML file. Add a comment saying Phase 5 removes them.
4. Input safety:
   - Remove NUL characters and other control characters (except newline and tab) from the message and history before use.
   - Do not change the meaning of other text.
5. Logging redaction (`app/logging_utils.py`):
   - A filter that masks email addresses, phone-like numbers (7 or more digits), and any `sk-ant-` string in log messages.
   - Confirm that no log call in the code passes message text or history.
6. Errors:
   - No stack traces or exception text in any response.
   - Unknown routes return `404` with code `not_found`.
7. Tests:
   - the 21st request in a minute for one customer returns 429 with `Retry-After`,
   - a different customer is not affected by another customer's limit,
   - a request from a disallowed origin gets no `Access-Control-Allow-Origin` header,
   - an allowed origin gets its own origin echoed back, not `*`,
   - security headers are present on `/` and on `/chat`,
   - a control character in the message is removed,
   - the log filter masks an email address and an `sk-ant-` key,
   - an unknown route returns 404 with the error shape.

## Checks before commit
- `ruff check .`, `black --check .`, `pytest` all pass.

## Git steps
1. `git checkout -b phase-04-security-controls`
2. Commit in logical steps, for example:
   - `feat(security): add per-user and per-ip rate limiting`
   - `feat(security): restrict cors to configured origins`
   - `feat(security): add security headers and csp`
   - `feat(logging): redact personal data in log output`
   - `test(security): add limit, cors, header and redaction tests`
3. `git push -u origin phase-04-security-controls`
4. `git checkout main && git pull && git merge --no-ff phase-04-security-controls && git push origin main`

## Acceptance criteria
- All tests in this phase pass.
- No response contains a stack trace.
- The API still works with the default configuration in demo mode.
