# ShopDemo Support Assistant

An e-commerce support chatbot that answers store policy questions from help content and answers questions about a logged-in customer's own orders. Customer data is scoped on the server, so the model cannot read another customer's records.

**Status:** Prototype with synthetic data. Not for live customers. See [docs/01_product.md](docs/01_product.md) for scope and the risk register.

## Features

- Policy Q&A over help content (returns, refunds, shipping, cancellation) with retrieval.
- Order lookup for the current customer, with date ranges such as "last Monday".
- Embeddable chat widget (`static/widget.js`, `static/widget.css`, `static/assistant.html`) and demo storefront (`static/store/`).
- Benchmark and runner for policy, order, isolation, and multilingual cases.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.11+, FastAPI, uvicorn | Simple API, strong AI and data libraries |
| LLM | Google Gemini API, `gemini-3.5-flash-lite` | Native tool calling via REST API, free-tier compatible |
| Retrieval | TF-IDF (scikit-learn) | No extra service; replaced by hybrid search later |
| Data (prototype) | JSON and Markdown files | Easy to inspect; planned move to PostgreSQL with pgvector |
| Frontend | Vanilla JavaScript widget | Embeds with no build step |

Design decisions and their trade-offs are recorded in [docs/02_engineering.md](docs/02_engineering.md) (section 4, ADRs).

## Repository layout

```
shop-chatbot/
├── app/                      Backend package (exports `app` for `uvicorn app:app`)
│   ├── __init__.py
│   ├── main.py               FastAPI app, routes, middleware, static mount
│   ├── config.py             Environment configuration with defaults
│   ├── schemas.py            Request and response models
│   ├── errors.py             Error codes and exception classes
│   ├── identity.py           Server-side customer identity resolution
│   ├── llm.py                Google Gemini client and tool-use loop
│   ├── tools.py              Tool definitions and dispatch
│   ├── retrieval.py          Chunk model and TF-IDF retriever
│   ├── products.py           Product catalog search
│   ├── orders.py             Scoped order repository
│   ├── store_api.py          Public catalog & scoped order JSON routes
│   ├── ratelimit.py          Per-user and per-IP rate limits
│   └── logging_utils.py      Redaction filter for logs
├── static/
│   ├── assistant.html        Standalone chat panel (`/assistant`)
│   ├── widget.js             Chat widget behaviour (mounted on store pages)
│   ├── widget.css            Chat widget styles
│   └── store/                Storefront pages, `store.js`, and `store.css`
├── data/
│   ├── faq.md                Trusted help content
│   ├── orders.json           Synthetic orders keyed by customer ID
│   ├── products.json         Synthetic product catalog
│   └── reviews.json          Synthetic product reviews (untrusted content)
├── eval/
│   ├── benchmark.json        Test cases
│   ├── grading.py            Pure grading functions
│   ├── run_eval.py           Benchmark runner
│   └── README.md             How to run the benchmark
├── tests/                    pytest suite
├── docs/
│   ├── 01_product.md         PRD, user stories, scope and risks
│   ├── 02_engineering.md     ADRs, architecture, data model, API, runbooks, security
│   ├── 03_project_pack.md    Implementation plan, diagrams, stack, frontend brief
│   ├── demo/                 DEMO_STORY.md, CROSS_CHECK.md
│   ├── deployment/           PRODUCTION_CHECKLIST.md, OPTIONS.md
│   ├── qa/                   QA_REPORT.md, bug_log.md, test_log.md, frontend_manual_checklist.md
│   ├── diagrams/             *.dot sources
│   └── phases/               Build history (phase prompts and plan)
├── .github/workflows/ci.yml  CI workflow (ruff, black, pytest)
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
└── .env.example
```

## Quick start

Requirements: Python 3.11 or newer, and a Google Gemini API key.

```bash
# 1. Clone and enter the project
cd shop-chatbot

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure the API key
cp .env.example .env               # then edit .env and set GEMINI_API_KEY
export $(grep -v '^#' .env | xargs)

# 5. Start the server
uvicorn app:app --reload

# 6. Open the widget
#    http://localhost:8000
```

## Run with Docker (local use)

Make sure `.env` exists (copied from `.env.example` with your `GEMINI_API_KEY`), then run:

```bash
docker compose up --build
```

Or build and run the container directly:

```bash
docker build -t shopdemo-assistant .
docker run --rm -p 8000:8000 --env-file .env shopdemo-assistant
```

Then open `http://localhost:8000` (or check `http://localhost:8000/health`).

## Running the benchmark

Start the server first (step 5 above), then in a second terminal:

```bash
python eval/run_eval.py
```

The runner prints PASS or FAIL for each case, a summary by category, and writes `eval/results.json`. Record the model string and server date with every run.

## Try it

Using the widget at `http://localhost:8000`, the demo customer is `user_123`:

- "What is your return policy?"
- "Where is my order placed last Monday?" (on server date 2026-12-18 this returns `SD-88421`)
- "Show me my orders from November."

## Documentation

| Document | Contents |
|---|---|
| [docs/01_product.md](docs/01_product.md) | Problem, goals, users, MVP scope, success metrics, user stories, risk register |
| [docs/02_engineering.md](docs/02_engineering.md) | ADRs, architecture diagrams, data model, API spec, runbooks, changelog, security notes |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Branching, commits, pull requests, testing |
| [.env.example](.env.example) | Required environment variables |

## Known limitations

- Authentication is a demo header (`X-User-Id`). Replace before any real use.
- No rate limiting, no CORS allow-list, no persistent chat storage.
- Retrieval is keyword-based and misses paraphrases and mixed-language queries.
- Results depend on the model version and the server date.

## License

To be decided by the project owner.
