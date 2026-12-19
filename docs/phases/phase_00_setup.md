# Phase 0: Repository setup

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-00-setup

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Set up the repository so every later phase has the same tools, layout, and checks.

## Tasks
1. The repository is empty. The owner places the prototype files in a folder named `starter/` in the workspace. Copy them into the repository root, keeping their paths:
   - app.py, requirements.txt, README.md, CONTRIBUTING.md, .env.example
   - static/index.html
   - data/faq.md, data/orders.json
   - eval/benchmark.json, eval/run_eval.py
   - docs/01_product.md, docs/02_engineering.md, docs/03_project_pack.md, docs/phases/
   After copying, delete the `starter/` folder so it is not committed.
2. Add `.gitignore` that excludes: `.env`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.ruff_cache/`, `eval/results.json`.
3. Add `requirements-dev.txt` with: pytest, httpx, ruff, black. Pin versions.
4. Add `pyproject.toml` with ruff and black settings: line length 100, target Python 3.11.
5. Add `.github/workflows/ci.yml`. On push and on pull request it must:
   - set up Python 3.11,
   - install `requirements.txt` and `requirements-dev.txt`,
   - run `ruff check .`,
   - run `black --check .`,
   - run `pytest`.
   The benchmark runner is not run in CI, because it needs a live API key.
6. Create `tests/__init__.py` and `tests/test_smoke.py`. The smoke test checks that `app.py` exists and that `data/faq.md` and `data/orders.json` are present and parse.
7. Update the "Repository layout" section of `README.md` so it matches the actual files.

## Checks before commit
- `ruff check .` passes.
- `black --check .` passes (run `black .` first if needed).
- `pytest` passes.
- No file contains a real key. Search for `sk-ant-` and fix any match.

## Git steps
0. The repository has no commits yet. Create the first commit on `main` with the `README.md` and `.gitignore` only (Conventional Commit: `chore(repo): initialise repository`), then push `main` with `git push -u origin main`.
1. `git checkout -b phase-00-setup`
2. Commit in logical steps, for example:
   - `chore(repo): add prototype files and docs`
   - `chore(tooling): add gitignore, lint and format config`
   - `ci: add github actions workflow for lint and tests`
   - `test(smoke): add repository smoke test`
3. `git push -u origin phase-00-setup`
4. `git checkout main && git pull && git merge --no-ff phase-00-setup && git push origin main`

## Acceptance criteria
- CI workflow file is valid YAML and runs the three checks.
- All checks pass locally.
- `main` on origin contains this phase's commits.
