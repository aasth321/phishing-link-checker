// All communication with the FastAPI backend goes through this file.

// Backend address. Override it with VITE_API_URL in admin-console/.env if needed.
export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// The admin API key is typed in at login and kept only for this browser tab
// (sessionStorage). It is never written into the source code.
const KEY_NAME = "phishing-protector-admin-key";

export const getApiKey = () => sessionStorage.getItem(KEY_NAME) || "";
export const saveApiKey = (key) => sessionStorage.setItem(KEY_NAME, key);
export const clearApiKey = () => sessionStorage.removeItem(KEY_NAME);

export class AuthError extends Error {}

/** Turn FastAPI error responses into a readable message. */
function errorMessage(data, status) {
  if (Array.isArray(data?.detail)) {
    return data.detail.map((item) => item.msg.replace(/^Value error, /, "")).join(" ");
  }
  return data?.detail || `Request failed (HTTP ${status})`;
}

/**
 * Call the backend and return the JSON answer.
 * Throws AuthError for a missing/wrong API key and Error for other problems.
 */
export async function apiRequest(path, { method = "GET", body, apiKey = getApiKey() } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (apiKey) headers["X-API-Key"] = apiKey;

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_URL}. Is uvicorn running?`);
  }

  if (response.status === 401) throw new AuthError("Invalid or missing API key.");
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorMessage(data, response.status));
  return data;
}

/* ---------- Formatting helpers used by several pages ---------- */

export const SOURCE_LABELS = {
  model: "ML model",
  allow_list: "Allowlist",
  block_list: "Blocklist",
  popular_domain: "Popular domain",
};

export function formatPercent(value) {
  return typeof value === "number" ? `${(value * 100).toFixed(1)}%` : "-";
}

export function formatDate(value) {
  return value ? new Date(value).toLocaleString() : "-";
}

export function timeAgo(value) {
  if (!value) return "never";
  const seconds = Math.round((Date.now() - new Date(value).getTime()) / 1000);
  if (seconds < 60) return "just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} h ago`;
  return `${Math.floor(seconds / 86400)} days ago`;
}
