// Overview: totals, 7-day activity, recent checks and system status.

import { useCallback, useEffect, useState } from "react";
import { Globe, Link, Puzzle, RefreshCw, ShieldAlert, ShieldCheck } from "lucide-react";

import { AuthError, apiRequest, formatPercent, SOURCE_LABELS, timeAgo } from "../api.js";
import { EmptyState, ErrorMessage, SourceBadge, StatCard, VerdictBadge } from "../components.jsx";

const REFRESH_EVERY_MS = 10_000;

function DailyChart({ days }) {
  const highest = Math.max(1, ...days.map((day) => day.phishing + day.legitimate));

  return (
    <div className="bar-chart">
      {days.map((day) => {
        const total = day.phishing + day.legitimate;
        return (
          <div className="bar-column" key={day.date} title={`${day.date}: ${total} checks`}>
            <span className="bar-value">{total || ""}</span>
            <div className="bar-track">
              <div className="bar legit" style={{ height: `${(day.legitimate / highest) * 100}%` }} />
              <div className="bar phishing" style={{ height: `${(day.phishing / highest) * 100}%` }} />
            </div>
            <span className="bar-label">
              {new Date(`${day.date}T00:00:00Z`).toLocaleDateString(undefined, {
                weekday: "short",
                timeZone: "UTC",
              })}
            </span>
          </div>
        );
      })}
    </div>
  );
}

export default function Overview({ onAuthError, onNavigate }) {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Load the statistics. State is updated in the .then() callbacks, after
  // the backend has answered (the pattern React recommends for effects).
  const load = useCallback(
    () =>
      apiRequest("/api/stats").then(
        (data) => {
          setStats(data);
          setError("");
        },
        (err) => (err instanceof AuthError ? onAuthError() : setError(err.message))
      ),
    [onAuthError]
  );

  async function refresh() {
    setLoading(true);
    await load();
    setLoading(false);
  }

  useEffect(() => {
    load();
    const timer = setInterval(load, REFRESH_EVERY_MS);
    return () => clearInterval(timer);
  }, [load]);

  const totals = stats?.totals || {};
  const sources = stats?.by_decision_source || {};
  const sourceTotal = Object.values(sources).reduce((sum, count) => sum + count, 0);

  return (
    <>
      <header className="page-header">
        <div>
          <h1>Overview</h1>
          <p>Live numbers from the backend database. Refreshes every 10 seconds.</p>
        </div>
        <button className="secondary" onClick={refresh} disabled={loading}>
          <RefreshCw size={16} className={loading ? "spin" : ""} /> Refresh
        </button>
      </header>

      <ErrorMessage message={error} />

      <section className="stats-grid">
        <StatCard title="URLs checked" value={totals.checks} note={`${totals.unique_urls ?? 0} unique URLs`} icon={Link} />
        <StatCard title="Phishing detected" value={totals.phishing} note="Warnings shown" icon={ShieldAlert} tone="danger" />
        <StatCard title="Legitimate" value={totals.legitimate} note="Opened normally" icon={ShieldCheck} tone="safe" />
        <StatCard
          title="Extension"
          value={stats?.by_client?.extension ?? 0}
          note={`Last check: ${timeAgo(stats?.extension?.last_check_at)}`}
          icon={Puzzle}
        />
      </section>

      <section className="two-columns">
        <div className="panel">
          <h2>Last 7 days (UTC dates)</h2>
          {stats && <DailyChart days={stats.daily} />}
          <div className="legend">
            <span><i className="legit" /> Legitimate</span>
            <span><i className="phishing" /> Phishing</span>
          </div>
        </div>

        <div className="panel">
          <h2>How decisions were made</h2>
          {sourceTotal === 0 ? (
            <EmptyState>No checks yet. Browse with the extension or use Check URL.</EmptyState>
          ) : (
            Object.entries(SOURCE_LABELS).map(([source, label]) => {
              const count = sources[source] || 0;
              return (
                <div className="share-row" key={source}>
                  <span>{label}</span>
                  <div className="share-track">
                    <div className={`share-fill ${source}`} style={{ width: `${(count / sourceTotal) * 100}%` }} />
                  </div>
                  <strong>{count}</strong>
                </div>
              );
            })
          )}

          <h2 className="spaced">Most flagged hosts</h2>
          {stats?.top_phishing_hosts?.length ? (
            <ul className="simple-list">
              {stats.top_phishing_hosts.map((host) => (
                <li key={host.hostname}>
                  <Globe size={14} /> <span className="mono">{host.hostname}</span>
                  <strong>{host.count}</strong>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState>No phishing detected yet.</EmptyState>
          )}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Recent activity</h2>
          <button className="link-button" onClick={() => onNavigate("History")}>
            View full history
          </button>
        </div>
        {stats?.recent_activity?.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>URL</th>
                  <th>Verdict</th>
                  <th>Phishing prob.</th>
                  <th>Decided by</th>
                  <th>From</th>
                  <th>When</th>
                </tr>
              </thead>
              <tbody>
                {stats.recent_activity.map((item) => (
                  <tr key={item.id}>
                    <td className="url-cell" title={item.url}>{item.url}</td>
                    <td><VerdictBadge verdict={item.verdict} /></td>
                    <td>{formatPercent(item.phishing_probability)}</td>
                    <td><SourceBadge source={item.decision_source} /></td>
                    <td>{item.client}</td>
                    <td>{timeAgo(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState>No URLs have been checked yet.</EmptyState>
        )}
      </section>

      {stats && (
        <section className="panel status-row">
          <span><i className="dot online" /> API running</span>
          <span><i className={`dot ${stats.model.loaded ? "online" : "offline"}`} /> Model {stats.model.version || "not loaded"}</span>
          <span>Warning threshold {formatPercent(stats.model.threshold)}</span>
          <span>Allowlist {totals.allowlist_entries} · Blocklist {totals.blocklist_entries}</span>
          <span>Cache hit rate {formatPercent(stats.cache.hit_rate)}</span>
        </section>
      )}
    </>
  );
}
