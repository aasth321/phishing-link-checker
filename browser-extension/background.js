/*
 * Phishing Link Protector - background service worker.
 *
 * How it works:
 *  1. Chrome tells us when a tab starts opening a website (webNavigation).
 *  2. We send the URL to the FastAPI backend (POST /api/check).
 *  3. Legitimate  -> nothing happens, the page opens normally.
 *     Phishing    -> the tab is sent to our warning page.
 *     Backend down -> the page opens normally and the badge shows "?".
 *                    A connection problem is never treated as phishing.
 */

// Backend address. For a deployed backend, change this AND the
// "host_permissions" entry in manifest.json.
const API_BASE = "http://127.0.0.1:8000";

const REQUEST_TIMEOUT_MS = 5000;           // give up on the backend after 5 s
const CACHE_TTL_MS = 2 * 60 * 1000;        // reuse a result for 2 minutes
const MAX_CACHE_ENTRIES = 300;
const MAX_RECENT_CHECKS = 10;
const WARNING_PAGE = chrome.runtime.getURL("warning.html");

// Requests that are already running, so one URL is never sent twice at once.
const requestsInProgress = new Map();

// The URL each tab is currently opening (to ignore out-of-date results).
const latestUrlByTab = new Map();

// When each tab was last sent to the warning page (protects against loops).
const lastWarningByTab = new Map();

/* ---------------- Settings ---------------- */

async function getSettings() {
  const { settings } = await chrome.storage.local.get("settings");
  return { protectionEnabled: true, adminApiKey: "", ...settings };
}

/* ---------------- URL helpers ---------------- */

function isLocalOrPrivateHost(hostname) {
  const host = hostname.replace(/^\[|\]$/g, "").toLowerCase();

  if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local")) {
    return true;
  }
  if (/^(127\.|10\.|192\.168\.|169\.254\.)/.test(host)) return true;
  if (/^172\.(1[6-9]|2\d|3[01])\./.test(host)) return true;
  if (host === "::1" || /^f[cd][0-9a-f]{2}:/.test(host) || host.startsWith("fe80:")) return true;
  return false;
}

/**
 * Return { url, hostname } for a website that should be checked,
 * or null for pages we skip (chrome://, file://, local network, ...).
 */
function prepareUrl(rawUrl) {
  let parsed;
  try {
    parsed = new URL(rawUrl);
  } catch {
    return null;
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
  if (isLocalOrPrivateHost(parsed.hostname)) return null;

  parsed.hash = ""; // the #fragment never reaches the website
  return { url: parsed.href, hostname: parsed.hostname.toLowerCase() };
}

/* ---------------- Result cache (chrome.storage.session) ---------------- */
// storage.session is kept in memory and cleared when the browser closes.

async function getCachedResult(url) {
  const { resultCache = {} } = await chrome.storage.session.get("resultCache");
  const entry = resultCache[url];
  return entry && Date.now() - entry.time < CACHE_TTL_MS ? entry.result : null;
}

async function setCachedResult(url, result) {
  const { resultCache = {} } = await chrome.storage.session.get("resultCache");
  resultCache[url] = { result, time: Date.now() };

  // Keep only the newest entries.
  const urls = Object.keys(resultCache);
  if (urls.length > MAX_CACHE_ENTRIES) {
    urls
      .sort((a, b) => resultCache[a].time - resultCache[b].time)
      .slice(0, urls.length - MAX_CACHE_ENTRIES)
      .forEach((oldUrl) => delete resultCache[oldUrl]);
  }
  await chrome.storage.session.set({ resultCache });
}

async function clearResultCache() {
  await chrome.storage.session.set({ resultCache: {} });
}

/* ---------------- Backend communication ---------------- */

async function fetchWithTimeout(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    return await fetch(API_BASE + path, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function requestCheck(url) {
  const response = await fetchWithTimeout("/api/check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, client: "extension" }),
  });

  if (!response.ok) {
    throw new Error(`Backend returned HTTP ${response.status}`);
  }

  const result = await response.json();
  if (!result || !["phishing", "legitimate"].includes(result.verdict)) {
    throw new Error("Unexpected response from the backend");
  }
  return result;
}

/**
 * Check a URL. Always resolves to one of:
 *   { status: "legitimate", result }
 *   { status: "phishing",   result }
 *   { status: "error",      error }   <- backend unreachable or failed
 */
async function checkUrl(url) {
  const cached = await getCachedResult(url);
  if (cached) return { status: cached.verdict, result: cached };

  if (!requestsInProgress.has(url)) {
    const request = requestCheck(url)
      .then(async (result) => {
        await setCachedResult(url, result);
        await addRecentCheck(result);
        return { status: result.verdict, result };
      })
      .catch((error) => ({
        status: "error",
        error: error.name === "AbortError" ? "Backend did not answer in time" : error.message,
      }))
      .finally(() => requestsInProgress.delete(url));

    requestsInProgress.set(url, request);
  }
  return requestsInProgress.get(url);
}

/* ---------------- Recent checks (shown in the popup) ---------------- */

async function addRecentCheck(result) {
  const { recentChecks = [] } = await chrome.storage.local.get("recentChecks");
  recentChecks.unshift({
    url: result.normalized_url,
    verdict: result.verdict,
    decisionSource: result.decision_source,
    probability: result.phishing_probability,
    time: Date.now(),
  });
  await chrome.storage.local.set({ recentChecks: recentChecks.slice(0, MAX_RECENT_CHECKS) });
}

/* ---------------- Tab status and toolbar badge ---------------- */

const BADGES = {
  legitimate: { text: "OK", color: "#16a34a" },
  phishing: { text: "!", color: "#dc2626" },
  bypassed: { text: "!", color: "#ea580c" },
  error: { text: "?", color: "#64748b" },
  checking: { text: "...", color: "#2563eb" },
  skipped: { text: "", color: "#64748b" },
};

async function setTabStatus(tabId, status) {
  const { tabStatus = {} } = await chrome.storage.session.get("tabStatus");
  tabStatus[tabId] = { ...status, time: Date.now() };
  await chrome.storage.session.set({ tabStatus });

  const badge = BADGES[status.state] || BADGES.skipped;
  try {
    await chrome.action.setBadgeText({ tabId, text: badge.text });
    await chrome.action.setBadgeBackgroundColor({ tabId, color: badge.color });
  } catch {
    // The tab was closed in the meantime.
  }
}

async function updateGlobalBadge() {
  const { protectionEnabled } = await getSettings();
  await chrome.action.setBadgeText({ text: protectionEnabled ? "" : "OFF" });
  await chrome.action.setBadgeBackgroundColor({ color: "#64748b" });
}

/* ---------------- "Continue anyway" choices ---------------- */
// Sites the user chose to open despite the warning. Kept until the browser closes.

async function isBypassed(hostname) {
  const { bypassedHosts = [] } = await chrome.storage.session.get("bypassedHosts");
  return bypassedHosts.includes(hostname);
}

async function addBypass(hostname) {
  const { bypassedHosts = [] } = await chrome.storage.session.get("bypassedHosts");
  if (!bypassedHosts.includes(hostname)) bypassedHosts.push(hostname);
  await chrome.storage.session.set({ bypassedHosts });
}

/* ---------------- Automatic checking while browsing ---------------- */

async function handleNavigation(details) {
  if (details.frameId !== 0) return; // only the main page, not iframes

  // Our own warning page: keep the red "!" badge on the tab.
  if (details.url.startsWith(WARNING_PAGE)) {
    const blockedUrl = new URL(details.url).searchParams.get("url") || "";
    await setTabStatus(details.tabId, { state: "phishing", url: blockedUrl });
    return;
  }

  const { protectionEnabled } = await getSettings();
  const target = prepareUrl(details.url);

  if (!protectionEnabled || !target) {
    await setTabStatus(details.tabId, { state: "skipped", url: details.url });
    return;
  }

  if (await isBypassed(target.hostname)) {
    await setTabStatus(details.tabId, { state: "bypassed", url: target.url });
    return;
  }

  latestUrlByTab.set(details.tabId, target.url);
  await setTabStatus(details.tabId, { state: "checking", url: target.url });

  const outcome = await checkUrl(target.url);

  // The user may already have gone to another page; ignore old results.
  if (latestUrlByTab.get(details.tabId) !== target.url) return;

  await setTabStatus(details.tabId, {
    state: outcome.status,
    url: target.url,
    result: outcome.result || null,
    error: outcome.error || null,
  });

  if (outcome.status === "phishing") {
    await showWarning(details.tabId, target.url);
  }
}

async function showWarning(tabId, url) {
  // Loop guard: one page load can trigger both onBeforeNavigate and
  // onCommitted. Redirect only once per tab and URL within one second.
  // (The warning page itself is never checked, so it cannot loop.)
  const last = lastWarningByTab.get(tabId);
  if (last && last.url === url && Date.now() - last.time < 1000) return;
  lastWarningByTab.set(tabId, { url, time: Date.now() });

  const warningUrl = `${WARNING_PAGE}?url=${encodeURIComponent(url)}`;
  try {
    await chrome.tabs.update(tabId, { url: warningUrl });
  } catch (error) {
    console.error("Could not show the warning page:", error);
  }
}

// Fires before the browser requests the page (typed URLs, links, bookmarks).
chrome.webNavigation.onBeforeNavigate.addListener(handleNavigation);

// Fires once the page has started loading. After a server redirect the URL
// here is the final destination, so redirects to phishing pages are caught.
// Already-checked URLs come from the cache, so no extra API requests are made.
chrome.webNavigation.onCommitted.addListener(handleNavigation);

chrome.tabs.onRemoved.addListener(async (tabId) => {
  latestUrlByTab.delete(tabId);
  lastWarningByTab.delete(tabId);
  const { tabStatus = {} } = await chrome.storage.session.get("tabStatus");
  delete tabStatus[tabId];
  await chrome.storage.session.set({ tabStatus });
});

chrome.runtime.onInstalled.addListener(updateGlobalBadge);
chrome.runtime.onStartup.addListener(updateGlobalBadge);

/* ---------------- Messages from the popup and the warning page ---------------- */

async function getBackendHealth() {
  try {
    const response = await fetchWithTimeout("/health");
    if (!response.ok) return { online: false, error: `HTTP ${response.status}` };
    return { online: true, ...(await response.json()) };
  } catch {
    return { online: false, error: "Backend is not reachable" };
  }
}

async function addToList(url, listType) {
  const { adminApiKey } = await getSettings();
  if (!adminApiKey) return { ok: false, error: "Enter the admin API key first." };

  const target = prepareUrl(url);
  if (!target) return { ok: false, error: "This page cannot be added." };

  try {
    const response = await fetchWithTimeout("/api/lists", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-API-Key": adminApiKey },
      body: JSON.stringify({
        value: target.hostname,
        list_type: listType,
        reason: "Added from the Chrome extension",
      }),
    });
    if (response.status === 401) return { ok: false, error: "The API key is not valid." };
    if (!response.ok) return { ok: false, error: `Backend returned HTTP ${response.status}` };

    await clearResultCache(); // the new list entry must apply immediately
    return { ok: true, entry: await response.json() };
  } catch {
    return { ok: false, error: "Backend is not reachable." };
  }
}

async function handleMessage(message, sender) {
  switch (message.type) {
    case "CHECK_URL": {
      const target = prepareUrl(message.url);
      if (!target) return { status: "skipped" };
      return checkUrl(target.url);
    }

    case "GET_TAB_STATUS": {
      const { tabStatus = {} } = await chrome.storage.session.get("tabStatus");
      return tabStatus[message.tabId] || null;
    }

    case "GET_RESULT": {
      return getCachedResult(message.url);
    }

    case "HEALTH":
      return getBackendHealth();

    case "ADD_TO_LIST":
      return addToList(message.url, message.listType);

    case "SETTINGS_CHANGED":
      await updateGlobalBadge();
      return { ok: true };

    case "PROCEED_ANYWAY": {
      // Only our own warning page may ask for this.
      if (!sender.url || !sender.url.startsWith(WARNING_PAGE) || !sender.tab) {
        return { ok: false };
      }
      const target = prepareUrl(message.url);
      if (!target) return { ok: false };

      await addBypass(target.hostname);
      await chrome.tabs.update(sender.tab.id, { url: target.url });
      return { ok: true };
    }

    default:
      return { ok: false, error: "Unknown message" };
  }
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  // Only accept messages from this extension's own pages.
  if (sender.id !== chrome.runtime.id) return false;

  handleMessage(message, sender)
    .then(sendResponse)
    .catch((error) => sendResponse({ status: "error", error: error.message }));
  return true; // keep the channel open for the async answer
});
