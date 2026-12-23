(() => {
  // Demo only: production value comes from the session cookie on the server.
  const DEMO_CUSTOMER_ID = "user_123";
  const PRIVACY_KEY = "shopdemo_privacy_dismissed";
  const FALLBACK_REPLY = "Sorry, I couldn't finish that. Please try again.";
  const SUPPORT_HREF = "mailto:help@shopdemo.example";
  const WELCOME_TEXT = "Hi! I can help with your orders, returns, shipping and refunds.";
  const SUGGESTIONS = [
    "Where is my order?",
    "What is your return policy?",
    "Show my orders from November",
  ];
  const MAX_LEN = 2000;
  const COUNTER_THRESHOLD = 1600;
  const MAX_VISIBLE_SOURCES = 3;
  const INDIC_RE = /[\u0B80-\u0BFF\u0900-\u097F]/;

  function renderPlainWithLinks(parent, text, doc) {
    const tokenRe = /(!?\[[^\]\n]*\]\([^)\n]*\))|(https:\/\/[^\s<>()]+)|\b((?:SD|P)-\d+|DX\d{6,})\b/g;
    let lastIndex = 0;
    let match = tokenRe.exec(text);

    while (match !== null) {
      if (match.index > lastIndex) {
        parent.appendChild(doc.createTextNode(text.slice(lastIndex, match.index)));
      }
      if (match[1]) {
        // Markdown links/images stay plain text per renderer rules.
        parent.appendChild(doc.createTextNode(match[1]));
      } else if (match[2]) {
        const link = doc.createElement("a");
        link.href = match[2];
        link.textContent = match[2];
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.className = "sd-link";
        parent.appendChild(link);
      } else if (match[3]) {
        const code = doc.createElement("code");
        code.className = "sd-mono";
        code.textContent = match[3];
        parent.appendChild(code);
      }
      lastIndex = match.index + match[0].length;
      match = tokenRe.exec(text);
    }

    if (lastIndex < text.length) {
      parent.appendChild(doc.createTextNode(text.slice(lastIndex)));
    }
  }

  function renderInlineFormatting(parent, text, doc) {
    const inlineRe = /(!?\[[^\]\n]*\]\([^)\n]*\))|\*\*([^*\n]+)\*\*|\*([^*\n]+)\*/g;
    let lastIndex = 0;
    let match = inlineRe.exec(text);

    while (match !== null) {
      if (match.index > lastIndex) {
        renderPlainWithLinks(parent, text.slice(lastIndex, match.index), doc);
      }
      if (match[1]) {
        parent.appendChild(doc.createTextNode(match[1]));
      } else if (match[2] !== undefined) {
        const strong = doc.createElement("strong");
        renderPlainWithLinks(strong, match[2], doc);
        parent.appendChild(strong);
      } else if (match[3] !== undefined) {
        const em = doc.createElement("em");
        renderPlainWithLinks(em, match[3], doc);
        parent.appendChild(em);
      }
      lastIndex = match.index + match[0].length;
      match = inlineRe.exec(text);
    }

    if (lastIndex < text.length) {
      renderPlainWithLinks(parent, text.slice(lastIndex), doc);
    }
  }

  function renderFormattedReply(container, rawText, docArg) {
    const doc = docArg || (typeof document !== "undefined" ? document : null);
    if (!doc || !container) {
      return;
    }
    const text = String(rawText || "").replace(/\r\n/g, "\n");
    const lines = text.split("\n");
    let paragraphLines = [];
    let currentList = null;

    function flushParagraph() {
      if (paragraphLines.length === 0) {
        return;
      }
      const p = doc.createElement("p");
      paragraphLines.forEach((line, idx) => {
        if (idx > 0) {
          p.appendChild(doc.createElement("br"));
        }
        renderInlineFormatting(p, line, doc);
      });
      container.appendChild(p);
      paragraphLines = [];
    }

    function flushList() {
      currentList = null;
    }

    lines.forEach((line) => {
      const bulletMatch = /^\s*[-*]\s+(.*)$/.exec(line);
      if (line.trim() === "") {
        flushParagraph();
        flushList();
      } else if (bulletMatch) {
        flushParagraph();
        if (!currentList) {
          currentList = doc.createElement("ul");
          container.appendChild(currentList);
        }
        const li = doc.createElement("li");
        renderInlineFormatting(li, bulletMatch[1], doc);
        currentList.appendChild(li);
      } else {
        flushList();
        paragraphLines.push(line);
      }
    });

    flushParagraph();
    flushList();
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { renderFormattedReply };
  }

  if (typeof document === "undefined" || !document.body) {
    return;
  }

  window.ShopDemoWidget = { renderFormattedReply };

  const scriptEl = document.currentScript;
  const scriptMode = scriptEl && scriptEl.dataset ? scriptEl.dataset.mode : "";
  const bodyMode = document.body.dataset ? document.body.dataset.mode : "";
  const isStandalone =
    bodyMode === "standalone" ||
    scriptMode === "standalone" ||
    document.body.dataset.standalone === "true";

  const rawChatTheme =
    (scriptEl && scriptEl.dataset && scriptEl.dataset.chatTheme) ||
    (document.body.dataset && document.body.dataset.chatTheme) ||
    "default";
  const chatTheme = rawChatTheme === "whatsapp" ? "whatsapp" : "default";
  const isDebug = new URLSearchParams(window.location.search).get("debug") === "1";

  function makeSvg(className, pathD, viewBox = "0 0 24 24") {
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("class", className);
    svg.setAttribute("viewBox", viewBox);
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(svgNS, "path");
    path.setAttribute("fill", "currentColor");
    path.setAttribute("d", pathD);
    svg.appendChild(path);
    return svg;
  }

  function ensureWidgetDom() {
    if (document.getElementById("sd-panel")) {
      return;
    }

    const launcherBtn = document.createElement("button");
    launcherBtn.id = "sd-launcher";
    launcherBtn.className = "sd-launcher";
    launcherBtn.type = "button";
    launcherBtn.setAttribute("aria-label", "Open ShopDemo Support chat");
    launcherBtn.setAttribute("aria-expanded", "false");
    launcherBtn.setAttribute("aria-controls", "sd-panel");
    launcherBtn.appendChild(
      makeSvg(
        "sd-icon",
        "M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2Zm0 14H5.17L4 17.17V4h16v12Z"
      )
    );
    const dot = document.createElement("span");
    dot.className = "sd-launcher-dot";
    dot.setAttribute("aria-hidden", "true");
    launcherBtn.appendChild(dot);

    const panelSection = document.createElement("section");
    panelSection.id = "sd-panel";
    panelSection.className = "sd-panel";
    panelSection.setAttribute("data-chat-theme", chatTheme);
    panelSection.setAttribute("role", "dialog");
    panelSection.setAttribute("aria-modal", "true");
    panelSection.setAttribute("aria-labelledby", "sd-title");
    panelSection.hidden = true;

    const header = document.createElement("header");
    header.className = "sd-header";

    const titleGroup = document.createElement("div");
    titleGroup.className = "sd-header-title-group";
    const titleH2 = document.createElement("h2");
    titleH2.id = "sd-title";
    titleH2.className = "sd-title";
    titleH2.textContent = "ShopDemo Support";
    const badge = document.createElement("span");
    badge.className = "sd-ai-badge";
    badge.textContent = "AI assistant";
    titleGroup.appendChild(titleH2);
    titleGroup.appendChild(badge);

    const actions = document.createElement("div");
    actions.className = "sd-header-actions";
    const newBtn = document.createElement("button");
    newBtn.id = "sd-new-chat";
    newBtn.className = "sd-header-btn";
    newBtn.type = "button";
    newBtn.appendChild(
      makeSvg(
        "sd-icon-sm",
        "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25ZM20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83Z"
      )
    );
    const newSpan = document.createElement("span");
    newSpan.textContent = "New chat";
    newBtn.appendChild(newSpan);

    const closeBtnEl = document.createElement("button");
    closeBtnEl.id = "sd-close";
    closeBtnEl.className = "sd-header-btn sd-close-btn";
    closeBtnEl.type = "button";
    closeBtnEl.setAttribute("aria-label", "Close chat");
    closeBtnEl.appendChild(
      makeSvg(
        "sd-icon-sm",
        "M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12 19 6.41Z"
      )
    );

    actions.appendChild(newBtn);
    actions.appendChild(closeBtnEl);
    header.appendChild(titleGroup);
    header.appendChild(actions);

    const bodyWrap = document.createElement("div");
    bodyWrap.className = "sd-body-wrap";

    const msgLog = document.createElement("div");
    msgLog.id = "sd-messages";
    msgLog.className = "sd-messages";
    msgLog.setAttribute("role", "log");
    msgLog.setAttribute("aria-live", "polite");
    msgLog.setAttribute("aria-relevant", "additions");

    const privOverlay = document.createElement("div");
    privOverlay.id = "sd-privacy";
    privOverlay.className = "sd-privacy-overlay";
    privOverlay.setAttribute("role", "dialog");
    privOverlay.setAttribute("aria-modal", "true");
    privOverlay.setAttribute("aria-labelledby", "privacy-notice-title");
    privOverlay.hidden = true;

    const privCard = document.createElement("div");
    privCard.className = "sd-privacy-card";

    const privHeader = document.createElement("div");
    privHeader.className = "sd-privacy-header";
    privHeader.appendChild(
      makeSvg(
        "sd-icon-shield",
        "M12 1 3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4Zm-1.4 14.5-3.6-3.6 1.41-1.41 2.19 2.18 4.99-4.99 1.41 1.41-6.4 6.41Z"
      )
    );
    const privTextWrap = document.createElement("div");
    const privTitle = document.createElement("h3");
    privTitle.id = "privacy-notice-title";
    privTitle.className = "sd-privacy-title";
    privTitle.textContent = "Before we start";
    const privP = document.createElement("p");
    privP.className = "sd-privacy-text";
    privP.textContent =
      "Your messages are processed by an AI service to answer your questions. Don't share payment details here.";
    privTextWrap.appendChild(privTitle);
    privTextWrap.appendChild(privP);
    privHeader.appendChild(privTextWrap);

    const privActions = document.createElement("div");
    privActions.className = "sd-privacy-actions";
    const privLink = document.createElement("a");
    privLink.className = "sd-link";
    privLink.href = "/privacy";
    privLink.target = "_blank";
    privLink.rel = "noopener noreferrer";
    privLink.textContent = "Privacy policy";
    const privOk = document.createElement("button");
    privOk.id = "sd-privacy-ok";
    privOk.className = "sd-btn-primary";
    privOk.type = "button";
    privOk.textContent = "Got it";
    privActions.appendChild(privLink);
    privActions.appendChild(privOk);

    privCard.appendChild(privHeader);
    privCard.appendChild(privActions);
    privOverlay.appendChild(privCard);

    bodyWrap.appendChild(msgLog);
    bodyWrap.appendChild(privOverlay);

    const formEl = document.createElement("form");
    formEl.id = "sd-form";
    formEl.className = "sd-form";
    formEl.noValidate = true;

    const formRow = document.createElement("div");
    formRow.className = "sd-form-row";
    const lbl = document.createElement("label");
    lbl.setAttribute("for", "sd-input");
    lbl.className = "sd-sr-only";
    lbl.textContent = "Ask about orders, returns, shipping";
    const ta = document.createElement("textarea");
    ta.id = "sd-input";
    ta.className = "sd-input";
    ta.rows = 1;
    ta.maxLength = MAX_LEN;
    ta.placeholder = "Ask about orders, returns, shipping...";
    const sendB = document.createElement("button");
    sendB.id = "sd-send";
    sendB.className = "sd-send";
    sendB.type = "submit";
    sendB.setAttribute("aria-label", "Send");
    const sendLbl = document.createElement("span");
    sendLbl.className = "sd-send-label";
    sendLbl.textContent = "Send";
    sendB.appendChild(sendLbl);
    sendB.appendChild(makeSvg("sd-send-icon", "M2.01 21 23 12 2.01 3 2 10l15 2-15 2z"));
    formRow.appendChild(lbl);
    formRow.appendChild(ta);
    formRow.appendChild(sendB);

    const cnt = document.createElement("div");
    cnt.id = "sd-counter";
    cnt.className = "sd-counter";
    cnt.hidden = true;
    cnt.textContent = "0 / 2,000";

    formEl.appendChild(formRow);
    formEl.appendChild(cnt);

    const footerEl = document.createElement("footer");
    footerEl.className = "sd-footer";
    const talkLink = document.createElement("a");
    talkLink.className = "sd-link sd-footer-link";
    talkLink.href = SUPPORT_HREF;
    talkLink.textContent = "Talk to a person";
    const hoursSpan = document.createElement("span");
    hoursSpan.className = "sd-hours";
    hoursSpan.textContent = "9 AM – 9 PM IST";
    footerEl.appendChild(talkLink);
    footerEl.appendChild(hoursSpan);

    panelSection.appendChild(header);
    panelSection.appendChild(bodyWrap);
    panelSection.appendChild(formEl);
    panelSection.appendChild(footerEl);

    document.body.appendChild(launcherBtn);
    document.body.appendChild(panelSection);
  }

  ensureWidgetDom();

  const launcher = document.getElementById("sd-launcher");
  const panel = document.getElementById("sd-panel");
  const closeBtn = document.getElementById("sd-close");
  const newChatBtn = document.getElementById("sd-new-chat");
  const privacyBox = document.getElementById("sd-privacy");
  const privacyOkBtn = document.getElementById("sd-privacy-ok");
  const messagesEl = document.getElementById("sd-messages");
  const form = document.getElementById("sd-form");
  const input = document.getElementById("sd-input");
  const counterEl = document.getElementById("sd-counter");
  const sendBtn = document.getElementById("sd-send");
  const sendLabel = sendBtn ? sendBtn.querySelector(".sd-send-label") : null;

  panel.setAttribute("data-chat-theme", chatTheme);

  let history = [];
  let isWaiting = false;
  let rateLimitInterval = null;
  let lastFailedMessage = "";
  let suggestionsContainer = null;

  function safeStorageGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (_err) {
      return null;
    }
  }

  function safeStorageSet(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch (_err) {
      // Ignore storage errors in restricted contexts.
    }
  }

  function showPrivacyIfNeeded() {
    if (safeStorageGet(PRIVACY_KEY) !== "true") {
      privacyBox.hidden = false;
    }
  }

  function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function formatTimestamp() {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function renderSourcesLine(sources) {
    const srcEl = document.createElement("div");
    srcEl.className = "sd-sources";
    const labelSpan = document.createElement("span");
    labelSpan.textContent = "Sources:";
    srcEl.appendChild(labelSpan);

    const visible = sources.slice(0, MAX_VISIBLE_SOURCES);
    visible.forEach((s) => {
      if (s.type === "order") {
        const a = document.createElement("a");
        a.className = "sd-source-chip sd-source-link sd-mono";
        a.href = `/orders/${encodeURIComponent(s.id)}`;
        a.textContent = `order ${s.id}`;
        srcEl.appendChild(a);
      } else if (s.type === "product") {
        const a = document.createElement("a");
        a.className = "sd-source-chip sd-source-link sd-mono";
        a.href = `/product/${encodeURIComponent(s.id)}`;
        a.textContent = `product ${s.id}`;
        srcEl.appendChild(a);
      } else {
        const span = document.createElement("span");
        span.className = "sd-source-chip";
        span.textContent = `${s.type} ${s.id}`;
        srcEl.appendChild(span);
      }
    });

    if (sources.length > MAX_VISIBLE_SOURCES) {
      const more = document.createElement("span");
      more.className = "sd-source-more";
      more.textContent = `+${sources.length - MAX_VISIBLE_SOURCES} more`;
      srcEl.appendChild(more);
    }

    return srcEl;
  }

  function createActionsRow(actions) {
    const actionsEl = document.createElement("div");
    actionsEl.className = "sd-msg-actions";
    actions.forEach((act) => {
      if (act.href) {
        const a = document.createElement("a");
        a.className = "sd-action-link";
        a.href = act.href;
        a.textContent = act.label;
        actionsEl.appendChild(a);
      } else {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = act.danger
          ? "sd-action-btn sd-action-btn-danger"
          : "sd-action-btn sd-action-btn-outline";
        btn.textContent = act.label;
        btn.addEventListener("click", act.onClick);
        actionsEl.appendChild(btn);
      }
    });
    return actionsEl;
  }

  function addMessage(text, kind, options = {}) {
    const turn = document.createElement("div");
    if (kind === "user") {
      turn.className = "sd-turn sd-turn-user";
    } else if (kind === "bot") {
      turn.className = "sd-turn sd-turn-bot";
    } else {
      turn.className = "sd-turn sd-turn-bot sd-turn-full";
    }

    if (kind === "bot") {
      const label = document.createElement("span");
      label.className = "sd-sender-label";
      label.textContent = "AI assistant";
      turn.appendChild(label);
    }

    const body = document.createElement("div");
    if (kind === "user") {
      body.className = "sd-bubble sd-bubble-user";
      body.textContent = text;
    } else if (kind === "bot") {
      body.className = "sd-bubble sd-bubble-bot";
      renderFormattedReply(body, text, document);
    } else if (kind === "auth") {
      body.className = "sd-banner-auth";
      body.setAttribute("role", "region");
      body.setAttribute("aria-label", "Sign in prompt");
      body.textContent = text;
    } else if (kind === "warn") {
      body.className = "sd-banner-warn";
      body.setAttribute("role", "region");
      body.setAttribute("aria-label", "Rate limit notice");
      body.textContent = text;
    } else {
      body.className = "sd-banner-error";
      body.setAttribute("role", "region");
      body.setAttribute("aria-label", "Error notice");
      body.textContent = text;
    }

    if (INDIC_RE.test(text)) {
      body.classList.add("sd-indic");
    }

    if (Array.isArray(options.actions) && options.actions.length > 0) {
      body.appendChild(createActionsRow(options.actions));
    }

    turn.appendChild(body);

    if (kind === "user" || kind === "bot") {
      const meta = document.createElement("div");
      meta.className = "sd-msg-meta";
      const timeSpan = document.createElement("span");
      timeSpan.className = "sd-msg-time";
      timeSpan.textContent = formatTimestamp();
      meta.appendChild(timeSpan);
      if (kind === "user") {
        meta.appendChild(
          makeSvg(
            "sd-ticks",
            "M18 7l-1.41-1.41-6.34 6.34 1.41 1.41L18 7zm4.24-1.41L11.66 16.17 7.48 12l-1.41 1.41L11.66 19l12-12-1.42-1.41zM.41 13.41L6 19l1.41-1.41L1.83 12 .41 13.41z"
          )
        );
      }
      turn.appendChild(meta);
    }

    if (Array.isArray(options.sources) && options.sources.length > 0) {
      turn.appendChild(renderSourcesLine(options.sources));
    }

    if (isDebug && Array.isArray(options.toolsUsed) && options.toolsUsed.length > 0) {
      const dbgEl = document.createElement("div");
      dbgEl.className = "sd-debug";
      dbgEl.textContent =
        "Tools: " +
        options.toolsUsed.map((t) => `${t.name}(${JSON.stringify(t.input || {})})`).join("; ");
      turn.appendChild(dbgEl);
    }

    messagesEl.appendChild(turn);
    scrollToBottom();
    return turn;
  }

  function addTypingIndicator() {
    const turn = document.createElement("div");
    turn.className = "sd-turn sd-turn-bot";
    turn.setAttribute("aria-label", "AI assistant is typing");

    const label = document.createElement("span");
    label.className = "sd-sender-label";
    label.textContent = "AI assistant";
    turn.appendChild(label);

    const bubble = document.createElement("div");
    bubble.className = "sd-typing-bubble";

    ["", " sd-typing-dot-2", " sd-typing-dot-3"].forEach((extraClass) => {
      const dot = document.createElement("span");
      dot.className = "sd-typing-dot" + extraClass;
      dot.setAttribute("aria-hidden", "true");
      bubble.appendChild(dot);
    });

    const srText = document.createElement("span");
    srText.className = "sd-sr-only";
    srText.textContent = "Assistant is typing...";
    bubble.appendChild(srText);

    turn.appendChild(bubble);
    messagesEl.appendChild(turn);
    scrollToBottom();
    return turn;
  }

  function renderSuggestions() {
    if (suggestionsContainer) {
      suggestionsContainer.remove();
    }
    const wrap = document.createElement("div");
    wrap.className = "sd-suggestions";

    const heading = document.createElement("span");
    heading.className = "sd-sender-label";
    heading.textContent = "Suggested questions";
    wrap.appendChild(heading);

    SUGGESTIONS.forEach((question) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "sd-chip";
      chip.textContent = question;
      chip.addEventListener("click", () => sendMessage(question));
      wrap.appendChild(chip);
    });

    suggestionsContainer = wrap;
    messagesEl.appendChild(wrap);
    scrollToBottom();
  }

  function updateCounter() {
    const len = input.value.length;
    if (len >= COUNTER_THRESHOLD) {
      counterEl.hidden = false;
      counterEl.textContent = `${len.toLocaleString("en-US")} / 2,000`;
    } else {
      counterEl.hidden = true;
    }
  }

  function setSendLabel(labelText) {
    sendBtn.setAttribute("aria-label", labelText);
    if (sendLabel) {
      sendLabel.textContent = labelText;
    } else {
      sendBtn.textContent = labelText;
    }
  }

  function startRateLimitCooldown(seconds) {
    if (rateLimitInterval) {
      window.clearInterval(rateLimitInterval);
    }
    let remaining = Math.max(1, Math.ceil(Number(seconds) || 1));
    sendBtn.disabled = true;
    setSendLabel(`Wait ${remaining}s`);

    rateLimitInterval = window.setInterval(() => {
      remaining -= 1;
      if (remaining <= 0) {
        window.clearInterval(rateLimitInterval);
        rateLimitInterval = null;
        setSendLabel("Send");
        if (!isWaiting) {
          sendBtn.disabled = false;
        }
      } else {
        setSendLabel(`Wait ${remaining}s`);
      }
    }, 1000);
  }

  async function sendMessage(rawText) {
    const message = rawText.trim();
    if (!message || isWaiting || rateLimitInterval) {
      return;
    }

    if (suggestionsContainer) {
      suggestionsContainer.remove();
      suggestionsContainer = null;
    }

    addMessage(message, "user");
    input.value = "";
    updateCounter();

    isWaiting = true;
    sendBtn.disabled = true;
    const typingEl = addTypingIndicator();

    try {
      const res = await fetch("/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-User-Id": DEMO_CUSTOMER_ID,
        },
        body: JSON.stringify({
          message,
          history: history.slice(-10),
        }),
      });

      typingEl.remove();

      if (res.status === 401) {
        addMessage("Please sign in to see your orders. Policy questions still work.", "auth", {
          actions: [{ label: "Sign in", href: "/signin" }],
        });
        return;
      }

      if (res.status === 429) {
        let retryAfter = 30;
        try {
          const errBody = await res.json();
          if (errBody && errBody.retry_after_s) {
            retryAfter = errBody.retry_after_s;
          }
        } catch (_err) {
          // Use default cooldown if body cannot be parsed.
        }
        addMessage("You're sending messages quickly. Please wait a moment.", "warn");
        startRateLimitCooldown(retryAfter);
        return;
      }

      if (!res.ok) {
        addMessage("Something went wrong. Please try again or contact support.", "error", {
          actions: [{ label: "Contact support", href: SUPPORT_HREF }],
        });
        return;
      }

      const data = await res.json();
      const reply = typeof data.reply === "string" ? data.reply : "";
      const actions =
        reply === FALLBACK_REPLY ? [{ label: "Contact support", href: SUPPORT_HREF }] : [];

      addMessage(reply, "bot", {
        sources: data.sources,
        toolsUsed: data.tools_used,
        actions,
      });

      history.push({ role: "user", content: message });
      history.push({ role: "assistant", content: reply });
      history = history.slice(-10);
    } catch (_err) {
      typingEl.remove();
      lastFailedMessage = message;
      addMessage(
        "We couldn't reach the assistant. Check your connection and try again.",
        "error",
        {
          actions: [
            {
              label: "Retry",
              danger: true,
              onClick: () => {
                if (lastFailedMessage) {
                  sendMessage(lastFailedMessage);
                }
              },
            },
          ],
        }
      );
    } finally {
      isWaiting = false;
      if (!rateLimitInterval) {
        sendBtn.disabled = false;
      }
      input.focus();
    }
  }

  function resetChat() {
    history = [];
    while (messagesEl.firstChild) {
      messagesEl.removeChild(messagesEl.firstChild);
    }
    addMessage(WELCOME_TEXT, "bot");
    renderSuggestions();
    input.focus();
  }

  function openPanel() {
    panel.hidden = false;
    launcher.setAttribute("aria-expanded", "true");
    showPrivacyIfNeeded();
    input.focus();
  }

  function closePanel() {
    if (isStandalone) {
      return;
    }
    panel.hidden = true;
    launcher.setAttribute("aria-expanded", "false");
    launcher.focus();
  }

  function getFocusableElements() {
    const selector =
      'button:not([disabled]):not([hidden]), a[href], textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
    return Array.from(panel.querySelectorAll(selector)).filter(
      (el) => el.offsetParent !== null
    );
  }

  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !isStandalone) {
      event.preventDefault();
      closePanel();
      return;
    }

    if (event.key === "Tab" && !panel.hidden && !isStandalone) {
      const focusables = getFocusableElements();
      if (focusables.length === 0) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  });

  launcher.addEventListener("click", openPanel);
  closeBtn.addEventListener("click", closePanel);
  newChatBtn.addEventListener("click", resetChat);

  privacyOkBtn.addEventListener("click", () => {
    privacyBox.hidden = true;
    safeStorageSet(PRIVACY_KEY, "true");
    input.focus();
  });

  input.addEventListener("input", updateCounter);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage(input.value);
  });

  if (isStandalone) {
    panel.hidden = false;
    showPrivacyIfNeeded();
    resetChat();
  } else {
    panel.hidden = true;
    launcher.setAttribute("aria-expanded", "false");
    addMessage(WELCOME_TEXT, "bot");
    renderSuggestions();
  }
})();
