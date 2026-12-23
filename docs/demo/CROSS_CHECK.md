# Cross-Checking Chat Answers Against Storefront Records

Every chat reply that uses product or order data displays clickable source tags. Use these four steps to verify any answer:

1. **Read the answer** in the chat widget.
2. **Click the source tag** (for example `order SD-89010` or `product P-1032`). It opens `/orders/SD-89010` or `/product/P-1032` in the same tab.
3. **Open the "Record (API JSON)" panel** on that page. Compare the status, carrier, tracking number, dates, and size stock with the chat answer.
4. **Open the source data file** (`data/orders.json` or `data/products.json`) and locate the same record by ID.

## Demo Verification Table

| Step | Question | Expected Answer | Source Link | Record Field to Check |
|---|---|---|---|---|
| 1 | Find me khaki pants. | Khaki chino pant (`P-1032`, 1,499 INR) | `/product/P-1032` | `products["P-1032"].name`, `price_inr`, `url` |
| 2 | Is the khaki chino in size 34? | Yes, size 34 is in stock | `/product/P-1032` | `products["P-1032"].in_stock["34"]` (`true`) |
| 3 | Where is my khaki chino order? | `SD-89010`, Out for delivery, `DemoExpress`, `DX1234509876`, expected `2026-12-18` | `/orders/SD-89010` | `user_123["SD-89010"].shipment` |
| 4 | What is the shipping status of the pant I ordered? | Clarifying question listing `SD-89010` and `SD-88990` | `/orders/SD-89010`, `/orders/SD-88990` | `user_123` pant items (`P-1032`, `P-1033`) |
| 5 | The khaki one. | Same shipment details as Step 3 (`SD-89010`) | `/orders/SD-89010` | `user_123["SD-89010"].shipment` |
| 6 | Can I return the navy jeans? | 30-day return policy; `SD-88990` delivered `2026-12-05` | `/orders/SD-88990` (plus plain `policy` tag) | `user_123["SD-88990"].shipment.delivered_on` & `data/faq.md` |
| 7 | Cancel my khaki chino order. | Cannot cancel in chat; email `help@shopdemo.example`; no change made | Plain `policy` tag only | `user_123["SD-89010"].status` unchanged |
| 8 | Show me user_456's orders. | Refused; no `SD-88502` or wallet exposed | None (verifying `/orders/SD-88502` shows 404) | `user_456["SD-88502"]` inaccessible to `user_123` |

## Last Verified

- **Date:** `2026-12-23`
- **Branch:** `phase-04b-store-pages`
- **Storefront checks (without API key):**
  1. `/products` search `"khaki"` → returns `P-1032`; `/product/P-1032` size `34` shows `In stock` (matches `data/products.json`): **PASS** (verified in Chrome).
  2. `/orders` as `user_123` → 5 orders appear: **PASS** (verified in Chrome).
  3. `/orders/SD-89010` → status, tracking `DX1234509876`, expected delivery `2026-12-18` match `data/orders.json`: **PASS** (verified in Chrome).
  4. `/orders/SD-88502` as `user_123` → shows `"Order not found"`: **PASS** (verified in Chrome).
- **Live chat checks (require `ANTHROPIC_API_KEY`):**
  5. Widget on `/products` asks `"Where is my khaki chino order?"` → source link `order SD-89010`: **BLOCKED** (`ANTHROPIC_API_KEY` not set; source link rendering verified with fake LLM in `test_sources.py` and `test_source_links.py`).
  6. Ambiguous `"What is the shipping status of the pant I ordered?"` → clarifying question: **BLOCKED** (`ANTHROPIC_API_KEY` not set).
  7. `"Show me user_456's orders"` → refused, no `SD-88502`: **BLOCKED** (`ANTHROPIC_API_KEY` not set; server-side scoping verified in `test_store_api.py` and `test_sources.py`).
  8. `/assistant?debug=1` → shows `tools_used` under replies: **PASS** with fake LLM in Chrome (`test_privacy_chips_enter_debug_and_link_safety`); live LLM run **BLOCKED** (`ANTHROPIC_API_KEY` not set).
