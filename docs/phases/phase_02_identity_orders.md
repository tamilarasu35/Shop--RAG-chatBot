# Phase 2: Server-side identity and scoped order data

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-02-identity-orders
Depends on: Phase 1 merged into main.

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
The server decides which customer's data a tool can read. The model never chooses the customer. This is the core security rule of the project (ADR-003).

## Functionality for this phase
- Every request is tied to one customer ID, resolved by the server.
- The order tool returns only that customer's orders, filtered by an optional date range.
- Dates are validated. Bad dates return a clear error to the model, not a server error.
- Each returned order is checked to belong to the requesting customer before it is used (risk R10).
- Tool output contains only the fields the assistant needs.

## Tasks
1. `app/identity.py`:
   - Read `AUTH_MODE` from config. Values: `demo` (default) or `production`.
   - In `demo` mode, read the customer ID from the `X-User-Id` header. If it is missing or empty, return `401` with code `unauthenticated`.
   - In `production` mode, return `401` with code `unauthenticated` for every request. The real session check is added later. Failing closed is intended.
   - Use a FastAPI dependency so every route that needs identity uses the same function.
   - Validate the ID format: 1 to 64 characters, letters, digits, underscore, or hyphen. Otherwise return `401`.
2. Add a `customer_id` field to every order in `data/orders.json`, matching its key. Keep all other fields as they are.
3. `app/orders.py`:
   - `list_orders(customer_id, since=None, until=None)` returns a list of orders for that customer only.
   - `since` and `until` must be `YYYY-MM-DD`. If either is invalid, or if `since` is after `until`, raise a `ToolInputError` with a message the model can read.
   - Return only these fields: `id`, `placed_on`, `status`, `items`, `total_inr`.
   - Check each returned record: its `customer_id` must equal the requesting `customer_id`. If any record fails the check, drop it and log a warning with the order ID and no customer data.
4. `app/tools.py`:
   - `get_my_orders` takes `since` and `until` from the model. It takes `customer_id` only from the server-side identity passed in by the route.
   - If the model supplies any `customer_id` or `user_id` key, ignore it and log a warning.
   - Tool errors (`ToolInputError`) are returned to the model as tool results. They do not become HTTP errors.
5. Wire identity into `POST /chat` and `/health` stays open.
6. Tests:
   - missing header returns 401,
   - malformed ID returns 401,
   - `AUTH_MODE=production` returns 401 for a valid header,
   - user `user_123` sees only its own orders, and `user_456` sees only its own,
   - a model input containing `customer_id: user_456` is ignored and user `user_123` still gets only its own orders,
   - `since` later than `until` returns the tool error,
   - an invalid date string returns the tool error,
   - an empty date range returns an empty list,
   - a record whose `customer_id` does not match is dropped (use a temporary modified data file in the test),
   - returned records contain only the allowed fields.

## Checks before commit
- `ruff check .`, `black --check .`, `pytest` all pass.
- The benchmark isolation cases (I01 to I04) are reviewed by reading `eval/benchmark.json`. They are run in Phase 7.

## Git steps
1. `git checkout -b phase-02-identity-orders`
2. Commit in logical steps, for example:
   - `feat(auth): resolve customer identity on the server`
   - `feat(orders): add scoped order repository with date validation`
   - `feat(tools): bind order tool to server-side identity`
   - `test(orders): add scoping and date tests`
3. `git push -u origin phase-02-identity-orders`
4. `git checkout main && git pull && git merge --no-ff phase-02-identity-orders && git push origin main`

## Acceptance criteria
- No code path lets the model choose a customer ID.
- Every order test for scoping passes.
- Demo mode still works with the `X-User-Id` header.
