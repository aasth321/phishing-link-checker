// Toolbar popup: shows the status of the current tab and offers manual checks.

const SOURCE_LABELS = {
  model: "ML model",
  block_list: "blocklist",
  allow_list: "allowlist",
  popular_domain: "popular domain rule",
};

const $ = (id) => document.getElementById(id);

function send(message) {
  return chrome.runtime.sendMessage(message);
}

function percent(value) {
  return typeof value === "number" ? `${(value * 100).toFixed(1)}%` : null;
}

/** Fill the "Current website" card. */
function showSiteStatus(url, outcome) {
  $("site-url").textContent = url || "-";
  $("site-reasons").replaceChildren();

  const verdict = $("site-verdict");
  const details = $("site-details");
  details.textContent = "";

  if (!outcome || outcome.status === "skipped" || outcome.state === "skipped") {
    verdict.textContent = "Not checked";
    verdict.className = "verdict neutral";
    details.textContent =
      "Protection is off, or this is a browser, local or private-network page.";
    return;
  }

  const state = outcome.status || outcome.state;
  const result = outcome.result;

  if (state === "checking") {
    verdict.textContent = "Checking...";
    verdict.className = "verdict neutral";
  } else if (state === "error") {
    verdict.textContent = "Could not check";
    verdict.className = "verdict neutral";
    details.textContent = `${outcome.error || "Backend unavailable"}. The page was not blocked.`;
  } else if (state === "bypassed") {
    verdict.textContent = "Opened despite warning";
    verdict.className = "verdict warning";
    details.textContent = "You chose to continue to this site.";
  } else if (state === "phishing") {
    verdict.textContent = "Phishing warning";
    verdict.className = "verdict danger";
  } else {
    verdict.textContent = "Looks legitimate";
    verdict.className = "verdict safe";
  }

  if (result) {
    const probability = percent(result.phishing_probability);
    details.textContent =
      `Decided by: ${SOURCE_LABELS[result.decision_source] || result.decision_source}` +
      (probability ? ` - phishing probability ${probability}` : "");

    (result.reasons || []).slice(0, 3).forEach((reason) => {
      const item = document.createElement("li");
      item.textContent = reason;
      $("site-reasons").appendChild(item);
    });
  }
}

async function loadCurrentTab() {
  // "activeTab" lets the popup read the URL of the tab it was opened on.
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) return null;

  let status = await send({ type: "GET_TAB_STATUS", tabId: tab.id });

  if (status && status.state === "phishing" && !status.result && status.url) {
    status = { ...status, result: await send({ type: "GET_RESULT", url: status.url }) };
  }

  // Not checked yet (e.g. the tab was open before the extension started).
  if (!status || (status.state !== "skipped" && !status.result && status.state !== "bypassed")) {
    const outcome = await send({ type: "CHECK_URL", url: tab.url || "" });
    showSiteStatus(tab.url, outcome);
  } else {
    showSiteStatus(status.url || tab.url, status);
  }
  return tab;
}

async function loadBackendStatus() {
  const health = await send({ type: "HEALTH" });
  const dot = $("backend-dot");

  if (health.online && health.model_loaded) {
    dot.className = "dot online";
    $("backend-text").textContent = `Backend online - model ${health.model_version}`;
  } else if (health.online) {
    dot.className = "dot warning";
    $("backend-text").textContent = "Backend online, but the model is not loaded";
  } else {
    dot.className = "dot offline";
    $("backend-text").textContent = "Backend offline - start it with uvicorn";
  }
}

async function loadRecentChecks() {
  const { recentChecks = [] } = await chrome.storage.local.get("recentChecks");
  const list = $("recent-list");
  if (!recentChecks.length) return;

  list.replaceChildren(
    ...recentChecks.map((check) => {
      const item = document.createElement("li");
      const badge = document.createElement("span");
      badge.className = `pill ${check.verdict === "phishing" ? "danger" : "safe"}`;
      badge.textContent = check.verdict === "phishing" ? "Phishing" : "OK";
      const text = document.createElement("span");
      text.className = "recent-url";
      text.textContent = check.url;
      text.title = `${check.url}\n${new Date(check.time).toLocaleString()}`;
      item.append(badge, text);
      return item;
    })
  );
}

async function setupProtectionToggle() {
  const { settings = {} } = await chrome.storage.local.get("settings");
  const toggle = $("protection-toggle");
  toggle.checked = settings.protectionEnabled !== false;

  toggle.addEventListener("change", async () => {
    const { settings: current = {} } = await chrome.storage.local.get("settings");
    await chrome.storage.local.set({
      settings: { ...current, protectionEnabled: toggle.checked },
    });
    await send({ type: "SETTINGS_CHANGED" });
  });
}

function setupManualCheck() {
  $("check-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const output = $("check-result");
    let url = $("check-input").value.trim();
    if (!/^https?:\/\//i.test(url)) url = `https://${url}`;

    output.textContent = "Checking...";
    const outcome = await send({ type: "CHECK_URL", url });

    if (outcome.status === "skipped") {
      output.textContent = "Not a public http(s) website, so it was not checked.";
    } else if (outcome.status === "error") {
      output.textContent = `Could not check: ${outcome.error}`;
    } else {
      const probability = percent(outcome.result.phishing_probability);
      output.textContent =
        `${outcome.status === "phishing" ? "PHISHING" : "Legitimate"} ` +
        `(${SOURCE_LABELS[outcome.result.decision_source]}` +
        (probability ? `, ${probability}` : "") + ")";
      await loadRecentChecks();
    }
  });
}

async function setupAdminTools(tab) {
  const { settings = {} } = await chrome.storage.local.get("settings");
  const keyInput = $("api-key-input");
  keyInput.value = settings.adminApiKey || "";

  $("save-key-button").addEventListener("click", async () => {
    const { settings: current = {} } = await chrome.storage.local.get("settings");
    await chrome.storage.local.set({
      settings: { ...current, adminApiKey: keyInput.value.trim() },
    });
    $("admin-result").textContent = "Key saved in this browser.";
  });

  const addToList = async (listType) => {
    if (!tab || !tab.url) return;
    $("admin-result").textContent = "Saving...";
    const response = await send({ type: "ADD_TO_LIST", url: tab.url, listType });
    $("admin-result").textContent = response.ok
      ? `Added ${response.entry.value} to the ${listType === "allow" ? "allowlist" : "blocklist"}. Reload the page to apply.`
      : response.error;
  };

  $("allow-button").addEventListener("click", () => addToList("allow"));
  $("block-button").addEventListener("click", () => addToList("block"));
}

document.addEventListener("DOMContentLoaded", async () => {
  setupManualCheck();
  await setupProtectionToggle();
  loadBackendStatus();
  loadRecentChecks();
  const tab = await loadCurrentTab();
  await setupAdminTools(tab);
});
