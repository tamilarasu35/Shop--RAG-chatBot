# Phase 1: Modular backend and API contract

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-01-backend-api
Depends on: Phase 0 merged into main.

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Move the single-file prototype into a package with clear modules, and make the API match the contract in `docs/02_engineering.md` section 7.

## Functionality for this phase
- `POST /chat` accepts a message and optional history, validates them, runs the tool-use loop, and returns the reply and the tools used.
- Invalid input is rejected with a clear error before the model is called.
- Errors use one response shape everywhere: `{"error": "<code>", "detail": "<short text>"}`.
- A health endpoint reports that the service is running.
- The model name comes from configuration, with `claude-haiku-5-5` as the default.

## Tasks
1. Create the package layout:
   ```
   app/
     __init__.py
     main.py        FastAPI app, routes, exception handlers, static mount
     schemas.py     Pydantic request and response models
     llm.py         Anthropic client, tool-use loop (max 5 iterations)
     tools.py       tool definitions and dispatch (search and orders are stubs that call the modules from later phases)
     config.py      reads environment variables with defaults
     errors.py      error codes and the exception class used by routes
   ```
   Keep `app.py` as a thin entry point so `uvicorn app:app` still works.
2. `schemas.py`:
   - `ChatRequest`: `message` is a string of 1 to 2000 characters after trimming; `history` is a list of at most 10 items, each with `role` set to `user` or `assistant` and `content` of 1 to 2000 characters.
   - `ChatResponse`: `reply` (string) and `tools_used` (list of objects with `name` and `input`).
3. `config.py`: `LLM_MODEL` (default `claude-haiku-5-5`), `LLM_MAX_TOKENS` (default 1024), `TOOL_LOOP_LIMIT` (default 5). Read every value from the environment.
4. `llm.py`:
   - Create the Anthropic client once, not per request.
   - Run the tool loop as in the prototype.
   - If the loop reaches its limit without a final answer, return the documented fallback reply with status 200 and the tools used so far (section 7.1 of the engineering doc).
   - If the Anthropic call raises an error, return `502` with code `upstream_llm_error`. Do not expose the provider's error text to the client.
5. Error handling in `main.py`:
   - Request validation errors return `400` with code `invalid_request`.
   - Message longer than 2000 characters returns `413` with code `message_too_long`.
   - Unexpected errors return `500` with code `internal_error`, with no stack trace in the response.
6. Add `GET /health` that returns `{"status": "ok"}`. This endpoint is an addition for deployment checks.
7. Logging: log the request ID, endpoint, status code, duration, tool names, and tool result counts. Do not log message text or history.
8. Keep the static widget mounted at `/`, as before.
9. Tests in `tests/` using a fake LLM client (monkeypatch the client), so tests need no network or key:
   - a valid request returns 200 with `reply` and `tools_used`,
   - an empty message returns 400,
   - a 2001-character message returns 413,
   - an invalid history role returns 400,
   - history with 11 items returns 400,
   - an upstream exception returns 502 and does not contain the exception text,
   - a model that always asks for tools returns the fallback reply after 5 loops,
   - `/health` returns 200.

## Checks before commit
- `ruff check .`, `black --check .`, `pytest` all pass.
- `uvicorn app:app` starts without errors (run it briefly, then stop it).
- Existing benchmark cases are not run in this phase (they need the live API).

## Git steps
1. `git checkout -b phase-01-backend-api`
2. Commit in logical steps, for example:
   - `refactor(api): split app into package modules`
   - `feat(api): add request validation and error shape`
   - `feat(api): add health endpoint and config module`
   - `test(api): add endpoint tests with fake llm client`
3. `git push -u origin phase-01-backend-api`
4. `git checkout main && git pull && git merge --no-ff phase-01-backend-api && git push origin main`

## Acceptance criteria
- Every error response has the `error` and `detail` fields.
- Tests pass without network access or an API key.
- No message text appears in logs.
