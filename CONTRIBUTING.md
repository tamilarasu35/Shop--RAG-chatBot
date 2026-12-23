# Contributing

Thanks for working on the ShopDemo Support Assistant. This guide covers how we branch, commit, review, and test. Read [docs/02_engineering.md](docs/02_engineering.md) before changing anything that touches customer data or tools.

## Ground rules

1. **Customer scoping is not negotiable.** Any code path that returns personal data must take the customer ID from the server-side identity, never from the model's output or the request body. Changes that touch scoping need a second reviewer and new isolation tests.
2. **Never commit secrets.** No API keys, tokens, or real customer data in code, tests, fixtures, or screenshots. `.env` is git-ignored; use `.env.example` for new variables.
3. **Document decisions.** A change that alters architecture, data storage, or security behavior needs an ADR entry in `docs/02_engineering.md` (section 4).
4. **Keep the benchmark green.** Isolation cases must pass 100% before merge.

## Branching

| Branch | Purpose | Rules |
|---|---|---|
| `main` | Always deployable | Protected. Merge by pull request only. |
| `feature/<short-name>` | New feature | Branch from `main`. |
| `fix/<short-name>` | Bug fix | Branch from `main`. |
| `docs/<short-name>` | Documentation only | Branch from `main`. |
| `security/<short-name>` | Security fix | Branch from `main`. Keep details private until fixed. |
| `release/<version>` | Release preparation | Only version bumps and changelog edits. |

Keep branches short-lived. Rebase on `main` before opening a pull request if the branch is more than a few days old.

## Commit messages

We use Conventional Commits:

```
<type>(<scope>): <short summary in imperative mood>

<optional body: what changed and why, wrapped at 72 characters>

<optional footer: issue references, breaking changes>
```

**Types:** `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `security`

**Scopes (examples):** `api`, `widget`, `retrieval`, `orders`, `eval`, `docs`, `infra`

Examples:

```
feat(orders): add optional date range to get_my_orders
fix(api): return 400 on empty message
test(eval): add injection case for retrieved review text
security(orders): reject customer_id that does not match session
```

Breaking changes add `BREAKING CHANGE:` in the footer and a changelog entry.

## Pull request checklist

Copy this into the pull request description and tick each item.

- [ ] Summary explains the change and the reason for it.
- [ ] Linked to a user story or issue (see `docs/01_product.md` section 2).
- [ ] Tests added or updated for the change.
- [ ] `python eval/run_eval.py` run locally. Isolation pass rate is 100%. Note any other changes in the description.
- [ ] No secrets, keys, or real customer data in the diff.
- [ ] Any new tool or data access follows server-side identity injection (ADR-003).
- [ ] Any new dependency is pinned in `requirements.txt` and its license is recorded.
- [ ] Documentation updated: README, API spec, data model, or ADRs as needed.
- [ ] `CHANGELOG` entry added under "Unreleased" for user-facing or breaking changes.
- [ ] Security impact reviewed. If the change touches auth, scoping, retrieval of user content, or logging, a security reviewer is assigned.

## Review rules

- One approval is required. Two approvals are required for changes to scoping, authentication, migrations, or the tool loop.
- Reviewers check the security items first, then correctness, then style.
- The author resolves all review comments or explains why they are not resolved.
- Do not merge your own pull request.

## Coding standards

- Python: follow PEP 8. Use type hints on public functions. Format with `black` and lint with `ruff` before committing.
- Keep the tool loop readable. Prefer explicit code over clever abstractions (ADR-005).
- Do not catch and silence exceptions around tool calls. Return a clear error result to the model or raise an error.
- Log tool names and counts, not message content or personal data.
- Frontend: keep `static/assistant.html` and `static/store/` self-contained. No new external scripts without a review of the security impact.

## Testing guidelines

There are three kinds of test. All must pass before merge.

| Test type | Where | What it checks | Run with |
|---|---|---|---|
| Benchmark | `eval/benchmark.json` | End-to-end answers, tool use, isolation | `python eval/run_eval.py` (server running) |
| Unit | `tests/` (to be added) | Scoping function, date-range filter, retrieval chunking | `pytest` |
| Manual | Widget in a browser | Layout, error message, multi-turn follow-up | Checklist in the pull request |

**Rules for new tests**

- Every bug fix adds a failing test first, then the fix.
- Every new tool adds at least one isolation case: a request that tries to reach another customer's data.
- Every new policy or order behavior adds at least one positive case and one negative case.
- Use synthetic customers and orders only. Do not copy production records into tests.
- Multilingual cases must be checked by a native speaker before they count toward any published result.

**Run the benchmark three times** when you change prompts, tool descriptions, or the model. The model's output varies between runs. Record the pass counts for each run in the pull request.

## Documentation style

- Write in plain English, short sentences, and active voice.
- Put each decision in an ADR, not in a code comment.
- Keep tables for structured facts and prose for reasoning.
- Mark anything not yet implemented as "planned" or "Phase 2".

## Getting help

Open an issue with the label that matches the area (`api`, `widget`, `eval`, `docs`, `security`). For security problems, do not open a public issue. Contact the security owner listed in `docs/02_engineering.md` section 8.8.
