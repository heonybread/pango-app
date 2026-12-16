const STORAGE_KEY = "vocabank_ar_pending_search";

function extractQueryFromUrl(urlStr) {
  try {
    const m = String(urlStr || "").match(/[#?&](?:ar_search|search)=([^&#]+)/i);
    if (m && m[1]) {
      return decodeURIComponent(m[1]).trim();
    }
  } catch (e) {}
  return "";
}

function captureUrl(urlStr) {
  const q = extractQueryFromUrl(urlStr);
  if (!q) return;
  const payload = { query: q, ts: Date.now(), clickedArTile: false };
  chrome.storage.local.set({ [STORAGE_KEY]: payload });
}

// 새 탭 생성/이동 시점(302 리다이렉트·SPA 해시 삭제보다 먼저!) ar_search 캡처
chrome.tabs.onCreated.addListener((tab) => {
  if (tab && (tab.pendingUrl || tab.url)) {
    captureUrl(tab.pendingUrl || tab.url);
  }
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo && changeInfo.url) {
    captureUrl(changeInfo.url);
  } else if (tab && (tab.pendingUrl || tab.url)) {
    captureUrl(tab.pendingUrl || tab.url);
  }
});
