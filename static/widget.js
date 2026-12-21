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

  const isStandalone = document.body.dataset.standalone === "true";
  const isDebug = new URLSearchParams(window.location.search).get("debug") === "1";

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

  function appendSafeTextWithLinks(container, text) {
    const urlPattern = /(https:\/\/[^\s<>()]+)/g;
    let lastIndex = 0;
    let match = urlPattern.exec(text);

    while (match !== null) {
      if (match.index > lastIndex) {
        container.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
      }
      const link = document.createElement("a");
      link.href = match[1];
      link.textContent = match[1];
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.className = "sd-link";
      container.appendChild(link);
      lastIndex = match.index + match[1].length;
      match = urlPattern.exec(text);
    }

    if (lastIndex < text.length) {
      container.appendChild(document.createTextNode(text.slice(lastIndex)));
    }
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
      appendSafeTextWithLinks(body, text);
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

    if (Array.isArray(options.actions) && options.actions.length > 0) {
      body.appendChild(createActionsRow(options.actions));
    }

    turn.appendChild(body);

    if (Array.isArray(options.sources) && options.sources.length > 0) {
      const srcEl = document.createElement("div");
      srcEl.className = "sd-sources";
      srcEl.textContent =
        "Sources: " + options.sources.map((s) => `${s.type} ${s.id}`).join(", ");
      turn.appendChild(srcEl);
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

  function startRateLimitCooldown(seconds) {
    if (rateLimitInterval) {
      window.clearInterval(rateLimitInterval);
    }
    let remaining = Math.max(1, Math.ceil(Number(seconds) || 1));
    sendBtn.disabled = true;
    sendBtn.textContent = `Wait ${remaining}s`;

    rateLimitInterval = window.setInterval(() => {
      remaining -= 1;
      if (remaining <= 0) {
        window.clearInterval(rateLimitInterval);
        rateLimitInterval = null;
        sendBtn.textContent = "Send";
        if (!isWaiting) {
          sendBtn.disabled = false;
        }
      } else {
        sendBtn.textContent = `Wait ${remaining}s`;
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
