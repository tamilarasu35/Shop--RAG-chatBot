# Phase 9: Deployment readiness (no deployment)

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-09-deploy-readiness
Depends on: Phase 8 merged into main with its QA report.

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- Do not deploy anything. Do not use cloud credentials. Do not create cloud resources.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Prepare the project so a deployment can happen later, once the deployment decision is made. Nothing is deployed in this phase.

## Tasks
1. `Dockerfile`:
   - base image `python:3.11-slim`,
   - install from `requirements.txt` only,
   - run as a non-root user,
   - no secrets copied into the image; `.dockerignore` excludes `.env`, `.git`, `eval/results.json`, `docs/qa/*.png`, and test caches,
   - the start command is `uvicorn app:app --host 0.0.0.0 --port 8000`,
   - a `HEALTHCHECK` that calls `/health`.
2. `docker-compose.yml` for local use only: one service, reads `.env`, exposes port 8000. State in a comment that it is for local testing.
3. `docs/deployment/PRODUCTION_CHECKLIST.md`: a checklist covering:
   - `AUTH_MODE=production` and a real session check implemented (block if not),
   - `CORS_ALLOWED_ORIGINS` set to the storefront domain,
   - rate limits set and reviewed,
   - secrets in the secret manager, key rotation date recorded,
   - HTTPS terminated at the platform, HSTS configured there,
   - logs reviewed for personal data (use the redaction filter),
   - data-processing review from `docs/02_engineering.md` section 10.3 signed off,
   - rollback steps from the runbook,
   - benchmark run recorded against the release commit.
4. `docs/deployment/OPTIONS.md`: a short comparison of three hosting options (container platform with managed PostgreSQL, serverless, a virtual machine). For each: fit with this app, operational effort, cost driver, and risks. Do not choose one. The owner chooses after QA.
5. Update `README.md` with a "Run with Docker" section for local use.
6. Update `CONTRIBUTING.md` only if a new check was added.
7. Add a CHANGELOG entry under a new version heading that lists what the project delivered in Phases 0 to 9. Do not add a release date.

## Checks before commit
- `docker build .` succeeds, if Docker is available. If not, say so in the reply.
- `ruff check .`, `black --check .`, `pytest` all pass.
- No file contains a real key or secret. Search for `sk-ant-` and fix any match.

## Git steps
1. `git checkout -b phase-09-deploy-readiness`
2. Commit in logical steps, for example:
   - `build: add dockerfile and dockerignore`
   - `chore(local): add compose file for local testing`
   - `docs(deploy): add production checklist and hosting options`
   - `docs: add docker run instructions and changelog entry`
3. `git push -u origin phase-09-deploy-readiness`
4. `git checkout main && git pull && git merge --no-ff phase-09-deploy-readiness && git push origin main`

## Acceptance criteria
- The image builds, if Docker is available.
- The checklist has an item for every blocker found in QA.
- Nothing was deployed.
