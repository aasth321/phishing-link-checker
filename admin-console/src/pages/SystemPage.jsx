// System status: backend connection, model information and settings.

import { useCallback, useEffect, useState } from "react";
import { KeyRound, RefreshCw } from "lucide-react";

import { API_URL, AuthError, apiRequest, formatDate, formatPercent, timeAgo } from "../api.js";
import { ErrorMessage } from "../components.jsx";

export default function SystemPage({ onAuthError, onLogout }) {
  const [health, setHealth] = useState(null);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [testing, setTesting] = useState(true);

  const load = useCallback(
    () =>
      Promise.all([apiRequest("/health", { apiKey: "" }), apiRequest("/api/stats")])
        .then(
          ([healthData, statsData]) => {
            setHealth(healthData);
            setStats(statsData);
            setError("");
          },
          (err) => {
            setHealth(null);
            if (err instanceof AuthError) onAuthError();
            else setError(err.message);
          }
        )
        .finally(() => setTesting(false)),
    [onAuthError]
  );

  useEffect(() => {
    load();
  }, [load]);

  const model = stats?.model;
  const metrics = model?.test_metrics;

  const rows = [
    ["Backend URL", API_URL],
    ["Backend status", health ? `${health.status} (API ${health.api})` : "not reachable"],
    ["Database", health?.database || "-"],
    ["Model loaded", health ? (health.model_loaded ? "yes" : "no") : "-"],
    ["Model version", model?.version || "-"],
    ["Model trained", formatDate(model?.trained_at)],
    ["Warning threshold", formatPercent(model?.threshold)],
    [
      "Popular domain rule",
      model ? `${model.popular_domain_rule ? "on" : "off"} (${model.trusted_domains} domains)` : "-",
    ],
    ["Prediction cache", stats ? `${stats.cache.entries} entries, hit rate ${formatPercent(stats.cache.hit_rate)}` : "-"],
    ["Extension last seen", timeAgo(stats?.extension?.last_check_at)],
  ];

  return (
    <>
      <header className="page-header">
        <div>
          <h1>System</h1>
          <p>Connection status and information about the detection model.</p>
        </div>
        <button
          className="secondary"
          onClick={() => {
            setTesting(true);
            load();
          }}
          disabled={testing}
        >
          <RefreshCw size={16} className={testing ? "spin" : ""} /> Test connection
        </button>
      </header>

      <ErrorMessage message={error} />

      <section className="two-columns">
        <div className="panel">
          <h2>Status</h2>
          <dl className="info-list">
            {rows.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="panel">
          <h2>Model test results</h2>
          {metrics ? (
            <>
              <dl className="info-list">
                <div><dt>Accuracy</dt><dd>{formatPercent(metrics.accuracy)}</dd></div>
                <div><dt>Precision</dt><dd>{formatPercent(metrics.precision)}</dd></div>
                <div><dt>Recall (phishing caught)</dt><dd>{formatPercent(metrics.recall)}</dd></div>
                <div><dt>F1 score</dt><dd>{formatPercent(metrics.f1_score)}</dd></div>
                <div><dt>False alarms on legitimate URLs</dt><dd>{formatPercent(metrics.false_positive_rate)}</dd></div>
              </dl>
              <p className="hint">
                Measured on websites the model never saw during training (domain-aware split).
                Full report: <code>reports/model_evaluation.json</code>.
              </p>
            </>
          ) : (
            <p className="hint">No model information available.</p>
          )}

          <h2 className="spaced">Session</h2>
          <p className="hint">The API key is kept only in this browser tab and is removed when you log out.</p>
          <button className="secondary" onClick={onLogout}>
            <KeyRound size={16} /> Log out
          </button>
        </div>
      </section>
    </>
  );
}
