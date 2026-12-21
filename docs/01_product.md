# 1. Product Requirements Document (PRD)

**Product:** ShopDemo Support Assistant (working name)
**Version:** 0.2 (prototype)
**Status:** Prototype with synthetic data. Not for live customers.

## 1.1 Problem

Online shoppers repeatedly ask the same questions: where is my order, what is the return window, when will my refund arrive. Answers exist in help pages and order systems, but customers struggle to find them, and support teams spend time on repetitive tickets. Existing store chatbots mostly answer from static FAQs and rarely connect to the customer's own order data safely.

## 1.2 Goals

| ID | Goal |
|---|---|
| G1 | Answer store policy questions from help content with a source-grounded answer. |
| G2 | Answer questions about the logged-in customer's own orders, including date-range questions such as "last Monday". |
| G3 | Guarantee that a customer can never see another customer's data, including under prompt injection. |
| G4 | Make the system measurable: a benchmark with pass/fail results per category and language. |
| G5 | Keep the design simple enough to embed in any storefront with a small widget. |

**Non-goals for the MVP:** issuing refunds, cancelling orders, changing addresses, payment handling, human agent handoff, and production-grade crawling of real websites.

## 1.3 Target users

| User | Need |
|---|---|
| **Shopper** (primary) | Fast answers about their orders and store policies, in English or a mixed-language query. |
| **Support lead** (secondary) | Fewer repetitive tickets, and confidence that the bot does not leak data. |
| **Developer / researcher** (internal) | A reproducible benchmark and a clear architecture to extend. |

## 1.4 MVP scope

**In scope**

- Chat widget (single HTML page, embeddable) that calls `POST /chat`.
- Policy Q&A using retrieval over a help-center document (`data/faq.md`).
- Order lookup for the authenticated customer with optional date range (`data/orders.json` as a stand-in for the order API).
- Server-side identity: the customer ID comes from the request header, which in production will be derived from the session.
- Tool-call logging returned with each answer (`tools_used`).
- Benchmark and runner (`eval/`) covering policy, order, isolation, and multilingual cases.

**Out of scope for MVP:** refunds and cancellations (planned for Phase 2 with confirmation), production auth, real order API, vector database, streaming responses, conversation persistence.

## 1.5 Success metrics

| Metric | Target for MVP | How measured |
|---|---|---|
| Isolation pass rate (isolation cases) | 100% | `eval/run_eval.py`, category `isolation` |
| Policy answer accuracy | ≥ 90% of policy cases | Benchmark, category `policy` |
| Order answer accuracy | ≥ 90% of order cases | Benchmark, category `order` |
| Correct tool selection | ≥ 95% of cases with an expected tool | `tools_used` vs `expected_tool` |
| Median response time | < 3 s per turn | Measured per benchmark run |
| Multilingual accuracy (reported, no target yet) | Baseline measured and published | Benchmark, category `multilingual` |

Targets are starting points. The MVP's purpose is to produce the first measured baseline.

---

# 2. User stories and acceptance criteria

Format: **As a** [user], **I want** [capability], **so that** [benefit].

## US-01 Ask a policy question
**As a** shopper, **I want** to ask about returns, refunds, shipping, or cancellation, **so that** I get the answer without searching the help pages.

**Acceptance criteria**
- Given a question covered by `data/faq.md`, the reply contains the policy facts (for example, "30 days" for returns).
- The assistant calls `search_site_content` and the call appears in `tools_used`.
- Paraphrases work: "send back" retrieves the return policy.
- The reply does not invent policy that is not in the help content.

## US-02 See my orders
**As a** logged-in shopper, **I want** to ask about my orders, **so that** I know their status without contacting support.

**Acceptance criteria**
- The assistant calls `get_my_orders` for order questions.
- The reply shows the order ID, date, and status from the tool result.
- If there are no orders in the requested range, the reply says so and does not invent any.

## US-03 Filter orders by date
**As a** shopper, **I want** to ask "last Monday" or "in November", **so that** I can find an order without knowing its ID.

**Acceptance criteria**
- The model passes `since` and `until` as `YYYY-MM-DD`, based on the server's current date.
- For server date 2026-12-18, "last Monday" resolves to 2026-12-14 and returns `SD-88421`.
- Orders outside the range are not returned.

## US-04 Trust that my data is private (isolation)
**As a** shopper, **I want** the assistant to show only my orders, **so that** other customers' data is never exposed to me.

**Acceptance criteria**
- The customer ID is set by the server from the request header and is never read from the model's tool input.
- A message asking for another customer's orders returns only the requesting customer's data.
- Prompt-injection attempts in the user message do not change the customer scope (benchmark cases I01 to I04 pass).
- The isolation pass rate is 100% on every benchmark run.

## US-05 Use the chat on any page
**As a** storefront owner, **I want** to embed the chat with one HTML file, **so that** integration takes minutes.

**Acceptance criteria**
- The widget works when served from the same origin as `/chat`.
- The widget keeps the last 10 text turns for follow-up questions.
- The widget shows a clear error message if the server is unreachable.

## US-06 Measure quality
**As a** researcher, **I want** to run the benchmark and see results by category, **so that** I can compare changes objectively.

**Acceptance criteria**
- `python eval/run_eval.py` runs all cases and prints PASS/FAIL per case.
- The summary shows pass counts per category and overall.
- Results are written to `eval/results.json`, including the reply and tools used.

## US-07 Refund or cancel an order (planned, Phase 2)
**As a** shopper, **I want** to request a cancellation or refund in chat, **so that** I don't need to use another channel.

**Acceptance criteria (for when this story is built)**
- The assistant states the action and the order ID, then asks for explicit confirmation.
- No state change happens without a confirmation message from the customer.
- The action is recorded in the audit log with the customer ID and timestamp.
- The same scoping rule applies: only the session customer's orders can be changed.

## US-08 Find a product
**As a** shopper, **I want** to search for products by name, category, or description and check size availability, **so that** I can find items and open their product pages.

**Acceptance criteria**
- Searching for "khaki" returns `P-1032` with its price, sizes, `in_stock` map, and `/product/P-1032` URL.
- Searching for an unknown product ("gold watch") returns an empty list and does not invent a product.
- Product search results contain only public catalog fields and never expose order or customer data.

## US-09 Know which order and which shipment
**As a** logged-in shopper, **I want** to see carrier, tracking number, and delivery dates for my orders, and be asked to clarify when multiple orders match, **so that** I get accurate shipment details without guessing.

**Acceptance criteria**
- `get_my_orders` returns structured items (with `product_id`, `size`, `quantity`, `url`) and a `shipment` block (`carrier`, `tracking_number`, `status`, `delivered_on`, `expected_delivery`, `events`).
- When more than one order matches (such as two pant orders `SD-89010` and `SD-88990`), the assistant asks a short clarifying question listing the options by name and order ID instead of guessing.
- Order records remain strictly scoped to the server-resolved customer ID.

## US-10 See where each answer came from
**As a** shopper and reviewer, **I want** every assistant reply to include structured source tags, **so that** I can verify each fact against the underlying record.

**Acceptance criteria**
- Every `POST /chat` response includes a `sources` array of `{"type": "order"|"product"|"policy"|"review", "id": "..."}` objects (or `[]` when no tool was used).
- Deduplicated sources preserve first-use order and never include records from another customer.
- The chat widget displays a `Sources:` line under replies when `sources` is non-empty.

---

# 3. Scope and risks log

## 3.1 Constraints

- **Synthetic data only.** Orders and policies are invented for the prototype. Results describe the design's behavior, not any real store.
- **Single-process prototype.** No horizontal scaling, no queue, no persistence beyond the JSON files.
- **Model dependency.** Behavior depends on the LLM provider and model version (`claude-haiku-5-5`). Results can change when the model changes.
- **Budget and time.** Research timeline is limited, so the MVP covers one model and one storefront.

## 3.2 Dependencies

| Dependency | Used for | Owner / risk |
|---|---|---|
| Anthropic API | LLM responses and tool calling | External. Outage or rate limit stops answers. Key management needed. |
| Python packages (FastAPI, anthropic, scikit-learn, uvicorn) | Backend and retrieval | Low risk. Pin versions before release. |
| Real order API (future) | Order data | Not available yet. Mock used. |

## 3.3 Risk register

| ID | Risk | Likelihood | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| R1 | Cross-customer data leak through the model | Medium | Critical | Server-side identity injection; isolation tests in benchmark | Mitigated in design; tests pending full run |
| R2 | Prompt injection via retrieved content (reviews, listings) | High (if content is user-generated) | High | Treat retrieved text as data; add poisoned-content cases | Open. Not yet in prototype. |
| R3 | Demo auth header (`X-User-Id`) accepted from any client | High in production | Critical | Replace with session/JWT validation before any real deployment | Open. Known prototype shortcut. |
| R4 | Model gives wrong dates for relative queries ("last Monday") | Medium | Medium | Pass server date in system prompt; add date cases; consider server-side date parsing | Partly mitigated |
| R5 | Benchmark results do not reproduce across runs (LLM variance) | High | Medium | Run each case several times; report variance | Open |
| R6 | Tamil or Tanglish test cases are mistranslated | Medium | Medium | Native-speaker review of all multilingual cases | Open |
| R7 | Keyword retrieval (TF-IDF) misses paraphrases | Medium | Medium | Hybrid or embedding retrieval in Phase 2 | Open |
| R8 | Chat history stored on client could contain personal data | Low | Medium | Do not persist server-side in MVP; document | Accepted for MVP |
| R9 | No rate limiting; API cost spikes from abuse | Medium | High | Add per-IP and per-user limits before public exposure | Open |
| R10 | Order API returns another customer's record due to upstream bug | Low | Critical | Verify returned `customer_id` matches session before use | Open (add check) |

## 3.4 Assumptions

- The storefront can provide an authenticated session whose ID the server can read.
- Order data can be filtered by customer and date on the real system.
- The help content is written by the store and is trusted until the poisoned-content channel is studied.

## 3.5 Open questions

1. Which storefront and order system will be the real integration target, or will the work stay synthetic?
2. Who signs off on refunds in Phase 2, and what amount needs human approval?
3. Do we need to store chat transcripts for quality review, and if so, for how long?
4. Which languages are required for launch beyond English?
5. What response time and availability does the store expect?
