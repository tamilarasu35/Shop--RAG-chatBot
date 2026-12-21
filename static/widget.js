(() => {
  // Demo only: production value comes from the session cookie on the server.
  const DEMO_CUSTOMER_ID = "user_123";
  const PRIVACY_KEY = "shopdemo_privacy_dismissed";
  const FALLBACK_REPLY = "Sorry, I couldn't finish that. Please try again.";
  const SUPPORT_HREF = "mailto:help@shopdemo.example";
  const WELCOME_TEXT =
    "Hi! I'm the ShopDemo AI assistant. Ask me about your orders, products, returns, or shipping.";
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
  const suggestionsEl = document.getElementById("sd-suggestions");
  const form = document.getElementById("sd-form");
  const input = document.getElementById("sd-input");
  const counterEl = document.getElementById("sd-counter");
  const sendBtn = document.getElementById("sd-send");

  let history = [];
  let isWaiting = false;
  let rateLimitTimer = null;
  let lastFailedMessage = "";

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

  function addMessage(text, kind, options = {}) {
    const bubble = document.createElement("div");
    bubble.className = `sd-msg sd-msg-${kind}`;

    const textEl = document.createElement("div");
    if (kind === "bot") {
      appendSafeTextWithLinks(textEl, text);
    } else {
      textEl.textContent = text;
    }
    bubble.appendChild(textEl);

    if (Array.isArray(options.sources) && options.sources.length > 0) {
      const srcEl = document.createElement("div");
      srcEl.className = "sd-sources";
      srcEl.textContent =
        "Sources: " + options.sources.map((s) => `${s.type} ${s.id}`).join(", ");
      bubble.appendChild(srcEl);
    }

    if (isDebug && Array.isArray(options.toolsUsed) && options.toolsUsed.length > 0) {
      const dbgEl = document.createElement("div");
      dbgEl.className = "sd-debug";
      dbgEl.textContent =
        "Tools: " +
        options.toolsUsed.map((t) => `${t.name}(${JSON.stringify(t.input || {})})`).join("; ");
      bubble.appendChild(dbgEl);
    }

    if (Array.isArray(options.actions) && options.actions.length > 0) {
      const actionsEl = document.createElement("div");
      actionsEl.className = "sd-msg-actions";
      options.actions.forEach((act) => {
        if (act.href) {
          const a = document.createElement("a");
          a.className = "sd-action-link";
          a.href = act.href;
          a.textContent = act.label;
          actionsEl.appendChild(a);
        } else {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "sd-action-btn";
          btn.textContent = act.label;
          btn.addEventListener("click", act.onClick);
          actionsEl.appendChild(btn);
        }
      });
      bubble.appendChild(actionsEl);
    }

    messagesEl.appendChild(bubble);
    scrollToBottom();
    return bubble;
  }

  function addTypingIndicator() {
    const bubble = document.createElement("div");
    bubble.className = "sd-msg sd-msg-bot sd-typing";
    bubble.textContent = "Typing...";
    messagesEl.appendChild(bubble);
    scrollToBottom();
    return bubble;
  }

  function updateCounter() {
    const len = input.value.length;
    if (len >= COUNTER_THRESHOLD) {
      counterEl.hidden = false;
      counterEl.textContent = `${len} / ${MAX_LEN}`;
    } else {
      counterEl.hidden = true;
    }
  }

  function startRateLimitCooldown(seconds) {
    if (rateLimitTimer) {
      window.clearTimeout(rateLimitTimer);
    }
    const waitMs = Math.max(1, Number(seconds) || 1) * 1000;
    sendBtn.disabled = true;
    rateLimitTimer = window.setTimeout(() => {
      rateLimitTimer = null;
      if (!isWaiting) {
        sendBtn.disabled = false;
      }
    }, waitMs);
  }

  async function sendMessage(rawText) {
    const message = rawText.trim();
    if (!message || isWaiting || rateLimitTimer) {
      return;
    }

    suggestionsEl.hidden = true;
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
        addMessage("Please sign in to see your orders. Policy questions still work.", "error", {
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
        addMessage("You're sending messages quickly. Please wait a moment.", "error");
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
      if (!rateLimitTimer) {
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
    suggestionsEl.hidden = false;
    addMessage(WELCOME_TEXT, "bot");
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

  suggestionsEl.querySelectorAll(".sd-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const q = chip.dataset.question || chip.textContent;
      sendMessage(q);
    });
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
  }
})();
