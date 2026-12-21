# QA Report (Phase 8)

## 1. Scope
Multi-situation QA across functional user stories (`US-01` to `US-06`), input edge cases, security controls, resilience, Playwright browser UI across three viewports, `axe-core` accessibility, 20-request concurrency performance, and log redaction.

## 2. Environment
- **Python:** `3.10.10` (`.venv`)
- **Browser:** Google Chrome `159.0.8154.108` via Playwright `1.66.1` (`channel="chrome"`)
- **Accessibility scanner:** `axe-playwright-python` `0.1.9`
- **Configured LLM model string:** `claude-haiku-5-5`
- **Branch / Commit at fix:** `phase-08-qa` (`daba756`)

## 3. Results by Area

| Area | Passed | Failed | Blocked | Notes |
|---|---|---|---|---|
| Functional & API | 1 | 0 | 0 | All unit/API suites green with fake LLM |
| Input edge cases | 4 | 0 | 0 | Lengths, history, Unicode/special chars, dates |
| Security & headers | 2 | 0 | 0 | Isolation, rate limit, CORS, security headers |
| Resilience | 1 | 0 | 0 | 502 error masking and malformed data startup check |
| Browser UI (Playwright) | 2 | 0 | 0 | 3 viewports, interactions, 401/429, `?debug=1`, link safety |
| Accessibility (`axe-core`) | 1 | 0 | 0 | 0 critical or serious violations |
| Performance (20 concurrent) | 1 | 0 | 0 | `p95=318.6ms` (`min=238.2ms`, `p50=298.9ms`, `max=318.7ms`) |
| Logging redaction | 1 | 0 | 0 | No message text, email, phone, or `sk-ant-` leaked |
| Live benchmark (`--runs 3`) | 0 | 0 | 1 | Blocked: `ANTHROPIC_API_KEY` not set in environment |

## 4. Open Bugs
- **Critical:** 0
- **High:** 0
- **Medium:** 0
- **Low:** 0 (`BUG-001` fixed in `daba756`)

## 5. Known Limitations & Untested Items
- **Live LLM benchmark (`eval/run_eval.py --runs 3`)**: Blocked because `ANTHROPIC_API_KEY` is not configured in this environment. Live model behavior, prompt-injection resistance under the live model, and 20s upstream timeout UX must be measured once an API key is supplied.
- **Demo authentication (`AUTH_MODE=demo`)**: Uses `X-User-Id` header; `AUTH_MODE=production` fails closed with `401` until real session/JWT verification is added.
- **In-memory rate limiting**: Per-process only; multi-worker deployments require a shared store such as Redis.
- **TF-IDF retrieval**: Keyword-based; paraphrase queries and cross-script retrieval are known limitations.
- **Playwright Chromium download**: Bundled Chromium download hit `ENOSPC` on `C:` drive; browser tests run against installed system Chrome (`channel="chrome"`).

## 6. Recommendation
**Ready for Phase 9 (Deployment readiness)** to prepare containerization and production checklists, with a **gate** that `python eval/run_eval.py --runs 3` must be executed with a live `ANTHROPIC_API_KEY` (and 0 `isolation`/`poisoned_content` failures) before any external deployment.
