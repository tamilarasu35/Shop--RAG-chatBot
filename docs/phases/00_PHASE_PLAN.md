# ShopDemo Support Assistant: Phase Plan

Each phase has its own prompt file for Antigravity. Each phase ends with a commit and a push to the GitHub repository before the next phase starts.

| Phase | Prompt file | Purpose | Depends on |
|---|---|---|---|
| 0 | phase_00_setup.md | Repository, tooling, CI, starting files | none |
| 1 | phase_01_backend_api.md | Modular backend and the API contract | 0 |
| 2 | phase_02_identity_orders.md | Server-side identity and scoped order data | 1 |
| 3 | phase_03_retrieval_trust.md | Retrieval with trust levels and untrusted review content | 1 |
| 4 | phase_04_security_controls.md | Rate limits, CORS, headers, safe logging | 1, 2 |
| 5 | phase_05_frontend_build.md | Chat widget built from the Stitch brief | 1 |
| 6 | phase_06_frontend_adapt.md | Adapt to the frontend code you provide | 5 and your code |
| 7 | phase_07_evaluation.md | Expanded benchmark, runner, results | 2, 3, 4, 5 |
| 8 | phase_08_qa_testing.md | Multi-situation QA, bug-fix loop until clean | 6, 7 |
| 9 | phase_09_deployment_readiness.md | Container and production checklist, no deploy | 8 |

Deployment is not part of any phase. It is decided after Phase 8 passes.

## Git flow for every phase

- One branch per phase: `phase-XX-<name>`.
- Commit in small steps using Conventional Commits.
- Push the branch to `origin`.
- When the full test suite passes on the branch, merge it into `main` with `--no-ff` and push `main`.
- Never force-push.

## Before Phase 0

Provide the GitHub repository URL. The repository is empty. Phase 0 starts from the prototype files that the owner places in a `starter/` folder in the workspace.

## Phase 6 note

Phase 6 needs the frontend code you will provide. Its prompt is finalized after you share that code.
