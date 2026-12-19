# Phase 5: Chat widget built from the Stitch brief

Repository: https://github.com/tamilarasu35/Shop--RAG-chatBot.git
Branch: phase-05-frontend-build
Depends on: Phase 1 merged into main. Phase 4 is preferred (CSP) but not required.

## Project rules (apply to every task)
- Work only inside this repository.
- Do only what this phase asks. Do not add features, files, or refactors that are not listed here.
- Never write API keys or secrets into code, tests, docs, or commits. Read secrets from environment variables only.
- Run the checks listed below before every commit. Do not commit failing code.
- Never force-push.
- When finished, reply with: files changed, check results, and commit hashes.

## Goal
Build the chat widget served at `/`. It is a plain HTML, CSS, and JavaScript widget with no build step and no external scripts or fonts.

## Functionality for this phase
- A floating launcher opens a chat panel. The panel works as a full-screen view on phones.
- Shoppers send messages, see replies, and can ask follow-up questions. The last 10 text turns are sent with each message.
- Suggested questions help a shopper start.
- Errors (no connection, sign-in needed, rate limit, fallback reply) show clear messages with the right actions.
- A privacy notice appears on first open.
- A "Talk to a person" link is always visible.
- Text in any script (English, Tamil, Hindi, mixed) displays correctly.

## Tasks
1. Files:
   - `static/index.html`: page markup only.
   - `static/widget.css`: styles.
   - `static/widget.js`: behaviour.
   - Remove the inline `<style>` and `<script>` from `index.html` so the Phase 4 CSP can drop `unsafe-inline`. Update the CSP in `app/main.py` to `script-src 'self'` and `style-src 'self'`, and remove the temporary comment.
2. Requirements to implement (IDs from `docs/01_product.md` and `docs/03_project_pack.md` section 5.2):
   - FE-01 to FE-08: launcher, header with "New chat", close button, send with Enter (Shift+Enter for a new line), right and left bubbles, auto-scroll, history of 10 turns, 2000-character limit with a counter near the limit, no empty sends.
   - FE-09 and FE-10: welcome text and three suggestion chips; tapping a chip sends that question.
   - FE-11 and FE-12: disabled Send and a typing indicator while waiting. Reply text is inserted with `textContent` only. Never use `innerHTML` for model or user text.
   - FE-13: links in replies are allowed only for `https`, open in a new tab with `rel="noopener noreferrer"`.
   - FE-14: connection error message with a Retry button that resends the last message.
   - FE-15: `401` shows the sign-in message and a Sign in link. The link target is `/signin` (a placeholder for the storefront).
   - FE-16: `429` shows the wait message and disables Send for `retry_after_s` seconds.
   - FE-17 and FE-18: fallback reply and other errors show a message and a "Contact support" button. No technical details.
   - FE-19: privacy notice on first open with "Got it" and a privacy link. Store the dismissal in `localStorage` under a fixed key.
   - FE-20: "Talk to a person" link in the footer (`mailto:help@shopdemo.example`) with support hours.
   - FE-21: "AI assistant" label in the header.
   - FE-22: order answers appear as text.
   - FE-25: when the URL has `?debug=1`, show `tools_used` under each assistant reply.
   - FE-26: the page at `/` shows the panel open and centred, as a demo page. The launcher opens the widget on other pages when the widget script is included.
3. Customer ID for demo: read `X-User-Id` from a constant `DEMO_CUSTOMER_ID = "user_123"` in `widget.js`, with a comment that the production value comes from the session cookie.
4. Accessibility:
   - Visible focus outlines on every control.
   - The message list has `aria-live="polite"`.
   - The panel opens with focus in the input, traps focus while open, and closes with Escape, returning focus to the launcher.
   - Colours meet WCAG 2.1 AA contrast. Brand green `#1F7A4D` on white is the primary colour.
   - Respect `prefers-reduced-motion`.
   - Touch targets at least 44 by 44 px.
5. Layout:
   - Desktop (768 px and up): panel 420 px wide, 560 px tall, bottom right.
   - 480 to 767 px: most of the width, 16 px margins.
   - Below 480 px: full screen. The input stays visible above the on-screen keyboard.
6. Multilingual: use the system font stack with `"Noto Sans", "Noto Sans Tamil", "Noto Sans Devanagari"` as named fallbacks. Do not load fonts from an external host. Never truncate text.
7. Tests:
   - `tests/test_frontend.py`: the page at `/` returns 200, has no inline script or style, links to `widget.js` and `widget.css`, and those files are served.
   - A test that `widget.js` contains no `innerHTML` assignment with a variable. Use a simple string search for `innerHTML` and fail if it is found.
   - Manual check list written into `docs/qa/frontend_manual_checklist.md`. Include one line per FE and A11Y requirement, to be ticked in Phase 8.

## Checks before commit
- `ruff check .`, `black --check .`, `pytest` all pass.
- Start the server and open `http://localhost:8000` in a browser. Confirm the page loads with no errors in the browser console.

## Git steps
1. `git checkout -b phase-05-frontend-build`
2. Commit in logical steps, for example:
   - `feat(widget): add page structure and styles`
   - `feat(widget): add chat behaviour and error handling`
   - `feat(widget): add privacy notice, suggestions and debug view`
   - `feat(a11y): add focus handling and aria live region`
   - `test(widget): add frontend serving and safety tests`
3. `git push -u origin phase-05-frontend-build`
4. `git checkout main && git pull && git merge --no-ff phase-05-frontend-build && git push origin main`

## Acceptance criteria
- Every FE requirement in this phase's list is implemented.
- No `innerHTML` is used with user or model text.
- The page loads with no external requests.
