/*
 * Tests for browser-extension/background.js.
 *
 * Run from the project folder (needs Node.js 18 or newer):
 *     node --test tests/extension/background.test.mjs
 *
 * The real background.js is loaded with a small fake "chrome" object, so no
 * browser is needed. The last test talks to the real backend and is skipped
 * when the backend is not running.
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const SOURCE = readFileSync(new URL("../../browser-extension/background.js", import.meta.url), "utf8");
const EXTENSION_URL = "chrome-extension://test-extension/";

/** Load background.js with fake Chrome APIs and a chosen fetch function. */
function loadExtension(fetchFunction) {
  const listeners = {};
  const event = (name) => ({ addListener: (handler) => (listeners[name] = handler) });
  const storageArea = (data = {}) => ({
    get: async (key) => ({ [key]: structuredClone(data[key]) }),
    set: async (values) => Object.assign(data, structuredClone(values)),
  });

  const tabUpdates = [];
  const badges = {};
  const chrome = {
    runtime: {
      id: "test-extension",
      getURL: (path) => EXTENSION_URL + path,
      onMessage: event("message"),
      onInstalled: event("installed"),
      onStartup: event("startup"),
    },
    webNavigation: { onBeforeNavigate: event("beforeNavigate"), onCommitted: event("committed") },
    tabs: { update: async (tabId, props) => tabUpdates.push({ tabId, ...props }), onRemoved: event("removed") },
    storage: { local: storageArea(), session: storageArea() },
    action: {
      setBadgeText: async ({ tabId, text }) => (badges[tabId ?? "all"] = text),
      setBadgeBackgroundColor: async () => {},
    },
  };

  const context = vm.createContext({
    chrome, fetch: fetchFunction, URL, URLSearchParams, AbortController, setTimeout, clearTimeout, console,
  });
  vm.runInContext(SOURCE, context);

  const navigate = (url, tabId = 1) => listeners.beforeNavigate({ tabId, frameId: 0, url });
  const sendMessage = (message, sender = { id: "test-extension" }) =>
    new Promise((resolve) => listeners.message(message, sender, resolve));

  return { context, chrome, navigate, sendMessage, tabUpdates, badges };
}

/** A fake backend that answers every check with the given verdict. */
function fakeBackend(verdict, calls = []) {
  return async (url, options) => {
    calls.push(JSON.parse(options.body).url);
    return {
      ok: true,
      status: 200,
      json: async () => ({
        verdict,
        normalized_url: JSON.parse(options.body).url,
        decision_source: "model",
        phishing_probability: verdict === "phishing" ? 0.99 : 0.05,
        threshold: 0.8,
        reasons: ["test reason"],
      }),
    };
  };
}

test("only public http(s) websites are checked", () => {
  const { context } = loadExtension(fakeBackend("legitimate"));
  assert.equal(context.prepareUrl("chrome://settings"), null);
  assert.equal(context.prepareUrl("file:///C:/test.html"), null);
  assert.equal(context.prepareUrl("http://localhost:5173/"), null);
  assert.equal(context.prepareUrl("http://192.168.1.1/admin"), null);
  assert.equal(context.prepareUrl("http://172.20.0.5/"), null);
  assert.equal(context.prepareUrl("https://example.com/page#top").url, "https://example.com/page");
});

test("a phishing verdict sends the tab to the warning page", async () => {
  const extension = loadExtension(fakeBackend("phishing"));
  await extension.navigate("http://bad-login.test/verify");

  assert.equal(extension.tabUpdates.length, 1);
  assert.ok(extension.tabUpdates[0].url.startsWith(`${EXTENSION_URL}warning.html?url=`));
  assert.equal(extension.badges[1], "!");
});

test("a legitimate verdict lets the page open normally", async () => {
  const extension = loadExtension(fakeBackend("legitimate"));
  await extension.navigate("https://example.com/");

  assert.equal(extension.tabUpdates.length, 0);
  assert.equal(extension.badges[1], "OK");
});

test("a backend failure is never treated as phishing", async () => {
  const extension = loadExtension(async () => {
    throw new TypeError("Failed to fetch");
  });
  await extension.navigate("http://bad-login.test/verify");

  assert.equal(extension.tabUpdates.length, 0);
  assert.equal(extension.badges[1], "?");
});

test("repeated visits use the cache instead of calling the backend again", async () => {
  const calls = [];
  const extension = loadExtension(fakeBackend("legitimate", calls));
  await extension.navigate("https://example.com/a");
  await extension.navigate("https://example.com/a");
  await extension.navigate("https://example.com/a#section");

  assert.equal(calls.length, 1);
});

test("'continue anyway' from the warning page stops further warnings for that site", async () => {
  const calls = [];
  const extension = loadExtension(fakeBackend("phishing", calls));

  const fromWarningPage = { id: "test-extension", url: `${EXTENSION_URL}warning.html?url=x`, tab: { id: 1 } };
  const answer = await extension.sendMessage(
    { type: "PROCEED_ANYWAY", url: "http://bad-login.test/verify" },
    fromWarningPage
  );
  assert.equal(answer.ok, true);

  await extension.navigate("http://bad-login.test/verify");
  assert.equal(calls.length, 0); // not checked again: no warning loop
  assert.equal(extension.tabUpdates.at(-1).url, "http://bad-login.test/verify");
});

test("'continue anyway' is refused from anywhere except the warning page", async () => {
  const extension = loadExtension(fakeBackend("phishing"));
  const answer = await extension.sendMessage(
    { type: "PROCEED_ANYWAY", url: "http://bad-login.test/verify" },
    { id: "test-extension", url: `${EXTENSION_URL}popup.html`, tab: { id: 1 } }
  );
  assert.equal(answer.ok, false);
});

test("nothing is checked while protection is switched off", async () => {
  const calls = [];
  const extension = loadExtension(fakeBackend("phishing", calls));
  await extension.chrome.storage.local.set({ settings: { protectionEnabled: false } });
  await extension.navigate("http://bad-login.test/verify");

  assert.equal(calls.length, 0);
  assert.equal(extension.tabUpdates.length, 0);
});

test("extension and real backend work together", async (t) => {
  const backendUp = await fetch("http://127.0.0.1:8000/health").then((r) => r.ok, () => false);
  if (!backendUp) {
    t.skip("backend is not running on http://127.0.0.1:8000");
    return;
  }

  const extension = loadExtension(fetch);
  await extension.navigate("http://paypal-secure-login.verify-account.test/signin", 1);
  await extension.navigate("https://en.wikipedia.org/wiki/Phishing", 2);

  assert.equal(extension.tabUpdates.length, 1);
  assert.equal(extension.tabUpdates[0].tabId, 1);
  assert.equal(extension.badges[2], "OK");
});
