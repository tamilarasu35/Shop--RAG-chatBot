---
title: "ShopDemo Support Assistant"
subtitle: "Implementation Plan, Diagrams, Tech Stack, and Frontend Brief"
---

**Version:** 0.2 (prototype)
**Status:** Prototype with synthetic data. Not for live customers.

**Contents**

1. Implementation plan
2. Entity-relationship (ER) diagram
3. Workflow diagram
4. Tech stack and rationale
5. Frontend requirements and Stitch prompt

\newpage

# 1. Implementation plan

## 1.1 Goal of the build

Deliver a working support assistant that answers policy questions from help content and answers questions about a logged-in customer's own orders. Each phase ends with a measurable exit criterion from the benchmark in `eval/`.

## 1.2 Phases

| Phase | Weeks | Work | Exit criteria |
|---|---|---|---|
| **0. Scope and setup** | 1 | Confirm MVP scope, create repository, set up Python environment, secrets handling, and CI (lint and tests on each push). | Repo builds in CI; key stored in secret manager, not in code. |
| **1. Harden the prototype** | 1 to 2 | Replace demo header with a session-based identity stub that the real auth will plug into. Add the tool audit log. Add request validation and the error responses in the API spec. | All current benchmark cases pass. Audit rows written for every tool call. |
| **2. Knowledge ingestion** | 2 | Crawl or load help pages, extract text, chunk by heading, generate embeddings, store in pgvector. Add a re-index job. Store trust level and language on each chunk. | Retrieval recall at 3 at or above 90% on a policy question set (agreed with the store). |
| **3. Retrieval and answering** | 1 | Hybrid search (vector plus keyword). Relevance threshold with a "not sure, contact support" reply. Source link in each policy answer. | Policy accuracy at or above 90%. No answer invented when retrieval is empty. |
| **4. Order tools** | 1 to 2 | `get_my_orders` on the real order data (or a database copy). Server-side date resolution in the store's timezone. Customer-match check on every returned record. | Order accuracy at or above 90%. Isolation pass rate 100%. |
| **5. Security controls** | 1 (runs alongside phases 3 and 4) | Rate limits per user and IP. CORS allow-list. Poisoned-content channel: reviews and listings indexed as `user_generated` and treated as data. Expanded isolation cases. | Poisoned-content cases tested. Isolation pass rate 100% on the expanded set. |
| **6. Frontend** | 2 (runs from phase 2) | Design in Stitch from the brief in section 5, then implement the widget. Accessibility and multilingual checks. | Frontend acceptance criteria in section 5.5 met. |
| **7. Evaluation and research** | 2 | Expand benchmark to about 100 cases. Run each case three times. Report results by category and language. Native-speaker review of Tamil and Tanglish cases. | Results report with variance, failure analysis, and reproducible runner. |
| **8. Staging and release** | 1 | Container image, migrations, staging deployment, runbook dry run, gradual rollout plan. | Runbook dry run completed. Release sign-off checklist complete. |

**Total:** about 11 to 13 weeks for one engineer working full time. Phases 2 to 4 are the critical path. The frontend and evaluation work can run in parallel after phase 1.

## 1.3 Workstreams and owners

| Workstream | Responsibilities | Owner (to assign) |
|---|---|---|
| Backend | API, tool loop, identity, audit log, data access | Backend engineer |
| Data and retrieval | Ingestion, chunking, embeddings, pgvector, re-index job | Backend or data engineer |
| Frontend | Stitch design, widget, accessibility, responsive layout | Frontend engineer |
| Evaluation | Benchmark, multilingual cases, reporting | Researcher |
| Security and privacy | Threat model, data-flow review, isolation tests, sign-off | Security owner |

## 1.4 Milestones

| Milestone | Date (relative) | Meaning |
|---|---|---|
| M1 Hardened prototype | End of week 2 | Scoping and audit log in place; benchmark green |
| M2 Real retrieval | End of week 5 | pgvector retrieval with measured recall |
| M3 Real order data | End of week 7 | Order tool against real or copied data, isolation 100% |
| M4 Frontend complete | End of week 8 | Widget meets acceptance criteria |
| M5 Research baseline | End of week 10 | Benchmark results with variance published internally |
| M6 Staging release | End of week 12 | Staging sign-off, rollout plan approved |

## 1.5 Definition of done (every feature)

- Acceptance criteria from `docs/01_product.md` met.
- Benchmark cases added for the feature, including one isolation case where personal data is involved.
- Benchmark green, isolation pass rate 100%.
- Documentation updated (API spec, data model, ADR if a decision was made).
- Reviewed by a second engineer; security reviewer added for scoping, auth, or user content changes.

## 1.6 Key risks to schedule against

- **Real order API access** may arrive late. Mitigation: keep the mock data path working so phases 1 to 3 are not blocked.
- **Embedding model choice** needs a decision record before phase 2 starts (ADR-008).
- **Tamil and Tanglish review** needs a native speaker, who may not be available on the same timeline.
- **Model changes** by the provider can shift results. Pin the model string and re-run the benchmark after any change.

\newpage

# 2. Entity-relationship (ER) diagram

![ER diagram of the target schema](/tmp/fig/er.png){ width=100% }

## 2.1 Entities

| Entity | Purpose | Key fields |
|---|---|---|
| `customers` | One row per shopper. The root of all personal data. | `id`, `external_ref` (unique), `created_at` |
| `orders` | One row per order placed by a customer. | `id` (format `SD-#####`), `customer_id`, `placed_on`, `status`, `total_minor`, `currency` |
| `order_items` | Line items within an order. | `id`, `order_id`, `description`, `quantity`, `unit_price_minor` |
| `refund_requests` (Phase 2) | Refund or cancellation requests that wait for customer confirmation. | `id`, `order_id`, `customer_id`, `status`, `requested_at`, `confirmed_at`, `approved_by` |
| `tool_audit_log` | Record of every tool call made on behalf of a customer. | `id`, `customer_id`, `conversation_id`, `tool_name`, `input_json`, `result_count`, `created_at` |
| `content_documents` | Help pages, policies, and product text, with their audience. | `id`, `source_url` (unique), `title`, `updated_at`, `audience` |
| `content_chunks` | Passages of documents, with embeddings for search. | `id`, `document_id`, `text`, `embedding` (vector, HNSW index), `trust_level`, `lang` |

## 2.2 Relationships and rules

- A customer has many orders, refund requests, and audit rows. Every query for personal data filters on `customer_id` taken from the server-side session.
- An order has many items. Money is stored in minor units (paise) as integers.
- A document has many chunks. Chunks carry `trust_level`, so `user_generated` content can be excluded from policy answers.
- Indexes: `(customer_id, placed_on)` on orders for date-range lookups; HNSW on chunk embeddings; `(customer_id, created_at)` on the audit log.

## 2.3 Prototype mapping

The prototype stores this data in JSON files, not in a database:

| Target table | Prototype source |
|---|---|
| `customers` and `orders` | `data/orders.json`, keyed by customer ID |
| `order_items` | The `items` array inside each order (strings, not normalized) |
| `content_documents` and `content_chunks` | `data/faq.md`, split on `##` headings, with TF-IDF instead of embeddings |
| `tool_audit_log` | Not yet stored; tool calls are returned in the response as `tools_used` |
| `refund_requests` | Not built (Phase 2) |

\newpage

\newpage

# 3. Workflow diagram

![Chat request workflow](/tmp/fig/flow2.png){ width=100% }

## 3.1 Step-by-step

1. **Message.** The shopper types a message in the chat widget. The widget sends the message, the last 10 text turns, and the identity header or cookie to `POST /chat`.
2. **Identity.** The server resolves the customer ID from the session (or JWT in production). If there is no valid identity, the request stops with `401 unauthenticated` and no tool runs. Policy questions can still be answered for anonymous visitors in a later version.
3. **Prompt.** The server builds the system prompt, which includes today's date and the scoping rules.
4. **Model call.** The LLM receives the conversation and the tool definitions. It either answers or asks for a tool.
5. **Tool dispatch.** For `search_site_content`, the server searches the help content and returns the top three chunks. For `get_my_orders`, the server adds the customer ID from the session, ignores any customer ID the model supplied, and returns that customer's matching orders. Each call is recorded in the audit log.
6. **Loop.** The tool result is added to the conversation and the model is called again. The loop stops after five iterations.
7. **Reply.** When the model finishes, the server returns the reply and the list of tools used. If the loop limit is reached, the server returns a fallback reply.
8. **Display.** The widget shows the reply and keeps it in the local history.

## 3.2 Decision points

| Decision | Outcome if yes | Outcome if no |
|---|---|---|
| Valid identity? | Continue to the model | Return 401; no tool runs |
| Model stop reason is `tool_use`? | Dispatch the requested tools | Return the final reply |
| Loop count below five? | Call the model again | Return the fallback reply |
| Refund requested (Phase 2)? | Ask the customer to confirm before any change | Not applicable in MVP |

## 3.3 Safety properties of the workflow

- **Scope is set by the server.** The model chooses which tool to call and what date range to use. It cannot choose the customer.
- **Retrieved text is data.** Content from help pages and, later, reviews is passed to the model as tool output and never changes the scope or the tools available.
- **Every personal-data call is traceable.** The audit log (planned) records the customer, tool, inputs, and result count.

\newpage

# 4. Tech stack and rationale

## 4.1 Stack summary

| Layer | Choice | Version guidance | Why we chose it | Alternatives and when to choose them instead |
|---|---|---|---|---|
| **Language** | Python | 3.11 or newer | Strongest libraries for AI, data, and evaluation. One language for backend, data work, and the benchmark. | Node.js (TypeScript) if the storefront team is JavaScript-only. Go if throughput and a single binary matter more than AI tooling. |
| **Web framework** | FastAPI | Current stable | Request validation from type hints, automatic docs, async support, and simple testing. Matches the error model in the API spec. | Django if we need an admin panel and ORM out of the box. Flask for something smaller, with more manual validation. |
| **ASGI server** | uvicorn | Current stable | Standard server for FastAPI; supports reload in development. | Gunicorn with uvicorn workers for multi-process production setups. |
| **Validation** | Pydantic | Bundled with FastAPI | Defines the request and response shapes once. | Marshmallow or manual checks, but more code. |
| **LLM** | Anthropic Claude, `claude-haiku-5-5` | Pin the model string | Reliable tool calling and instruction following for scoped answers, at lower cost per message than larger models. The model string is pinned so results can be reproduced. | A larger Claude model if answers need more reasoning. OpenAI GPT models as a comparable option. Open models (Llama, Mistral) if data must stay on our own infrastructure, at the cost of more operations work. |
| **LLM SDK** | Anthropic Python SDK | Current stable | Official client; supports tool definitions and message types directly. | Calling the HTTP API directly if we want fewer dependencies. Orchestration frameworks (LangChain, LlamaIndex) were rejected for now because the tool loop is short and easier to audit when written by hand (ADR-005). |
| **Retrieval (prototype)** | TF-IDF with scikit-learn | Current stable | No external service, no API cost, reproducible. Good enough to prove the flow and to baseline isolation. | Replaced in phase 2 with embeddings and hybrid search, because TF-IDF misses paraphrases such as "send it back." |
| **Retrieval (target)** | Embeddings plus keyword search (hybrid) | Model to be chosen in an ADR | Captures meaning and still matches exact IDs and product codes. | Keyword-only search is simpler but misses paraphrases. Fine-tuning a model on store content was rejected: it goes stale when content changes and cannot cite sources. |
| **Database** | PostgreSQL 16 | Current supported version | One database for orders, customers, content, and vectors, with transactions and SQL filters for scoping. | MySQL if the store already runs it. A separate document store for content only if content volume becomes very large. |
| **Vector search** | pgvector (extension) | Current stable | Keeps vectors next to the data they must be filtered with, so `customer_id` and `trust_level` filters apply in one query. | Pinecone for a fully managed service with a separate vendor. Qdrant for large self-hosted deployments. Chroma for local development only. |
| **Migrations** | Versioned SQL files (or Alembic) | Current stable | Explicit, reviewable schema changes (see the migration rules in `docs/02_engineering.md`). | An ORM's auto-migrations, which hide changes and make rollback harder. |
| **Frontend** | Vanilla JavaScript widget, single HTML file | No build step | Embeds in any storefront with one script; no framework dependency; easy to review. | React or Web Components if the storefront already uses a framework. Stitch-generated code can be adapted to this approach. |
| **UI design** | Google Stitch | Current version | Fast way to generate and iterate on screen designs from a written brief (section 5). | Figma for teams that need a shared design system and developer handoff. |
| **Testing** | pytest for unit tests; the custom benchmark runner for end-to-end tests | Current stable | Standard Python testing; the benchmark is the real acceptance test for behavior and isolation. | Adding a test-generation framework is not needed at this stage. |
| **Lint and format** | ruff and black | Current stable | Fast, consistent code style, required by the contributing guide. | flake8 and isort if the team already uses them. |
| **Containers** | Docker | Current stable | Same environment in development, staging, and production. | Podman if the team prefers daemonless containers. |
| **CI** | GitHub Actions (or the team's existing CI) | Current stable | Runs lint, unit tests, and the benchmark on every pull request. | GitLab CI or Jenkins if the organization already uses them. |
| **Secrets** | Cloud secret manager | Provider's current service | Keeps the API key and database credentials out of code and images. | Environment variables injected by the orchestrator, if no secret manager is available. Never a committed `.env`. |
| **Hosting (target)** | Container platform with managed PostgreSQL and HTTPS | To be chosen | Simple rollouts, rollback, and managed backups. | Serverless functions if traffic is very spiky, though long tool loops and connection pooling are harder there. |

## 4.2 Stack decisions that matter most

1. **Simple, auditable control flow over a framework.** The tool loop is about 40 lines. Writing it directly lets a security reviewer read the whole path (ADR-005).
2. **Scoping in the server, not in the prompt.** This is the decision the research depends on. The stack supports it because the database query and the identity come from the server (ADR-003).
3. **One database for data and vectors.** Filters on customer and trust level apply in the same query as the vector search, so the scoping rule cannot be bypassed by a separate index.
4. **Pinned model and recorded runs.** Results are only comparable if the model string, server date, and commit are recorded with each benchmark run.

\newpage

# 5. Frontend requirements and Stitch prompt

## 5.1 Purpose

A chat widget that a shopper opens from any page of a storefront. It answers policy and order questions, makes the assistant's limits clear, and never displays data for a different customer. The same design also runs as a standalone page for testing.

## 5.2 Functional requirements

### Core chat

| ID | Requirement |
|---|---|
| FE-01 | A launcher button floats in the bottom-right corner and opens the chat panel. |
| FE-02 | The panel shows a header with the product name, a "New chat" action, and a close button. |
| FE-03 | Shoppers type a message in a text box and send it with the Send button or by pressing Enter. Shift+Enter inserts a new line. |
| FE-04 | Messages appear as bubbles: shopper messages aligned right, assistant messages aligned left. Messages stay in order and the view scrolls to the newest message. |
| FE-05 | The widget sends the last 10 text turns with each new message so follow-up questions work. |
| FE-06 | "New chat" clears the on-screen thread and the in-memory history. |
| FE-07 | Messages are limited to 2,000 characters, with a visible counter that appears near the limit. |
| FE-08 | Empty messages cannot be sent. |

### Empty state and suggestions

| ID | Requirement |
|---|---|
| FE-09 | The first view shows a short welcome message and three suggested questions as tappable chips: "Where is my order?", "What is your return policy?", and "Show my orders from November". |
| FE-10 | Tapping a chip sends that question as if the shopper typed it. |

### Loading and responses

| ID | Requirement |
|---|---|
| FE-11 | While a request is running, the Send button is disabled and a typing indicator appears in the thread. |
| FE-12 | Assistant replies are shown as plain text with line breaks preserved. Replies are never inserted as raw HTML. |
| FE-13 | Links in replies (for example, a link to the help center) are shown as links and open in a new tab. Only `https` links are allowed. |

### Error and limit states

| ID | Requirement |
|---|---|
| FE-14 | If the server is unreachable, show: "We couldn't reach the assistant. Check your connection and try again." with a Retry button that resends the last message. |
| FE-15 | If the server returns `401`, show: "Please sign in to see your orders. Policy questions still work." and a Sign in link. Sign-in is handled by the storefront. |
| FE-16 | If the server returns `429`, show: "You're sending messages quickly. Please wait a moment." and disable Send for the number of seconds in `retry_after_s`. |
| FE-17 | If the server returns a fallback reply after its loop limit, show it as a normal message with a "Contact support" button. |
| FE-18 | Any other error shows a generic message and the "Contact support" button. No technical details are shown to shoppers. |

### Trust and support

| ID | Requirement |
|---|---|
| FE-19 | On first open, show a privacy notice: "Your messages are processed by an AI service to answer your questions. Don't share payment details here." with a Got it button and a link to the privacy policy. The notice is shown again only after the shopper clears site data. |
| FE-20 | A "Talk to a person" link is always visible in the panel footer. It opens the support email (`help@shopdemo.example` as placeholder) and shows support hours (9 AM to 9 PM IST). |
| FE-21 | The assistant's answers are labelled "AI assistant" in the header or near each reply, so shoppers know they are not talking to a person. |

### Order display

| ID | Requirement |
|---|---|
| FE-22 | MVP: order answers appear as text in the thread. |
| FE-23 | Phase 2: when the API returns structured order data, show each order as a card with order ID, date, status, items, and total in rupees. The card design must be ready in the Stitch brief so it can be built without a redesign. |

### Phase 2 placeholder (design only)

| ID | Requirement |
|---|---|
| FE-24 | Design a confirmation dialog for cancellation or refund: order ID, items, amount, reason field, and two buttons, "Confirm cancellation" and "Keep order". The dialog must not look like a completed action. Nothing changes until the shopper confirms. |

### Debug (internal only)

| ID | Requirement |
|---|---|
| FE-25 | When the URL includes `?debug=1`, show the `tools_used` list under each assistant reply, with tool name and inputs. This view is hidden for shoppers and used by the research team. |

### Standalone page

| ID | Requirement |
|---|---|
| FE-26 | The same widget also runs as a full-page version at `/`, with the panel always open and centred, for testing and demos. |

## 5.3 Layout and responsive behaviour

| Screen width | Behaviour |
|---|---|
| 768 px and wider | Panel is about 420 px wide and 560 px tall, anchored bottom-right. |
| 480 to 767 px | Panel uses most of the width, with 16 px margins, and about 80% of the height. |
| Below 480 px | Panel is full screen, with a Close button in the header. The keyboard must not hide the input; the message list scrolls above it. |

- The layout must work at 200% browser zoom without horizontal scrolling.
- Touch targets are at least 44 by 44 px.

## 5.4 Accessibility and language

| ID | Requirement |
|---|---|
| A11Y-01 | Text contrast meets WCAG 2.1 AA: at least 4.5:1 for body text and 3:1 for large text and UI controls. |
| A11Y-02 | New assistant messages are announced to screen readers through an `aria-live="polite"` region. |
| A11Y-03 | Every control has a visible label or accessible name. Focus rings are always visible. |
| A11Y-04 | The panel opens with focus on the input, traps focus inside while open, and closes with the Escape key, returning focus to the launcher. |
| A11Y-05 | Animations respect the reduced-motion setting. |
| LANG-01 | Input and display support Unicode text in Tamil, Hindi, and Latin script (including mixed text). Use fonts with full script coverage (for example, Noto Sans with Tamil and Devanagari support). |
| LANG-02 | Layout does not truncate long words or non-Latin text. Line height is generous enough for Tamil and Devanagari characters. |
| LANG-03 | UI strings are kept in one file so they can be translated later. MVP UI is in English. |

## 5.5 Frontend acceptance criteria

- All FE requirements in 5.2 (except FE-23 and FE-24, which are design-only in MVP) are implemented and tested by hand in Chrome, Firefox, and Safari, on desktop and on one Android and one iPhone device.
- Accessibility checked with a screen reader and with an automated contrast checker; no AA failures.
- Widget works when embedded on a page from a different origin, once the CORS allow-list includes that origin.
- No user-supplied or model-supplied text is inserted as HTML.
- Widget's JavaScript and CSS together stay under 60 KB before compression.
- First paint of the launcher under 1 second on a mid-range phone on a 4G connection.

## 5.6 Data the frontend consumes

**Request**

```json
POST /chat
Content-Type: application/json
(identity cookie or header set by the storefront)

{ "message": "Where is my order placed last Monday?",
  "history": [ {"role": "user", "content": "..."}, {"role": "assistant", "content": "..."} ] }
```

**Response (200)**

```json
{ "reply": "Your order SD-88421 from Monday, 14 December, is out for delivery.",
  "tools_used": [ {"name": "get_my_orders", "input": {"since": "2026-12-14", "until": "2026-12-14"}} ] }
```

**Error responses:** `400 invalid_request`, `401 unauthenticated`, `413 message_too_long`, `429 rate_limited` (with `retry_after_s`), `502 upstream_llm_error`, `500 internal_error`. The frontend maps each to a message in section 5.2.

## 5.7 Stitch prompt

Copy the block below into Stitch. After the first design, iterate screen by screen using the same wording for components so the style stays consistent.

```
Design a customer support chat widget for an online fashion and lifestyle store called ShopDemo. Shoppers open it from a floating button on any page and ask questions about their orders, returns, refunds, and shipping.

BRAND AND STYLE
- Primary colour: deep green #1F7A4D. Dark green text #1F5A3D for headings.
- Light neutral background #F4F6F4, white message surfaces, soft shadows, 12 px corner radius on panels, 10 px on bubbles and inputs.
- Clean, friendly, trustworthy. Not playful. Use one sans-serif family with strong support for Tamil and Hindi scripts (for example Noto Sans). No decorative illustrations.
- Body text at least 15 px. Generous spacing. Clear hierarchy.

SCREENS TO DESIGN
1. Floating launcher: circular green button bottom-right with a chat icon and an unread-style dot that is optional.
2. Chat panel, desktop: 420 px wide, 560 px tall, anchored bottom-right. Header bar in primary green with the title "ShopDemo Support", a small subtitle "AI assistant", a "New chat" text button, and a close icon button. Message list in the middle. Input area at the bottom with a text field placeholder "Ask about orders, returns, shipping..." and a Send button. A footer row with a "Talk to a person" link.
3. Chat panel, empty state: welcome message from the assistant: "Hi! I can help with your orders, returns, shipping and refunds." Below it three suggestion chips in outlined style: "Where is my order?", "What is your return policy?", "Show my orders from November".
4. Conversation thread: shopper bubbles aligned right in light green #D7F0E2 with dark text; assistant bubbles aligned left in light grey #F0F0F0. Show a timestamp under the latest message. Include a sample exchange with two turns.
5. Typing state: assistant bubble with three animated dots. Send button disabled and visually muted.
6. Error states, shown as an inline banner inside the thread (not a modal):
   a. Connection error: "We couldn't reach the assistant. Check your connection and try again." with a Retry button.
   b. Sign-in needed: "Please sign in to see your orders. Policy questions still work." with a Sign in link.
   c. Rate limit: "You're sending messages quickly. Please wait a moment." with a countdown on the disabled Send button.
   d. Fallback: "Sorry, I couldn't finish that." with a "Contact support" button.
7. Privacy notice, first open: a card over the thread with the text "Your messages are processed by an AI service to answer your questions. Don't share payment details here." with a "Got it" button and a "Privacy policy" link.
8. Mobile layout, below 480 px wide: full-screen panel. Header with a back or close icon. Input stays visible above the on-screen keyboard.
9. Phase 2 design, confirmation dialog: a modal titled "Cancel this order?" showing order ID, item list, total in rupees (₹), and an optional reason field. Two buttons: "Keep order" (secondary) and "Confirm cancellation" (primary green). Make it clear that nothing has changed yet, with a line: "Your order will only be cancelled after you confirm."
10. Phase 2 design, order card: a card inside the thread showing Order ID, date, status pill (for example "Out for delivery" in amber, "Delivered" in green), items as a short list, and total in ₹. Compact, scannable.
11. Standalone demo page: the same panel always open, centred on a light grey page, with a simple header reading "ShopDemo" and a short paragraph of placeholder store content.

BEHAVIOUR NOTES TO REFLECT IN THE DESIGN
- Shopper messages can contain Tamil, Hindi, or mixed Latin script. Allow text to wrap naturally; never truncate.
- Assistant replies are plain text with line breaks. Links appear as underlined green text.
- Show the label "AI assistant" near the title so the user knows it is automated.
- Keep the "Talk to a person" link visible at all times.
- A small, quiet counter appears under the input when the message nears 2,000 characters.

ACCESSIBILITY
- Text contrast at least 4.5:1 for body text, 3:1 for controls and large text.
- Visible focus rings on every interactive element.
- Touch targets at least 44 by 44 px.
- Respect reduced motion: no required animation.

Provide the full set of screens in one consistent visual system, with a short component list (buttons, chips, bubbles, banners, input, modal, card) and their states (default, hover, focus, disabled).
```

## 5.8 Notes for the design-to-build step

- Stitch output is a starting point. Review generated markup for accessibility and remove anything that inserts model text as HTML.
- Keep the component names from the brief (launcher, panel, bubble, chip, banner, modal, order card) so the design and code match.
- Confirm Stitch's current export options and licensing before using its output in the product.
