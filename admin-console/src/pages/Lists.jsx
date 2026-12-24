// Allowlist / blocklist management (one component for both lists).

import { useCallback, useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";

import { AuthError, apiRequest, formatDate } from "../api.js";
import { EmptyState, ErrorMessage } from "../components.jsx";

const TEXT = {
  allow: {
    title: "Allowlist",
    description: "Sites on the allowlist are always treated as legitimate.",
  },
  block: {
    title: "Blocklist",
    description: "Sites on the blocklist always show the phishing warning.",
  },
};

export default function Lists({ listType, onAuthError }) {
  const [entries, setEntries] = useState([]);
  const [value, setValue] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  const handleError = useCallback(
    (err) => (err instanceof AuthError ? onAuthError() : setError(err.message)),
    [onAuthError]
  );

  const load = useCallback(
    () => apiRequest(`/api/lists?list_type=${listType}`).then(setEntries, handleError),
    [listType, handleError]
  );

  useEffect(() => {
    load();
  }, [load]);

  async function addEntry(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const entry = await apiRequest("/api/lists", {
        method: "POST",
        body: { value: value.trim(), list_type: listType, reason: reason.trim() || null },
      });
      setMessage(
        entry.match_type === "domain"
          ? `Added ${entry.value} and all its subdomains.`
          : `Added the exact page ${entry.value}.`
      );
      setValue("");
      setReason("");
      await load();
    } catch (err) {
      handleError(err);
    } finally {
      setSaving(false);
    }
  }

  async function removeEntry(entry) {
    if (!window.confirm(`Remove ${entry.value} from the ${TEXT[listType].title.toLowerCase()}?`)) {
      return;
    }
    try {
      await apiRequest(`/api/lists/${entry.id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      handleError(err);
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          <h1>{TEXT[listType].title}</h1>
          <p>{TEXT[listType].description} List rules are checked before the ML model.</p>
        </div>
      </header>

      <section className="panel">
        <form className="list-form" onSubmit={addEntry}>
          <input
            placeholder="Domain (example.com) or full URL (https://example.com/login)"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            maxLength={4096}
            required
          />
          <input
            placeholder="Reason (optional)"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            maxLength={300}
          />
          <button type="submit" disabled={saving}>
            <Plus size={16} /> {saving ? "Saving..." : "Add"}
          </button>
        </form>
        <p className="hint">
          A domain covers the whole site including subdomains. A URL with a path covers only that page.
        </p>

        <ErrorMessage message={error} />
        {message && <div className="success-message">{message}</div>}

        {entries.length === 0 ? (
          <EmptyState>The {TEXT[listType].title.toLowerCase()} is empty.</EmptyState>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Domain / URL</th>
                  <th>Covers</th>
                  <th>Reason</th>
                  <th>Added</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {entries.map((entry) => (
                  <tr key={entry.id}>
                    <td className="url-cell mono">{entry.value}</td>
                    <td>{entry.match_type === "domain" ? "Whole domain" : "Exact page"}</td>
                    <td>{entry.reason || "-"}</td>
                    <td>{formatDate(entry.created_at)}</td>
                    <td>
                      <button className="danger small" onClick={() => removeEntry(entry)}>
                        <Trash2 size={14} /> Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
