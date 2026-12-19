# Phase 6: Adapt to the provided frontend code

STATUS: DRAFT. Finalize this prompt after the frontend code is provided. Do not run it before then.

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-06-frontend-adapt
Depends on: Phase 5 merged into main, and the frontend code provided by the project owner.
Provided code location in the repository: {PROVIDED_FRONTEND_PATH}

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Use the provided frontend code as the user interface. Change it only where needed to match the backend API contract and the security rules. Keep the provided design.

## Tasks
1. Read the provided code at `{PROVIDED_FRONTEND_PATH}` completely before changing anything.
2. Map each part of the provided UI to the API contract:
   - the request body `{message, history}`,
   - the response `{reply, tools_used}`,
   - the error codes `400`, `401`, `413`, `429`, `502`, `500`, and the fallback reply.
   Write the mapping to `docs/qa/frontend_api_mapping.md`.
3. Make the provided UI follow these rules, even where its original code does otherwise:
   - model and user text is inserted with `textContent`, never `innerHTML`,
   - the customer ID comes from the session or a constant that is replaced in production, not typed by the user,
   - the message limit is 2000 characters,
   - the last 10 text turns are sent as history,
   - error states from Phase 5 requirements FE-14 to FE-18 are shown.
4. Keep the provided design (colours, layout, components). Change only what the rules above require.
5. If the provided code calls an endpoint or field that the backend does not have, do not add it to the backend in this phase. List the difference in `docs/qa/frontend_api_mapping.md` under "Open differences" and stop for review.
6. Run the same tests as Phase 5, plus:
   - no external script or font is loaded,
   - the widget works with `?debug=1`.

## Checks before commit
- `ruff check .`, `black --check .`, `pytest` all pass.
- Load the page in a browser and send one message to a running server. Confirm the reply appears.

## Git steps
1. `git checkout -b phase-06-frontend-adapt`
2. Commit in logical steps, for example:
   - `docs(frontend): map provided ui to api contract`
   - `refactor(widget): use safe text rendering and session identity`
   - `fix(widget): align error states with api codes`
3. `git push -u origin phase-06-frontend-adapt`
4. `git checkout main && git pull && git merge --no-ff phase-06-frontend-adapt && git push origin main`

## Acceptance criteria
- The provided design is kept, except where the rules above require a change.
- Every backend error code has a visible, tested UI state.
- The open differences list is empty, or each item is reviewed by the owner.
