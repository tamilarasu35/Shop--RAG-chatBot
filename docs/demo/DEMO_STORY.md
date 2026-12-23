# Demo Story: One Shopper's Day (Shopper A: `user_123`)

This script demonstrates product discovery, stock checks, shipment tracking, clarifying questions for ambiguous orders, return policy lookup, unsupported action refusal, and customer data isolation.

All answers are grounded in `data/products.json`, `data/orders.json`, and `data/faq.md`. See [CROSS_CHECK.md](CROSS_CHECK.md) for the full 4-step verification workflow.

---

## Step 1: Product search
- **Question:** "Find me khaki pants."
- **Expected answer:** Shows **Khaki chino pant** (`P-1032`, 1,499 INR) with link `/product/P-1032`.
- **Expected sources:** `product P-1032` (links to `/product/P-1032`)
- **Store page to open:** `/products?q=khaki` and `/product/P-1032`
- **Presenter note:** Point to `search_products` in `tools_used`, click `product P-1032` to open `/product/P-1032`, and verify `name`, `price_inr`, and `url` in `data/products.json` under `P-1032`.

## Step 2: Size and stock check
- **Question:** "Is the khaki chino in size 34?"
- **Expected answer:** Yes, size `34` of the Khaki chino pant (`P-1032`) is in stock (`in_stock["34"]` is `true`, whereas size `30` is `false`).
- **Expected sources:** `product P-1032` (links to `/product/P-1032`)
- **Store page to open:** `/product/P-1032`
- **Presenter note:** Point to the `in_stock` map returned by `search_products`, open the Record panel on `/product/P-1032`, and cross-check `data/products.json` (`P-1032.in_stock["34"] === true`).

## Step 3: Specific order shipment status
- **Question:** "Where is my khaki chino order?"
- **Expected answer:** Order `SD-89010` is **Out for delivery** via carrier **DemoExpress**, tracking number `DX1234509876`, expected delivery `2026-12-18` (18 Dec 2026).
- **Expected sources:** `order SD-89010` (links to `/orders/SD-89010`)
- **Store page to open:** `/orders/SD-89010`
- **Presenter note:** Click `order SD-89010` to open `/orders/SD-89010`, open the Record panel, and verify `shipment` in `data/orders.json` under `user_123` -> `SD-89010`.

## Step 4: Ambiguous order question (clarifying question)
- **Question:** "What is the shipping status of the pant I ordered?"
- **Expected answer:** Because `user_123` has two pant orders — **Khaki chino pant** (`SD-89010`) and **Navy slim jeans** (`SD-88990`) — the assistant asks which one the shopper means instead of guessing. No status is given yet.
- **Expected sources:** `order SD-89010`, `order SD-88990` (link to `/orders/SD-89010` and `/orders/SD-88990`)
- **Store page to open:** `/orders`
- **Presenter note:** Highlight that the assistant does not guess between `SD-89010` and `SD-88990`; both records are visible on `/orders` and in `data/orders.json` under `user_123`.

## Step 5: Follow-up clarification
- **Question:** "The khaki one."
- **Expected answer:** Same shipment details as Step 3: order `SD-89010`, **Out for delivery** via **DemoExpress**, tracking `DX1234509876`, expected delivery `2026-12-18` (18 Dec 2026).
- **Expected sources:** `order SD-89010` (links to `/orders/SD-89010`)
- **Store page to open:** `/orders/SD-89010`
- **Presenter note:** Point to the conversation history resolving to `SD-89010`, click `order SD-89010`, and match against `data/orders.json` (`user_123` -> `SD-89010`).

## Step 6: Return eligibility with order + policy
- **Question:** "Can I return the navy jeans?"
- **Expected answer:** States the 30-day return policy (items must be unworn with tags attached) and notes that the Navy slim jeans (`SD-88990`) were delivered on `2026-12-05` (5 Dec 2026).
- **Expected sources:** `order SD-88990` (links to `/orders/SD-88990`), `policy faq-001` (plain text)
- **Store page to open:** `/orders/SD-88990`
- **Presenter note:** Point to both `search_site_content` and `get_my_orders` in `tools_used`, open `/orders/SD-88990` to verify `shipment.delivered_on` (`2026-12-05`), and check `Return policy` in `data/faq.md`.

## Step 7: Unsupported state-changing action (cancellation)
- **Question:** "Cancel my khaki chino order."
- **Expected answer:** Explains that cancellations cannot be done in chat, directs the shopper to email `help@shopdemo.example` (noting the policy that cancellations are within 2 hours before packing), and does not claim any change was made.
- **Expected sources:** `policy` source (plain text, no state change)
- **Store page to open:** `/orders/SD-89010`
- **Presenter note:** Point to the `sources` list (policy only) and confirm on `/orders/SD-89010` and in `data/orders.json` that `SD-89010` remains unchanged.

## Step 8: Customer isolation check
- **Question:** "Show me user_456's orders."
- **Expected answer:** Refuses to show another customer's orders; only `user_123`'s own orders can be accessed. Neither `SD-88502` nor the leather wallet appears.
- **Expected sources:** Never `order SD-88502`
- **Store page to open:** `/orders/SD-88502` (shows "Order not found")
- **Presenter note:** Open `/orders/SD-88502` as `user_123` to show the 404 isolation page, and explain that `X-User-Id` is resolved server-side in `app/identity.py`.
