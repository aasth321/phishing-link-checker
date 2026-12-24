// URL history with search, filters and paging. Also used for the Threats page.

import { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";

import { AuthError, apiRequest, formatDate, formatPercent } from "../api.js";
import { EmptyState, ErrorMessage, SourceBadge, VerdictBadge } from "../components.jsx";

const PAGE_SIZE = 25;

export default function HistoryPage({ title, fixedVerdict, onAuthError }) {
  const [filters, setFilters] = useState({
    search: "",
    verdict: fixedVerdict || "",
    decision_source: "",
    client: "",
  });
  const [searchText, setSearchText] = useState("");
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState({ items: [], total: 0 });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    const params = new URLSearchParams({ limit: PAGE_SIZE, offset });
    Object.entries(filters).forEach(([name, value]) => value && params.set(name, value));

    return apiRequest(`/api/history?${params}`)
      .then(
        (result) => {
          setData(result);
          setError("");
        },
        (err) => (err instanceof AuthError ? onAuthError() : setError(err.message))
      )
      .finally(() => setLoading(false));
  }, [filters, offset, onAuthError]);

  useEffect(() => {
    load();
  }, [load]);

  function changeFilter(name, value) {
    setLoading(true);
    setOffset(0);
    setFilters((current) => ({ ...current, [name]: value }));
  }

  const lastItem = Math.min(offset + PAGE_SIZE, data.total);

  return (
    <>
      <header className="page-header">
        <div>
          <h1>{title}</h1>
          <p>
            {fixedVerdict
              ? "URLs that were classified as phishing."
              : "Every URL checked by the extension, the dashboard or the API."}
          </p>
        </div>
      </header>

      <section className="panel">
        <form
          className="filters"
          onSubmit={(event) => {
            event.preventDefault();
            changeFilter("search", searchText.trim());
          }}
        >
          <div className="search-box">
            <Search size={16} />
            <input
              placeholder="Search URLs (press Enter)"
              value={searchText}
              onChange={(event) => setSearchText(event.target.value)}
            />
          </div>

          {!fixedVerdict && (
            <select value={filters.verdict} onChange={(e) => changeFilter("verdict", e.target.value)}>
              <option value="">All verdicts</option>
              <option value="phishing">Phishing</option>
              <option value="legitimate">Legitimate</option>
            </select>
          )}

          <select
            value={filters.decision_source}
            onChange={(e) => changeFilter("decision_source", e.target.value)}
          >
            <option value="">Any decision source</option>
            <option value="model">ML model</option>
            <option value="popular_domain">Popular domain</option>
            <option value="allow_list">Allowlist</option>
            <option value="block_list">Blocklist</option>
          </select>

          <select value={filters.client} onChange={(e) => changeFilter("client", e.target.value)}>
            <option value="">Any client</option>
            <option value="extension">Extension</option>
            <option value="dashboard">Dashboard</option>
            <option value="api">API</option>
          </select>
        </form>

        <ErrorMessage message={error} />

        {loading && !data.items.length ? (
          <EmptyState>Loading...</EmptyState>
        ) : data.items.length === 0 ? (
          <EmptyState>No matching records.</EmptyState>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>URL</th>
                  <th>Verdict</th>
                  <th>Phishing prob.</th>
                  <th>Decided by</th>
                  <th>From</th>
                  <th>Model</th>
                  <th>Checked at</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr key={item.id}>
                    <td className="url-cell" title={item.url}>{item.url}</td>
                    <td><VerdictBadge verdict={item.verdict} /></td>
                    <td>{formatPercent(item.phishing_probability)}</td>
                    <td><SourceBadge source={item.decision_source} /></td>
                    <td>{item.client}</td>
                    <td className="muted">{item.model_version}</td>
                    <td>{formatDate(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="pager">
          <span>
            {data.total ? `${offset + 1}-${lastItem} of ${data.total}` : "0 records"}
          </span>
          <button
            className="secondary"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
          >
            <ChevronLeft size={16} /> Previous
          </button>
          <button
            className="secondary"
            disabled={lastItem >= data.total}
            onClick={() => setOffset(offset + PAGE_SIZE)}
          >
            Next <ChevronRight size={16} />
          </button>
        </div>
      </section>
    </>
  );
}
