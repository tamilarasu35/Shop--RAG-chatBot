# Frontend Manual QA Checklist (for Phase 8)

Tick each item during Phase 8 browser testing across desktop, tablet, and mobile viewports.

## Functional requirements (FE)
- [ ] **FE-01**: Floating launcher button appears in the bottom-right corner on embedded pages and opens the chat panel.
- [ ] **FE-02**: Header displays "ShopDemo Support", "AI assistant" label, "New chat" button, and Close button.
- [ ] **FE-03**: Enter sends the message; Shift+Enter inserts a newline without sending.
- [ ] **FE-04**: User bubbles align right, assistant bubbles align left, messages stay in order, and thread auto-scrolls to newest.
- [ ] **FE-05**: Last 10 text turns (`history`) are sent with each follow-up message.
- [ ] **FE-06**: "New chat" clears the on-screen thread and resets in-memory `history`.
- [ ] **FE-07**: Input enforces 2,000-character limit and shows a character counter near the limit.
- [ ] **FE-08**: Empty or whitespace-only messages cannot be sent.
- [ ] **FE-09**: Initial view displays welcome text and three suggestion chips ("Where is my order?", "What is your return policy?", "Show my orders from November").
- [ ] **FE-10**: Tapping a suggestion chip sends that question immediately.
- [ ] **FE-11**: Send button is disabled and a typing indicator appears while waiting for a response.
- [ ] **FE-12**: Assistant replies render as plain text with preserved line breaks (`textContent`, never `innerHTML`).
- [ ] **FE-13**: `https://` links in replies render as clickable links opening in a new tab with `rel="noopener noreferrer"`; non-https URLs are not linkified.
- [ ] **FE-14**: Connection error shows "We couldn't reach the assistant. Check your connection and try again." with a working Retry button.
- [ ] **FE-15**: HTTP 401 shows "Please sign in to see your orders. Policy questions still work." with a Sign in link to `/signin`.
- [ ] **FE-16**: HTTP 429 shows "You're sending messages quickly. Please wait a moment." and disables Send for `retry_after_s` seconds.
- [ ] **FE-17**: Fallback reply ("Sorry, I couldn't finish that. Please try again.") shows a "Contact support" button.
- [ ] **FE-18**: Other errors (500/502/400) show a generic message and "Contact support" button with no technical details.
- [ ] **FE-19**: Privacy notice appears on first open with "Got it" button and privacy link; dismissed state persists in `localStorage`.
- [ ] **FE-20**: "Talk to a person" (`mailto:help@shopdemo.example`) and support hours ("9 AM to 9 PM IST, every day") are always visible in the footer.
- [ ] **FE-21**: "AI assistant" label is visible in the header.
- [ ] **FE-22**: Order answers display clearly as text in the thread.
- [ ] **FE-25**: Visiting `/?debug=1` displays `tools_used` under each assistant reply; hidden without `?debug=1`.
- [ ] **FE-26**: Visiting `/` opens the panel centered by default for demo and testing.

## Accessibility & Multilingual (A11Y / LANG)
- [ ] **A11Y-01**: Primary green `#1F7A4D` on white and all text/controls meet WCAG 2.1 AA contrast.
- [ ] **A11Y-02**: Message list has `aria-live="polite"` so new replies are announced to screen readers.
- [ ] **A11Y-03**: Every control has an accessible name and visible focus outline (`:focus-visible`).
- [ ] **A11Y-04**: Opening the panel focuses the input, Tab traps focus inside when embedded, and Escape closes the panel and returns focus to the launcher.
- [ ] **A11Y-05**: `prefers-reduced-motion: reduce` disables animations and transitions.
- [ ] **A11Y-06**: All touch targets (buttons, chips, launcher) are at least 44x44 px.
- [ ] **LANG-01**: English, Tamil, Hindi, and mixed-script text render cleanly without external font requests.
- [ ] **LANG-02**: Long words and non-Latin text wrap cleanly without truncation across desktop, tablet (480–767 px), and mobile (< 480 px).
