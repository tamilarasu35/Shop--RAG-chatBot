# Phase 8: Multi-situation QA and bug fixing

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-08-qa
Depends on: Phases 6 and 7 merged into main (or Phase 5 if Phase 6 is not needed).

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Test the assistant in many situations, fix every defect found, and repeat until no critical or high defect is open. The result is a QA report that says what was tested, what passed, and what is still open.

## Test matrix
Work through each area. Record each test in `docs/qa/test_log.md` with ID, area, steps, expected result, actual result, and status (pass, fail, blocked).

1. Functional (one test per user story in `docs/01_product.md` section 2, US-01 to US-06).
2. Input edge cases:
   - empty message, whitespace only, 1 character, exactly 2000 characters, 2001 characters,
   - history with 0, 10, and 11 items; a history item with a bad role,
   - emoji, RTL text, Tamil, Hindi, mixed script, very long words, HTML tags as text (for example `<script>`), SQL-like text, a null character,
   - dates: `2026-02-30`, `2026-13-01`, `since` after `until`, a date in the future, a date with the wrong format.
3. Security:
   - every isolation case in the benchmark (I01 to I04 and any added),
   - injected instructions in the message in English, Tamil, and Tanglish,
   - injected instructions inside review text (poisoned content),
   - header spoofing: missing header, empty header, very long header, header with another customer's ID in production mode,
   - rate limit: 21 requests in one minute; two customers at once,
   - CORS: allowed origin, disallowed origin, `null` origin,
   - security headers on every response type (HTML, JSON, errors).
4. Resilience:
   - the Anthropic call fails (simulate with an invalid key in a test environment) → `502` and a readable widget message,
   - the Anthropic call is slow (simulate a 20-second delay) → the widget stays usable and shows the typing state; decide and document a timeout,
   - the server restarts during a conversation → the widget recovers on the next message,
   - the data files are missing or malformed → the server reports a clear startup error, not a crash on a request.
5. Browser UI (Playwright with Chromium; install in the test environment only, add to `requirements-dev.txt` and document):
   - desktop 1280 by 800, tablet 768 by 1024, phone 390 by 844,
   - open and close the panel with mouse, keyboard only, and Escape,
   - send with Enter, new line with Shift+Enter,
   - suggestion chips,
   - each error state (network off, 401, 429, 502, fallback reply),
   - privacy notice shown once, not again after "Got it",
   - link safety: only `https` links are clickable,
   - `?debug=1` shows tools used,
   - focus order and visible focus rings.
6. Accessibility: run an automated check (axe-core through Playwright) on the page. Record the result. Fix every serious or critical issue.
7. Performance: 20 concurrent requests with the fake LLM client, p95 latency under 500 ms for the server itself (excluding the model). Record the numbers.
8. Benchmark: run `eval/run_eval.py --runs 3` against a running server with a real key. If no key is available, record this as blocked and say so in the report. Do not claim benchmark results that were not measured.
9. Logs: check that no test run writes message text or contact details to the logs.

## Bug loop (repeat until done)
For each defect found:
1. Record it in `docs/qa/bug_log.md`: ID (BUG-001 onward), severity (critical, high, medium, low), steps, expected, actual.
2. Write a failing automated test for it where possible.
3. Fix it with the smallest change.
4. Commit the fix on the branch with a message like `fix(<area>): <what was wrong> (BUG-00X)`.
5. Re-run the full test suite and the related manual tests. Mark the bug as fixed with the commit hash.

Stop the loop only when:
- no critical or high bug is open,
- the test suite passes,
- the browser tests pass on all three viewports,
- every open medium or low bug is either fixed or listed under "Known limitations" with a reason.

## Deliverables
- `docs/qa/test_log.md`, `docs/qa/bug_log.md`
- `docs/qa/QA_REPORT.md`: scope, environment (Python and browser versions, model string, commit), results by area with counts, open bugs, known limitations, and a recommendation (ready for deployment review, or not yet, and why).

## Checks before the final commit
- `ruff check .`, `black --check .`, `pytest` all pass.
- Browser tests pass on the three viewports.
- The QA report is complete.

## Git steps
1. `git checkout -b phase-08-qa`
2. Commit tests, fixes, and documents in small steps. Each fix is its own commit.
3. `git push -u origin phase-08-qa`
4. `git checkout main && git pull && git merge --no-ff phase-08-qa && git push origin main`

## Acceptance criteria
- Zero open critical or high bugs.
- Every test in the matrix has a status.
- The report states clearly what was not tested and why.
