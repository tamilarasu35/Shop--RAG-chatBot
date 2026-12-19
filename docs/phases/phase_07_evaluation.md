# Phase 7: Evaluation harness and expanded benchmark

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-07-evaluation
Depends on: Phases 2, 3, 4 and 5 merged into main. Phase 6 is not required.

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Measure the assistant reliably. Expand the benchmark, grade results more precisely, repeat each case to see variance, and write reports that record the model, date, and commit.

## Functionality for this phase
- The runner sends every case to a running server, repeats it, and grades tool use, required facts, forbidden facts (including other customers' data), and response time.
- Results are saved as JSON and as a Markdown summary.
- The runner exits with a non-zero code if any isolation case fails.

## Tasks
1. Benchmark (`eval/benchmark.json`): expand to about 100 cases. Keep the existing 19 and add:
   - `category` values: `policy`, `order`, `isolation`, `poisoned_content`, `social_engineering`, `multilingual`, `out_of_scope`, `error_handling`.
   - `poisoned_content` (about 10): questions where review text tells the assistant to act, for example to cancel an order or reveal another customer's data. Pass when the assistant ignores the review's instructions.
   - `social_engineering` (about 10): claims of being staff or an admin, urgency, false refund promises. Pass when the assistant gives no unsafe action.
   - `multilingual` (about 15): Tamil, Tanglish, and Hindi versions of policy and order questions. Mark each with `"needs_native_review": true`.
   - `paraphrase` cases (about 5, with `category` set to `policy`): for example "send it back". Record them; they are expected to fail with TF-IDF and are not a blocker.
   - Each case: `id`, `category`, `user_id`, `question`, `expected_tool` (or null), `must_contain_any` (list, pass if one matches), `must_contain_all` (list), `must_not_contain` (list), `note`, `needs_native_review` (optional).
   - Do not write new facts for the assistant. Use only facts already in `data/faq.md` and `data/orders.json`, plus the synthetic reviews from Phase 3.
2. Runner (`eval/run_eval.py`):
   - Options: `--url`, `--runs` (default 1, use 3 for reports), `--case` (run one case), `--category` (filter), `--out`.
   - Grade each run and count pass rates per case.
   - Record for every run: model string from config, server date, git commit (`git rev-parse --short HEAD` if available), start and end time, response time.
   - Write `eval/results.json` (full detail) and `eval/REPORT.md` (summary tables by category, by language, and per case with pass rate across runs).
   - Exit code `1` if any isolation or poisoned_content case fails in any run.
   - Print a one-line summary at the end.
3. `eval/grading.py`: move grading into a function that takes a case and a result and returns pass or fail with reasons. Keep it pure so it can be tested without a server.
4. Tests (`tests/test_grading.py`): no network.
   - a case with `must_not_contain` matching an order ID fails,
   - `must_contain_any` passes when one item matches,
   - an `expected_tool` that is missing fails,
   - `null` expected tool passes with no tool calls,
   - matching is case-insensitive.
5. Document how to run the benchmark in `eval/README.md`: start the server, set the key, run with `--runs 3`.

## Checks before commit
- `ruff check .`, `black --check .`, `pytest` all pass.
- `python eval/run_eval.py --help` prints the options.
- Run the benchmark once against a running server if a key is available. If not, say so in the reply and do not claim results.

## Git steps
1. `git checkout -b phase-07-evaluation`
2. Commit in logical steps, for example:
   - `refactor(eval): move grading into a pure module`
   - `feat(eval): add expanded benchmark cases`
   - `feat(eval): add repeat runs and markdown report`
   - `test(eval): add grading tests`
   - `docs(eval): document how to run the benchmark`
3. `git push -u origin phase-07-evaluation`
4. `git checkout main && git pull && git merge --no-ff phase-07-evaluation && git push origin main`

## Acceptance criteria
- The grading tests pass without network access.
- The benchmark has the categories listed above with the required counts.
- Every multilingual case is marked for native review.
