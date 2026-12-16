(() => {
  const STORAGE_KEY = "vocabank_ar_pending_search";
  const MAX_AGE_MS = 3 * 60 * 1000;

  function log(...args) {
    try {
      console.log("[VocaBank AR]", ...args);
    } catch (e) {}
  }

  function extractQueryFromUrl(urlStr) {
    try {
      const m = String(urlStr || "").match(/[#?&](?:ar_search|search)=([^&#]+)/i);
      if (m && m[1]) {
        return decodeURIComponent(m[1]).trim();
      }
    } catch (e) {}
    return "";
  }

  const host = (window.location.hostname || "").toLowerCase();
  const isRenaissance = host.includes("renaissance-go.com") || host.includes("renaissance.com");

  // ── 1) VocaBank 측 (localhost / 로컬 IP:8501): 링크 클릭 시 미리 저장 + 연결 표시 ──
  if (!isRenaissance) {
    if (window.location.port && window.location.port !== "8501") return;
    if (window.top !== window.self) return;

    document.documentElement.dataset.vocabankArExt = "1.3.0";

    const captureHandler = (ev) => {
      const anchor = ev.target && ev.target.closest ? ev.target.closest("a[href*='renaissance-go.com']") : null;
      if (!anchor) return;
      const q = extractQueryFromUrl(anchor.href);
      if (!q) return;
      const payload = { query: q, ts: Date.now(), clickedArTile: false };
      chrome.storage.local.set({ [STORAGE_KEY]: payload }, () => {
        log("Saved pending AR search from VocaBank click:", q);
      });
    };

    document.addEventListener("click", captureHandler, true);
    document.addEventListener("auxclick", captureHandler, true);

    const showConnectedPill = () => {
      if (!document.body || document.getElementById("vocabank-ext-ready-pill")) return;
      const pill = document.createElement("div");
      pill.id = "vocabank-ext-ready-pill";
      pill.textContent = "🧩 AR 자동검색 도우미 v1.3 연결됨";
      Object.assign(pill.style, {
        position: "fixed",
        bottom: "12px",
        right: "14px",
        zIndex: "999999",
        background: "rgba(22, 163, 74, 0.92)",
        color: "#ffffff",
        padding: "6px 12px",
        borderRadius: "999px",
        fontSize: "12px",
        fontWeight: "700",
        fontFamily: "system-ui, -apple-system, 'Malgun Gothic', sans-serif",
        boxShadow: "0 4px 12px rgba(0,0,0,0.16)",
        pointerEvents: "none",
      });
      document.body.appendChild(pill);
    };

    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", showConnectedPill, { once: true });
    } else {
      showConnectedPill();
    }
    return;
  }

  // ── 2) Renaissance AR 페이지 측 ──

  let activeTimer = null;

  function querySelectorAllDeep(selector, root = document) {
    const results = [];
    const visited = new Set();

    function walk(node) {
      if (!node || visited.has(node)) return;
      visited.add(node);
      try {
        if (node.querySelectorAll) {
          for (const el of node.querySelectorAll(selector)) results.push(el);
        }
      } catch (e) {}
      let allEls = [];
      try {
        allEls = node.querySelectorAll ? node.querySelectorAll("*") : [];
      } catch (e) {}
      for (const el of allEls) {
        if (el.shadowRoot) walk(el.shadowRoot);
      }
    }

    walk(root);
    return results;
  }

  function showToast(msg, bg = "#0284c7", autoHideMs = 0, copyText = "") {
    if (window.top !== window.self) return;
    if (!document.body) {
      document.addEventListener("DOMContentLoaded", () => showToast(msg, bg, autoHideMs, copyText), { once: true });
      return;
    }
    let el = document.getElementById("vocabank-ar-helper-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "vocabank-ar-helper-toast";
      Object.assign(el.style, {
        position: "fixed",
        top: "14px",
        right: "14px",
        zIndex: "2147483647",
        padding: "11px 15px",
        borderRadius: "12px",
        color: "#ffffff",
        fontFamily: "system-ui, -apple-system, 'Malgun Gothic', sans-serif",
        fontSize: "13px",
        fontWeight: "700",
        boxShadow: "0 8px 24px rgba(0,0,0,0.22)",
        display: "flex",
        alignItems: "center",
        gap: "8px",
        maxWidth: "460px",
      });
      document.body.appendChild(el);
    }
    el.style.background = bg;
    el.innerHTML = "";
    const span = document.createElement("span");
    span.textContent = msg;
    el.appendChild(span);

    if (copyText) {
      const copyBtn = document.createElement("button");
      copyBtn.textContent = "📋 제목 복사";
      Object.assign(copyBtn.style, {
        background: "rgba(255,255,255,0.25)",
        border: "none",
        color: "#fff",
        borderRadius: "6px",
        padding: "3px 8px",
        cursor: "pointer",
        fontWeight: "700",
        fontSize: "12px",
        whiteSpace: "nowrap",
      });
      copyBtn.onclick = () => {
        navigator.clipboard?.writeText(copyText).then(() => {
          copyBtn.textContent = "✅ 복사됨";
        });
      };
      el.appendChild(copyBtn);
    }

    const closeBtn = document.createElement("button");
    closeBtn.textContent = "✕";
    Object.assign(closeBtn.style, {
      background: "rgba(255,255,255,0.22)",
      border: "none",
      color: "#fff",
      borderRadius: "6px",
      padding: "2px 6px",
      cursor: "pointer",
      fontWeight: "700",
    });
    closeBtn.onclick = () => {
      if (activeTimer) clearInterval(activeTimer);
      chrome.storage.local.remove(STORAGE_KEY);
      el.remove();
    };
    el.appendChild(closeBtn);

    if (autoHideMs > 0) {
      setTimeout(() => {
        if (el && el.parentNode) el.remove();
      }, autoHideMs);
    }
  }

  function showIdleIndicator() {
    if (window.top !== window.self) return;
    if (!document.body) {
      document.addEventListener("DOMContentLoaded", showIdleIndicator, { once: true });
      return;
    }
    if (document.getElementById("vocabank-ar-helper-toast") || document.getElementById("vocabank-ar-idle-pill")) return;
    const pill = document.createElement("div");
    pill.id = "vocabank-ar-idle-pill";
    pill.textContent = "🧩 VocaBank AR 도우미 v1.3 작동중";
    Object.assign(pill.style, {
      position: "fixed",
      bottom: "12px",
      right: "14px",
      zIndex: "2147483646",
      background: "rgba(15, 23, 42, 0.78)",
      color: "#e2e8f0",
      padding: "5px 11px",
      borderRadius: "999px",
      fontSize: "11px",
      fontWeight: "700",
      fontFamily: "system-ui, -apple-system, 'Malgun Gothic', sans-serif",
      pointerEvents: "none",
    });
    document.body.appendChild(pill);
  }

  function isVisible(el) {
    if (!el) return false;
    try {
      const style = window.getComputedStyle(el);
      if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") return false;
      const rect = el.getBoundingClientRect();
      return rect.width > 20 && rect.height > 12;
    } catch (e) {
      return false;
    }
  }

  function getElMeta(el) {
    return [
      el.placeholder,
      el.getAttribute("aria-label"),
      el.getAttribute("data-testid"),
      el.getAttribute("data-automation-id"),
      el.title,
      el.name,
      el.id,
      typeof el.className === "string" ? el.className : "",
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
  }

  function setNativeInputValue(input, value) {
    input.focus();
    input.click();
    const proto = window.HTMLInputElement.prototype;
    const descriptor = Object.getOwnPropertyDescriptor(proto, "value");
    if (descriptor && descriptor.set) {
      descriptor.set.call(input, value);
    } else {
      input.value = value;
    }
    try {
      input.dispatchEvent(
        new InputEvent("input", {
          bubbles: true,
          composed: true,
          cancelable: true,
          data: value,
          inputType: "insertText",
        })
      );
    } catch (e) {
      input.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
    }
    input.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
  }

  function findBookSearchInput() {
    const inputs = querySelectorAllDeep("input");
    const candidates = inputs.filter((inp) => {
      if (inp.closest && inp.closest("#vocabank-ar-helper-toast")) return false;
      const t = (inp.type || "text").toLowerCase();
      if (!["text", "search", ""].includes(t)) return false;
      if (inp.disabled || inp.readOnly || !isVisible(inp)) return false;
      const meta = getElMeta(inp);
      if (/(user|login|pass|email|school|rpid|pin|captcha)/.test(meta)) return false;
      return true;
    });

    if (candidates.length === 0) return null;

    const strong = candidates.find((inp) => {
      const meta = getElMeta(inp);
      return (
        inp.type === "search" ||
        /(book|title|author|quiz|find|search|keyword|discover|책|제목|검색)/.test(meta)
      );
    });
    if (strong) return strong;

    const hrefLow = window.location.href.toLowerCase();
    if (/(acceleratedreader|student\/find|ar\/|quiz|findbook|discover|\/sdp)/.test(hrefLow)) {
      candidates.sort((a, b) => b.getBoundingClientRect().width - a.getBoundingClientRect().width);
      return candidates[0];
    }
    return null;
  }

  function findSearchButton(nearInput) {
    const rootNode = nearInput.getRootNode ? nearInput.getRootNode() : document;
    const containers = [
      nearInput.closest && nearInput.closest("form"),
      nearInput.parentElement,
      nearInput.parentElement?.parentElement,
      nearInput.parentElement?.parentElement?.parentElement,
      rootNode,
    ].filter(Boolean);

    for (const box of containers) {
      const btns = querySelectorAllDeep("button, input[type='submit'], [role='button']", box);
      const named = btns.find((b) => {
        if (!isVisible(b) || b.disabled) return false;
        if (b.closest && b.closest("#vocabank-ar-helper-toast")) return false;
        const txt = ((b.innerText || b.value || "") + " " + getElMeta(b)).toLowerCase();
        if (/(clear|close|cancel|reset|지우기|닫기|취소)/.test(txt)) return false;
        return /(search|find|go|submit|magnif|검색|찾기)/.test(txt);
      });
      if (named) return named;

      if (box !== rootNode) {
        const iconBtn = btns.find((b) => {
          if (!isVisible(b) || b.disabled) return false;
          if (b.closest && b.closest("#vocabank-ar-helper-toast")) return false;
          const txt = ((b.innerText || b.value || "") + " " + getElMeta(b)).toLowerCase();
          if (/(clear|close|cancel|reset|remove|지우기|닫기|취소)/.test(txt)) return false;
          return b.type === "submit" || b.querySelector("svg, mat-icon, i") !== null;
        });
        if (iconBtn) return iconBtn;
      }
    }

    const allBtns = querySelectorAllDeep("button, input[type='submit']");
    return (
      allBtns.find((b) => {
        if (!isVisible(b) || b.disabled) return false;
        if (b.closest && b.closest("#vocabank-ar-helper-toast")) return false;
        const txt = (b.innerText || b.value || b.getAttribute("aria-label") || "").trim().toLowerCase();
        return txt === "search" || txt === "find" || txt === "검색" || txt === "find books";
      }) || null
    );
  }

  function findSearchToggleOrArTile(clickedArTile) {
    const els = querySelectorAllDeep("a, button, [role='button'], [role='tab'], div[tabindex], mat-card");

    const searchToggle = els.find((el) => {
      if (!isVisible(el)) return false;
      if (el.closest && el.closest("#vocabank-ar-helper-toast")) return false;
      const txt = (el.innerText || el.getAttribute("aria-label") || "").trim().toLowerCase();
      return txt === "search" || txt === "search books" || txt === "find a book" || txt === "검색";
    });
    if (searchToggle) return { type: "search_toggle", el: searchToggle };

    if (!clickedArTile) {
      const arTile = els.find((el) => {
        if (!isVisible(el)) return false;
        const txt = (el.innerText || el.getAttribute("aria-label") || "").trim().toLowerCase();
        const href = (el.getAttribute("href") || "").toLowerCase();
        if (href.includes("acceleratedreader")) return true;
        return txt.includes("accelerated reader") && txt.length < 80;
      });
      if (arTile) return { type: "ar_tile", el: arTile };
    }
    return null;
  }

  function pressEnter(input) {
    const opts = {
      key: "Enter",
      code: "Enter",
      keyCode: 13,
      which: 13,
      bubbles: true,
      composed: true,
      cancelable: true,
    };
    input.dispatchEvent(new KeyboardEvent("keydown", opts));
    input.dispatchEvent(new KeyboardEvent("keypress", opts));
    input.dispatchEvent(new KeyboardEvent("keyup", opts));
    const form = input.closest && input.closest("form");
    if (form) {
      if (typeof form.requestSubmit === "function") {
        try {
          form.requestSubmit();
        } catch (e) {
          form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true, composed: true }));
        }
      } else {
        form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true, composed: true }));
      }
    }
  }

  function triggerSearchOnInput(input, query) {
    log("Found search input:", input, "query:", query);
    setNativeInputValue(input, query);
    showToast(`⌨️ "${query}" 입력 완료 → 검색 실행 중...`, "#0284c7", 0, query);

    setTimeout(() => {
      if ((input.value || "").trim().toLowerCase() !== query.toLowerCase()) {
        setNativeInputValue(input, query);
      }
      const btn = findSearchButton(input);
      if (btn) {
        log("Clicking search button:", btn);
        btn.click();
      }
      setTimeout(() => {
        pressEnter(input);
      }, 150);

      chrome.storage.local.remove(STORAGE_KEY);
      showToast(`✅ AR 검색 실행 완료: "${query}"`, "#16a34a", 5000, query);
    }, 350);
  }

  function startWatcher(pending) {
    if (!pending || !pending.query) return;
    if (Date.now() - (pending.ts || 0) > MAX_AGE_MS) {
      chrome.storage.local.remove(STORAGE_KEY);
      return;
    }

    if (activeTimer) clearInterval(activeTimer);
    log("Watcher started for:", pending.query, "at", window.location.href);
    showToast(`📚 VocaBank AR 도우미: "${pending.query}" 검색창 찾는 중...`, "#0284c7", 0, pending.query);

    let attempts = 0;
    let clickedArTile = Boolean(pending.clickedArTile);
    let clickedSearchToggle = false;
    const maxAttempts = 60;

    activeTimer = setInterval(() => {
      attempts += 1;
      if (attempts > maxAttempts) {
        clearInterval(activeTimer);
        activeTimer = null;
        showToast(`⚠️ 검색창을 자동으로 찾지 못했습니다. 복사 버튼으로 붙여넣어 주세요!`, "#d97706", 15000, pending.query);
        return;
      }

      const searchInput = findBookSearchInput();
      if (searchInput) {
        clearInterval(activeTimer);
        activeTimer = null;
        triggerSearchOnInput(searchInput, pending.query);
        return;
      }

      if (!clickedSearchToggle || !clickedArTile) {
        const nav = findSearchToggleOrArTile(clickedArTile);
        if (nav) {
          if (nav.type === "search_toggle" && !clickedSearchToggle) {
            clickedSearchToggle = true;
            log("Clicking search toggle:", nav.el);
            nav.el.click();
          } else if (nav.type === "ar_tile" && !clickedArTile) {
            clickedArTile = true;
            chrome.storage.local.set({ [STORAGE_KEY]: { ...pending, clickedArTile: true } });
            showToast(`🚀 Accelerated Reader로 이동 중... ("${pending.query}")`, "#7c3aed", 0, pending.query);
            nav.el.click();
          }
        }
      }
    }, 500);
  }

  function bootWatcher(payload) {
    const run = () => startWatcher(payload);
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", run, { once: true });
    } else {
      run();
    }
  }

  // background.js가 직후에 storage를 저장해도 즉시 반응하도록 리스너 등록
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "local" && changes[STORAGE_KEY] && changes[STORAGE_KEY].newValue) {
      bootWatcher(changes[STORAGE_KEY].newValue);
    }
  });

  const hashQuery = extractQueryFromUrl(window.location.href);
  if (hashQuery) {
    const payload = { query: hashQuery, ts: Date.now(), clickedArTile: false };
    chrome.storage.local.set({ [STORAGE_KEY]: payload }, () => {
      bootWatcher(payload);
    });
  } else {
    chrome.storage.local.get([STORAGE_KEY], (res) => {
      if (res && res[STORAGE_KEY]) {
        bootWatcher(res[STORAGE_KEY]);
      } else {
        showIdleIndicator();
      }
    });
  }
})();
