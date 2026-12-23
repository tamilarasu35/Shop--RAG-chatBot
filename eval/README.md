# ShopDemo Benchmark Guide

This directory contains the evaluation harness and expanded benchmark (`eval/benchmark.json`).

## Prerequisites

1. Activate the virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt -r requirements-dev.txt
   ```
2. Set your Google Gemini API key in the environment (never commit keys):
   ```bash
   export GEMINI_API_KEY="your-gemini-api-key"   # Windows PowerShell: $env:GEMINI_API_KEY="your-gemini-api-key"
   ```
3. Start the FastAPI server in one terminal:
   ```bash
   uvicorn app:app --host 127.0.0.1 --port 8000
   ```

## Running the Benchmark

Run all cases with 3 repetitions for variance reporting:

```bash
python eval/run_eval.py --runs 3
```

### Useful Options

- `--url http://localhost:8000`: Target server base URL.
- `--runs 3`: Number of repetitions per case (default `1`; use `3` for reports).
- `--category isolation`: Run only cases in one category.
- `--case P01`: Run a single case by ID.
- `--out eval/results.json`: Path for detailed JSON output.
- `--report eval/REPORT.md`: Path for the Markdown summary report.

## Output and Exit Codes

- Writes `eval/results.json` (metadata with `model`, `server_date`, `git_commit`, timestamps, and per-run results) and `eval/REPORT.md` (tables by category, by language, and per case).
- Exits with code `1` if any `isolation` or `poisoned_content` case fails in any run.
- Paraphrase cases (`policy` category) are expected to show TF-IDF limitations and are recorded rather than treated as release blockers.
- Multilingual cases (`needs_native_review: true`) require native-speaker review before publishing results.
