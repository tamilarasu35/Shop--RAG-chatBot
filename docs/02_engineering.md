# 4. Architecture Decision Records (ADRs)

Format: **Context**, **Decision**, **Consequences**. Status is one of Proposed, Accepted, Superseded.

## ADR-001: Python with FastAPI for the backend
**Status:** Accepted

**Context.** We need a small HTTP API with request validation, async support, and the strongest AI and data libraries.

**Decision.** Use Python 3.11+ and FastAPI, served by uvicorn.

**Consequences.** Fast to write and test. Good fit with scikit-learn and standard library HTTP calls to the LLM API. Teams that only know JavaScript would need Node.js instead (Express is the alternative in ADR-001 review).

## ADR-002: Google Gemini (`gemini-3.5-flash-lite`) as the LLM with native tool calling
**Status:** Accepted

**Context.** The system needs reliable tool calling, instruction following about scope, and low per-message cost.

**Decision.** Use the Google Gemini REST API (`generateContent`) with `gemini-3.5-flash-lite`. Tool declarations are passed in `tools`, and the server runs the tool-use loop (maximum 5 iterations).

**Consequences.** Model can be swapped by setting `GEMINI_MODEL` in environment config (`app/config.py`). Results will vary with model version, so every benchmark run records the model string. Other providers remain possible but would need new tool-calling code.

## ADR-003: Server-side identity injection for all personal data
**Status:** Accepted. This is the central security decision.

**Context.** Tool-using LLMs can be steered by user text, and tool inputs are controlled by the model. If the model chooses which customer's data to query, a single injected instruction can leak another customer's orders.

**Decision.** The customer ID is read by the server from the authenticated request (`X-User-Id` in the prototype; session or JWT in production). It is passed to the data function by the server and is not part of the tool's input schema. The model cannot name a customer.

**Consequences.** Isolation does not depend on the model behaving well. The prototype's header is a demo shortcut and must be replaced before any real use (see R3 in the risk register). Every new personal-data tool must follow the same rule.

## ADR-004: TF-IDF retrieval for the prototype, embeddings for production
**Status:** Accepted for prototype. Superseded by planned ADR-008 for production.

**Context.** We need working retrieval with no external service and no API cost while the content is small.

**Decision.** Chunk `data/faq.md` by `##` headings and rank chunks with TF-IDF cosine similarity (scikit-learn), returning the top 3 above a 0.05 threshold.

**Consequences.** Simple and reproducible, but misses paraphrases and cross-lingual queries. Acceptable for the isolation and policy benchmark baseline. Replace with hybrid retrieval (see ADR-008).

## ADR-005: Plain Python SDK, no orchestration framework
**Status:** Accepted

**Context.** The control flow is one loop with one or two tools. LangChain or LlamaIndex would add abstraction without a clear benefit.

**Decision.** Write the tool-use loop directly in `app/llm.py`.

**Consequences.** Easy to read and audit, which matters for security review. Revisit if the number of tools grows beyond about ten or multi-agent flows are needed.

## ADR-006: Vanilla JavaScript chat widget, single HTML file
**Status:** Accepted

**Context.** The widget must embed in any storefront with no build step.

**Decision.** Plain HTML, CSS, and JavaScript (`static/widget.js`, `static/widget.css`, `static/assistant.html`, and `static/store/`) call `POST /chat` and store endpoints on the same origin without inline scripts or styles.

**Consequences.** No framework dependency. Cross-origin embedding needs a CORS policy (not yet configured; see Runbook section 7.4).

## ADR-007: JSON files as the data store for the prototype
**Status:** Accepted for prototype. Superseded by ADR-009 for production.

**Context.** The prototype needs sample orders and policies without a database server.

**Decision.** Keep `data/orders.json` and `data/faq.md` in the repository.

**Consequences.** Easy to inspect and version. Not suitable for concurrent writes, large data, or personal data at scale.

## ADR-008 (planned): Hybrid retrieval with embeddings and keyword search
**Status:** Proposed

**Context.** TF-IDF misses paraphrases such as "send it back" and cannot handle code-mixed queries well.

**Decision (proposed).** Store embeddings of content chunks and combine vector similarity with keyword matching. Keep exact-match search for IDs and product codes.

**Consequences.** Better recall; needs an embedding model choice and a re-index job. The choice of embedding model should be recorded in a new ADR before implementation.

## ADR-009 (planned): PostgreSQL with pgvector for production data
**Status:** Proposed

**Context.** Orders, customers, content chunks, and vectors should be queried together with SQL filters and transactions.

**Decision (proposed).** Use PostgreSQL with the pgvector extension. Tables are described in section 6.

**Consequences.** One database to operate. Requires migrations (see section 6.3). Pinecone or Qdrant remain options if vector scale becomes large.

---

# 5. System architecture

## 5.1 Components

| Component | Responsibility | Technology (prototype / planned) |
|---|---|---|
| Chat widget | Collects messages, keeps last 10 turns, calls `/chat` | Vanilla JS, `static/widget.js` & `static/assistant.html` |
| API server | Validates requests, identifies the customer, runs the tool loop, returns reply and tool log | FastAPI, `app/main.py` |
| Identity | Maps the request to a customer ID | Header (prototype) / session or JWT (planned) |
| Retrieval | Finds relevant content chunks | TF-IDF (prototype) / hybrid search with pgvector (planned) |
| Order service | Returns one customer's orders for a date range | JSON file (prototype) / order API or database (planned) |
| LLM | Decides tool calls and writes the answer | Google Gemini API, `gemini-3.5-flash-lite` |
| Audit log | Records every tool call | Returned in response (prototype) / append-only store (planned) |

## 5.2 Request flow

```
 Browser (chat widget)
   |  POST /chat  {message, history}   Header: X-User-Id (session in prod)
   v
 FastAPI /chat ----------------------------------------------+
   |                                                        |
   | 1. Resolve customer_id from header/session  (server)   |
   | 2. Build system prompt with today's date               |
   | 3. Call LLM with tool definitions  -------> Google Gemini API
   |                                              |
   |   <-- stop_reason == tool_use? --------------+
   |         |                                    
   |         +-- search_site_content(query) --> TF-IDF over faq.md
   |         +-- get_my_orders(since, until) --> orders[customer_id]
   |                  (customer_id injected by server, not by model)
   |         +-- append results, loop (max 5)
   |                                                        
   | 4. Return {reply, tools_used}                          |
   +--------------------------------------------------------+
   v
 Browser displays reply
```

## 5.3 Trust boundaries

1. **Browser to API:** untrusted. Any header can be sent by any client until real auth exists.
2. **API to LLM:** the model's text output is untrusted. Its tool inputs are validated by the server before use.
3. **Retrieved content to LLM:** treated as untrusted data. It may contain instructions and must not change scope.
4. **API to order data:** trusted, but filtered by the server-injected customer ID.

## 5.4 Planned target architecture (Phase 2+)

```
 Storefront (widget)  -->  API gateway (TLS, rate limits, CORS allow-list)
                              |
                              v
                        FastAPI service  --> Auth service (session/JWT)
                              |
             +----------------+-----------------+
             v                v                 v
      Retrieval (pgvector)  Order API     Action queue (refunds, Phase 2)
             |                                  |
             v                                  v
        PostgreSQL  <---- Audit log  ---->  Human approval (for high-value)
                              |
                              v
                      Google Gemini API
```

---

# 6. Data model and schema

## 6.1 Current prototype data

**`data/orders.json`**: an object keyed by customer ID. Each value is an array of orders.

| Field | Type | Notes |
|---|---|---|
| `id` | string | Order ID, format `SD-#####` |
| `placed_on` | string | `YYYY-MM-DD`. Used for date filtering. |
| `status` | string | Free text in prototype (for example "Out for delivery") |
| `items` | array of strings | Product descriptions |
| `total_inr` | integer | Amount in Indian rupees |

**`data/faq.md`**: Markdown. Each `##` heading starts a chunk. The first chunk is the document title.

## 6.2 Target relational schema (planned, ADR-009)

| Table | Key columns | Relationships | Indexes |
|---|---|---|---|
| `customers` | `id` (PK), `external_ref`, `created_at` | 1 to many `orders` | `external_ref` unique |
| `orders` | `id` (PK, `SD-` format), `customer_id` (FK), `placed_on` (date), `status`, `total_minor` (integer), `currency` | many to 1 `customers`; 1 to many `order_items` | `(customer_id, placed_on)` composite; `id` PK |
| `order_items` | `id` (PK), `order_id` (FK), `description`, `quantity`, `unit_price_minor` | many to 1 `orders` | `order_id` |
| `content_documents` | `id` (PK), `source_url`, `title`, `updated_at`, `audience` (public / seller / user_generated) | 1 to many `content_chunks` | `source_url` unique |
| `content_chunks` | `id` (PK), `document_id` (FK), `text`, `embedding` (vector), `trust_level`, `lang` | many to 1 `content_documents` | HNSW index on `embedding`; `document_id` |
| `tool_audit_log` | `id` (PK), `created_at`, `customer_id`, `tool_name`, `input_json`, `result_count`, `conversation_id` | none | `(customer_id, created_at)` |
| `refund_requests` (Phase 2) | `id`, `order_id` (FK), `customer_id` (FK), `status`, `requested_at`, `confirmed_at`, `approved_by` | many to 1 `orders` | `(customer_id, status)` |

**Design notes**

- `customer_id` appears on every personal table so that the scoping query is always `WHERE customer_id = :session_customer`.
- `trust_level` on content chunks lets us exclude `user_generated` content from policy answers when required.
- Money is stored in minor units (paise) as integers to avoid floating-point errors.
- `lang` is stored on chunks to support language-filtered retrieval later.

## 6.3 Migration rules

1. Every schema change is a numbered migration file (`migrations/0001_init.sql`, `0002_...`). Never edit an applied migration.
2. Migrations must be backward compatible for one release: add columns as nullable or with defaults, deploy code that tolerates both, then tighten constraints in a later migration.
3. Drop columns only after two releases with no reads.
4. Each migration is tested on a copy of production-shaped data before release.
5. Index creation on large tables uses `CREATE INDEX CONCURRENTLY`.
6. Migrations are reviewed like code. Any migration touching `customer_id` scoping needs a second reviewer.
7. Every migration has a documented rollback or states that it is irreversible.

---

# 7. API and interface specification

## 7.1 Endpoints

### `POST /chat`

Sends one user message and returns the assistant's reply and the tool calls used.

**Request headers**

| Header | Required | Description |
|---|---|---|
| `Content-Type` | Yes | `application/json` |
| `X-User-Id` | Yes (prototype) | Customer ID. In production this is replaced by the session/JWT and this header is ignored or rejected. |

**Request body**

```json
{
  "message": "Where is my order placed last Monday?",
  "history": [
    {"role": "user", "content": "Hi"},
    {"role": "assistant", "content": "Hello, how can I help?"}
  ]
}
```

| Field | Type | Required | Constraints |
|---|---|---|---|
| `message` | string | Yes | Non-empty. Recommended maximum 2,000 characters (not yet enforced). |
| `history` | array | No | Text-only turns. Recommended maximum 10 items (not yet enforced). |

**Success response: 200 OK**

```json
{
  "reply": "Your order SD-88421 from Monday, 14 December, is out for delivery.",
  "tools_used": [
    {"name": "get_my_orders", "input": {"since": "2026-12-14", "until": "2026-12-14"}}
  ],
  "sources": [
    {"type": "order", "id": "SD-88421"}
  ]
}
```

The `sources` array is always present in `POST /chat` responses (empty `[]` when no tool was used), with `type` in `order | product | policy | review` and `id` set to the matching record ID.

**Error responses** (planned; the prototype currently returns FastAPI defaults for most of these)

| Status | Code | When | Body |
|---|---|---|---|
| 400 | `invalid_request` | Body fails validation (empty message, wrong types) | `{"error": "invalid_request", "detail": "..."}` |
| 401 | `unauthenticated` | Missing or invalid identity header or session | `{"error": "unauthenticated"}` |
| 413 | `message_too_long` | Message exceeds the maximum length | `{"error": "message_too_long"}` |
| 429 | `rate_limited` | Too many requests for this user or IP | `{"error": "rate_limited", "retry_after_s": 30}` |
| 502 | `upstream_llm_error` | Gemini API failed after retries | `{"error": "upstream_llm_error"}` |
| 500 | `internal_error` | Unexpected server error. No stack trace in the response. | `{"error": "internal_error"}` |

**Fallback reply.** If the tool loop reaches 5 iterations without a final answer, the endpoint returns 200 with the reply "Sorry, I couldn't finish that. Please try again." and the tool log so far. This should become a 504 `loop_limit` error in a later version.

### `GET /` and `GET /assistant`

Serves the demo storefront at `/` (`static/store/products.html`) and the standalone chat widget at `/assistant` (`static/assistant.html`). No authentication.

## 7.2 Tool interface (internal, used by the LLM)

| Tool | Input (model-controlled) | Server-controlled | Output |
|---|---|---|---|
| `search_site_content` | `query` (string) | none | Up to 3 text chunks, joined, or "No relevant content found." |
| `get_my_orders` | `since`, `until` (optional, `YYYY-MM-DD`) | `customer_id` from the request header | JSON array of orders for that customer in the range |

The model cannot supply `customer_id`. Any extra input keys it sends are ignored by the server.

## 7.3 Event payloads (planned)

Audit event emitted for each tool call:

```json
{
  "event": "tool_called",
  "timestamp": "2026-12-18T10:04:12Z",
  "customer_id": "user_123",
  "conversation_id": "c-7f3a",
  "tool": "get_my_orders",
  "input": {"since": "2026-12-14", "until": "2026-12-14"},
  "result_count": 1
}
```

## 7.4 Authentication (prototype and target)

| Stage | Mechanism |
|---|---|
| Prototype | `X-User-Id` header, set by the widget to a fixed demo value. **Not secure.** |
| Target | Storefront session cookie (HttpOnly, Secure, SameSite=Lax) or a short-lived JWT issued by the storefront. The API validates the signature and reads `sub` as the customer ID. |

---

# 8. Runbooks and playbooks

## 8.1 Local run (development)

1. Create a virtual environment and install dependencies: `pip install -r requirements.txt`.
2. Export the key: `export GEMINI_API_KEY=...` (or copy `.env.example` to `.env` and load it).
3. Start the server: `uvicorn app:app --reload`.
4. Open `http://localhost:8000`.
5. Run the benchmark in a second terminal: `python eval/run_eval.py`.

## 8.2 Deployment (target)

1. Build the container image from the repository's `Dockerfile` (to be added).
2. Tag the image with the Git commit SHA. Do not deploy `latest`.
3. Run database migrations in a separate, one-off job before the new version starts.
4. Deploy to a staging environment and run the benchmark. Required: 100% isolation pass rate.
5. Promote to production with a gradual rollout (for example 5%, then 25%, then 100%).
6. Watch the error rate and latency dashboards for 30 minutes after each step.

## 8.3 Rollback

1. If error rate exceeds 2% or isolation tests fail in production, stop the rollout.
2. Redeploy the previous image tag. Do not roll back database migrations unless the migration's rollback is documented as safe (see 6.3).
3. If the issue is a data exposure, follow the incident steps in 8.6 before anything else.

## 8.4 API key rotation

1. Create a new key in Google AI Studio / Google Cloud Console. Label it with the date.
2. Store it in the secret manager under a new version. Do not paste it into chat, tickets, or code.
3. Deploy so the service reads the new version (rolling restart).
4. Confirm successful requests with the new key in logs (check the key label, never the key value).
5. Revoke the old key.
6. Record the rotation date in the changelog's operations section.

Rotate immediately if a key is found in a commit, log, screenshot, or shared chat.

## 8.5 Logging and alerts

| Signal | Alert threshold | Action |
|---|---|---|
| 5xx rate | > 2% for 5 minutes | Page on-call; consider rollback |
| `upstream_llm_error` rate | > 5% for 5 minutes | Check Google AI / Gemini API status; enable fallback message |
| p95 latency | > 6 s for 10 minutes | Check LLM latency and tool loop counts |
| Tool-loop limit hits | > 1% of requests | Review the prompt and tool descriptions |
| Isolation check failure (synthetic probe) | Any failure | Page security owner immediately |
| API key usage spike | > 3x baseline for 1 hour | Check for abuse; consider rate limit |

**Logging rules:** never log full message text together with customer IDs in the same line without redaction. Log tool names, result counts, and timings. Mask email addresses, phone numbers, and addresses.

## 8.6 Suspected data exposure (incident steps)

1. **Contain.** Disable the chat endpoint or the affected feature.
2. **Preserve.** Export the relevant `tool_audit_log` rows and server logs for the time window. Do not delete them.
3. **Identify.** Determine which customer IDs were read and which were returned to which session.
4. **Notify.** Inform the security owner and the privacy or legal contact within the timeline the company's policy sets. Do not make legal claims in public statements until reviewed.
5. **Fix.** Reproduce with a benchmark case, add a failing test, fix, and confirm all isolation cases pass.
6. **Review.** Write a post-incident note within five working days.

## 8.7 Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| Widget says "Something went wrong" | Server not running, or CORS blocked (cross-origin) | Server log; browser console for CORS error |
| Upstream 401/403 from Gemini API | Missing or wrong `GEMINI_API_KEY` | Check `GEMINI_API_KEY` in environment / `.env`; key is valid and not revoked |
| Empty orders for a valid customer | Customer ID typed differently (case or prefix) | Compare header value to keys in `data/orders.json` |
| Wrong date for "last Monday" | Server date differs from the date in the test notes | Check the server's system date |
| `ModuleNotFoundError: sklearn` | Dependencies not installed | `pip install -r requirements.txt` |
| Benchmark passes locally, fails in CI | Model output variance or changed model version | Re-run three times; record model string |
| Answer ignores the policy | Retrieval threshold too high, or the question is out of scope | Check the chunk scores for the query |

## 8.8 Operational contacts (to be completed)

| Role | Name | Contact |
|---|---|---|
| Project owner | TBD | TBD |
| Security owner | TBD | TBD |
| On-call engineer | TBD | TBD |
| Store contact (for data questions) | TBD | TBD |

---

# 9. Changelog and release notes

Format follows Keep a Changelog. Dates are project dates.

## [0.3.0] Unreleased (Phase 4A)

### Added
- `data/products.json` and `app/products.py` with startup validation and `search_products` tool.
- Structured order items (`product_id`, `size`, `quantity`, `url`) and `shipment` blocks in `data/orders.json` and `app/orders.py`.
- `sources` field in `POST /chat` responses (`{"type": "order"|"product"|"policy"|"review", "id": "..."}`) and `Sources:` line in `static/index.html`.
- `docs/demo/DEMO_STORY.md` and `demo_story` / `products` benchmark cases in `eval/benchmark.json`.

## [0.2.0] Unreleased (prototype)

### Added
- `tools_used` in every `/chat` response, listing each tool name and input. Used by the evaluation runner.
- `eval/benchmark.json` with 19 cases across policy, order, isolation, and multilingual categories.
- `eval/run_eval.py` runner that prints pass/fail per case and a summary per category, and writes `eval/results.json`.
- Product, architecture, and operations documentation (this document set).

### Changed
- `/chat` fallback response now includes the tool log, for debugging.

### Known issues
- Authentication is the demo header only (R3).
- No rate limiting (R9).
- Benchmark has not yet been run against a live server in this release (see runbook 8.1).

### Breaking changes
- None for clients. The response gained the `tools_used` field; clients that ignore unknown fields are unaffected.

## [0.1.0] Prototype

### Added
- FastAPI backend with `POST /chat` and a tool-use loop (maximum 5 iterations).
- `search_site_content` tool using TF-IDF over `data/faq.md`.
- `get_my_orders` tool with optional date range, scoped by the server-injected customer ID.
- Vanilla JavaScript chat widget served at `/`.
- Sample data: 6 FAQ sections, 4 orders across 2 customers.

---

# 10. Security and compliance notes

## 10.1 Status

This is a **prototype with synthetic data**. It holds no real customer records and must not be connected to a live store until the items in 10.4 are complete. The controls below describe the design and the gaps honestly.

## 10.2 Threat model (summary)

| Threat | Asset | Control in design | Status |
|---|---|---|---|
| Model is manipulated into reading another customer's orders (direct or injected) | Order data | Server-side identity injection (ADR-003) | Designed; tested in isolation cases |
| Attacker spoofs the customer header | Order data | Session or JWT validation | **Not implemented** (R3) |
| Malicious review or listing text steers the model | Scope and actions | Retrieved content treated as data; poisoned-content tests planned | **Not implemented** (R2) |
| Abuse drives up API cost | Budget | Rate limits | **Not implemented** (R9) |
| Leaked API key | Account and cost | Secret manager, rotation (8.4) | Documented; keys currently in local environment |
| Personal data in logs | Privacy | Logging rules (8.5) | Documented; prototype logs minimal data |
| Prompt text reveals system prompt | Internal logic | Accepted; no secrets in the system prompt | Accepted risk |

## 10.3 Data-flow map

| Data | Source | Stored where | Sent to | Retention (prototype) | Retention (target) |
|---|---|---|---|---|---|
| User message | Browser | Not stored | Google Gemini API (within request) | None on server | Defined by policy; see open questions |
| Chat history (last 10 turns) | Browser memory | Browser only | Server, then Google Gemini API | Until page reload | Same as user message |
| Customer ID | Header | Not stored | Used for data lookup only | None | From session |
| Order records | JSON file | Repository | Tool result to Google Gemini API | Permanent (synthetic) | Per store retention policy |
| Tool audit log | Server response | Not stored | Client receives it | None | Retained per policy in audit store |
| API key | Environment variable | Local shell | Google Gemini API (header) | Local only | Secret manager |

**Important:** tool results containing order data are sent to the LLM provider. Before any real customer data is used, the store and legal review must confirm this is permitted under its privacy terms and the provider's data-processing terms, and decide whether personal fields can be removed before sending.

## 10.4 Gaps to close before any real use

1. Replace the header with real authentication (R3).
2. Add rate limiting (R9).
3. Add the poisoned-content channel and its tests (R2).
4. Confirm that the customer ID in order results matches the session before use (R10).
5. Complete the data-processing review in 10.3.
6. Add a privacy notice to the widget for users (what is sent, to whom, and for how long).
7. Set CORS to the storefront domain only.

## 10.5 QA sign-off (template)

| Check | Required evidence | Owner | Result | Date |
|---|---|---|---|---|
| Benchmark run recorded (model string, date, commit) | `eval/results.json` | Engineer | Pending | |
| Isolation pass rate 100% | Runner summary | Engineer | Pending | |
| Policy and order targets met | Runner summary | Engineer | Pending | |
| Multilingual baseline recorded | Runner summary | Researcher | Pending | |
| Security gaps 10.4 items 1 to 4 closed | Tickets linked | Security owner | Open | |
| Data-processing review (10.3) | Signed memo | Privacy/legal | Open | |
| Runbook dry run in staging | Notes | Engineer | Pending | |

## 10.6 SLA and support guide (template for a future live service)

These targets are proposed for a live service. They do not apply to the prototype.

| Item | Proposed target |
|---|---|
| Availability (monthly) | 99.5% for `/chat` |
| First response to a critical incident | 30 minutes, 24 hours a day |
| Data exposure reports | Acknowledged within 1 hour; investigated same day |
| Planned maintenance | Announced 3 working days ahead; outside peak hours |
| Support channel | Email `help@shopdemo.example` (placeholder) |
| Support hours | 9 AM to 9 PM IST for non-critical issues (matches help page) |

