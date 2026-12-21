# Frontend-to-API Mapping (Google Stitch Screens 1–10)

This document maps the provided Google Stitch HTML screens to the ShopDemo Support Assistant backend API contract (`POST /chat` and `GET /`).

## 1. Request Mapping (`POST /chat`)

| Stitch UI Element | API Field / Header | Adaptation Rule |
|---|---|---|
| Composer input (`#sd-input`) | `body.message` | Trimmed, max 2,000 characters; empty sends blocked; character counter shown near limit (`1,600+ / 2,000`). |
| In-memory conversation turns | `body.history` | Last 10 text turns (`[{"role": "user"\|"assistant", "content": "..."}]`). Cleared on "New chat". |
| Server/session identity | `X-User-Id` header | Set from `DEMO_CUSTOMER_ID = "user_123"` in `static/widget.js` (replaced by session cookie in production); never user-entered. |

## 2. Response Mapping (`200 OK`)

| API Field | Stitch UI Element | Adaptation Rule |
|---|---|---|
| `reply` | Assistant bubble (Screen 3) | Inserted with `textContent` / `createTextNode` only (never `innerHTML`). `https://` URLs linkified with `target="_blank" rel="noopener noreferrer"`. |
| `sources` | Source line under assistant bubble | Plain text `Sources: <type> <id>, ...` when non-empty. |
| `tools_used` | Debug line (hidden by default) | Rendered with `textContent` only when `?debug=1` is present in the URL (FE-25). |
| Fallback reply (`"Sorry, I couldn't finish that. Please try again."`) | Assistant bubble + "Contact support" button (Screen 5d) | Renders fallback text with `mailto:help@shopdemo.example` action button (FE-17). |

## 3. Error Code Mapping

| HTTP Status & Code | Stitch Screen 5 Element | UI Behaviour |
|---|---|---|
| Network / fetch error | Screen 5a (Error container `#FFEDEA`) | Shows `"We couldn't reach the assistant. Check your connection and try again."` with **Retry** button (FE-14). |
| `401 unauthenticated` | Screen 5b (Neutral container) | Shows `"Please sign in to see your orders. Policy questions still work."` with **Sign in** link to `/signin` (FE-15). |
| `429 rate_limited` | Screen 5c (Warning container `#FEF3C7` + disabled button) | Shows `"You're sending messages quickly. Please wait a moment."` and disables Send (`Wait Xs`) for `retry_after_s` seconds (FE-16). |
| `400 invalid_request`, `413 message_too_long`, `502 upstream_llm_error`, `500 internal_error` | Screen 5d (Error/support action) | Shows generic message `"Something went wrong. Please try again or contact support."` with **Contact support** button; no technical details (FE-18). |

## 4. Open Differences

1. **External CDN scripts and fonts removed**: The Stitch mockups load `https://cdn.tailwindcss.com`, `fonts.googleapis.com` (Noto Sans), and Material Symbols from Google Fonts. These are replaced with `static/widget.css`, the system font stack with `"Noto Sans"`, `"Noto Sans Tamil"`, `"Noto Sans Devanagari"` fallbacks, and inline SVGs so the app obeys CSP (`script-src 'self'; style-src 'self'`) and makes zero external requests.
2. **Sign-in and privacy link targets**: Screen 5 uses `href="#signin"` and Screen 6 uses `https://shopdemo.example/privacy`. Adapted to `/signin` (FE-15) and `/privacy` to keep all static links same-origin.
3. **Phase 2 design-only screens (Screens 8 & 9)**: The cancellation confirmation modal (FE-24) and structured order cards (FE-23) are Phase 2 placeholders; the backend does not support cancellations or structured card payloads in this phase.
4. **Standalone demo page (Screen 10)**: Served at `/` with the centered always-open panel, `"ShopDemo"` heading, and subtitle; embedded mode keeps the floating launcher (Screen 1).
