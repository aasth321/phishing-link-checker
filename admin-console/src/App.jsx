
import { useState, useEffect, useCallback } from "react";
import {
  LayoutDashboard,
  Link,
  ShieldAlert,
  ShieldCheck,
  Shield,
  Settings as SettingsIcon,
  RefreshCw,
  Activity,
  Trash2,
  Plus,
  Wifi,
  WifiOff,
  Clock,
  CheckCircle,
  XCircle,
} from "lucide-react";
import "./App.css";

const API = "http://127.0.0.1:8000";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "URL History", icon: Link },
  { name: "Threats", icon: ShieldAlert },
  { name: "Allowlist", icon: ShieldCheck },
  { name: "Blocklist", icon: Shield },
  { name: "Settings", icon: SettingsIcon },
];

function StatCard({ title, value, icon: Icon, description }) {
  return (
    <div className="stat-card">
      <div className="stat-card-header">
        <span>{title}</span>
        <Icon size={21} />
      </div>
      <h2>{value ?? 0}</h2>
      <p>{description}</p>
    </div>
  );
}

function App() {
  const [activePage, setActivePage] = useState("Overview");

  const [dashboardData, setDashboardData] = useState(null);
  const [apiError, setApiError] = useState("");

  const [listEntries, setListEntries] = useState([]);
  const [listLoading, setListLoading] = useState(false);
  const [listError, setListError] = useState("");

  const [urlInput, setUrlInput] = useState("");
  const [reasonInput, setReasonInput] = useState("");
  const [saving, setSaving] = useState(false);

  const [historyData, setHistoryData] = useState([]);
  const [historyError, setHistoryError] = useState("");
  const [historyLoading, setHistoryLoading] = useState(false);

  const [connectionStatus, setConnectionStatus] = useState("checking");
  const [lastConnectedAt, setLastConnectedAt] = useState(null);
  const [testingConnection, setTestingConnection] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [lastRefreshAt, setLastRefreshAt] = useState(null);

  const loadDashboard = useCallback(async () => {
    try {
      const response = await fetch(`${API}/api/admin/overview`);

      if (!response.ok) {
        throw new Error("Could not load dashboard data.");
      }

      const data = await response.json();
      setDashboardData(data);
      setApiError("");
      setLastRefreshAt(new Date());
      return true;
    } catch (error) {
      setApiError(error.message);
      return false;
    }
  }, []);

  const loadList = useCallback(async (type) => {
    setListLoading(true);
    setListError("");

    try {
      const response = await fetch(
        `${API}/api/v2/lists?list_type=${type}`
      );

      if (!response.ok) {
        throw new Error("Could not load list entries.");
      }

      const data = await response.json();
      setListEntries(Array.isArray(data) ? data : []);
    } catch (error) {
      setListError(error.message);
    } finally {
      setListLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const response = await fetch(
        `${API}/api/admin/history?limit=100`
      );

      if (!response.ok) {
        throw new Error("Could not load URL history.");
      }

      const data = await response.json();
      setHistoryData(Array.isArray(data) ? data : []);
    } catch (error) {
      setHistoryError(error.message);
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const testConnection = useCallback(async () => {
    setTestingConnection(true);
    setConnectionStatus("checking");

    try {
      const response = await fetch(`${API}/health`);

      if (!response.ok) {
        throw new Error("Backend health check failed.");
      }

      const data = await response.json();

      if (data.status !== "healthy") {
        throw new Error("Backend is not reporting healthy status.");
      }

      setConnectionStatus("connected");
      setLastConnectedAt(new Date());
      return true;
    } catch (error) {
      setConnectionStatus("disconnected");
      return false;
    } finally {
      setTestingConnection(false);
    }
  }, []);

  const refreshAll = useCallback(async () => {
    setRefreshing(true);

    try {
      await Promise.all([loadDashboard(), testConnection()]);

      if (activePage === "URL History" || activePage === "Threats") {
        await loadHistory();
      }

      if (activePage === "Allowlist") {
        await loadList("allow");
      }

      if (activePage === "Blocklist") {
        await loadList("block");
      }
    } finally {
      setRefreshing(false);
    }
  }, [
    activePage,
    loadDashboard,
    loadHistory,
    loadList,
    testConnection,
  ]);

  const addListEntry = async (type) => {
    if (!urlInput.trim()) {
      setListError("Please enter a URL.");
      return;
    }

    setSaving(true);
    setListError("");

    try {
      const response = await fetch(`${API}/api/v2/lists`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          url: urlInput.trim(),
          list_type: type,
          reason: reasonInput.trim() || null,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(
          errorData.detail || "Could not save URL."
        );
      }

      setUrlInput("");
      setReasonInput("");

      await loadList(type);
      await loadDashboard();
    } catch (error) {
      setListError(error.message);
    } finally {
      setSaving(false);
    }
  };

  const deleteListEntry = async (id, type) => {
    if (!window.confirm("Are you sure you want to delete this entry?")) {
      return;
    }

    try {
      const response = await fetch(`${API}/api/v2/lists/${id}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        throw new Error("Could not delete entry.");
      }

      await loadList(type);
      await loadDashboard();
    } catch (error) {
      setListError(error.message);
    }
  };

  useEffect(() => {
    loadDashboard();
    testConnection();

    const interval = setInterval(() => {
      loadDashboard();
    }, 10000);

    return () => clearInterval(interval);
  }, [loadDashboard, testConnection]);

  useEffect(() => {
    if (activePage === "Allowlist") {
      loadList("allow");
    } else if (activePage === "Blocklist") {
      loadList("block");
    } else if (
      activePage === "URL History" ||
      activePage === "Threats"
    ) {
      loadHistory();
    }
  }, [activePage, loadList, loadHistory]);

  const statistics = dashboardData?.statistics || {};
  const recentActivity = dashboardData?.recent_activity || [];
  const systemStatus = dashboardData?.system_status || {};

  const isListPage =
    activePage === "Allowlist" || activePage === "Blocklist";

  const listType =
    activePage === "Allowlist" ? "allow" : "block";

  const formatDate = (date) => {
    if (!date) return "Not available";
    return new Date(date).toLocaleString();
  };

  const renderHistoryTable = (items) => {
    if (historyLoading) {
      return <p>Loading records...</p>;
    }

    if (historyError) {
      return <p className="error-message">{historyError}</p>;
    }

    if (!items.length) {
      return <p>No records available yet.</p>;
    }

    return (
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>URL</th>
              <th>Verdict</th>
              <th>Confidence</th>
              <th>Model</th>
              <th>Date</th>
            </tr>
          </thead>

          <tbody>
            {items.map((item, index) => (
              <tr key={item.id || `${item.url}-${index}`}>
                <td className="url-cell">{item.url}</td>

                <td>
                  <span
                    className={`verdict ${
                      item.verdict === "phishing" ? "danger" : "safe"
                    }`}
                  >
                    {item.verdict}
                  </span>
                </td>

                <td>
                  {typeof item.confidence === "number"
                    ? `${(item.confidence * 100).toFixed(2)}%`
                    : "N/A"}
                </td>

                <td>{item.model_version || "N/A"}</td>

                <td>
                  {item.created_at
                    ? new Date(item.created_at).toLocaleString()
                    : "N/A"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={25} />
          </div>
          <div>
            <h2>PhishGuard</h2>
            <span>Admin Console</span>
          </div>
        </div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => setActivePage(item.name)}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <Activity size={17} />
          <span>Phishing Detection System</span>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <h1>{activePage}</h1>
            <p>Monitor and manage your phishing detection service.</p>
          </div>

          <button
            className="refresh-button"
            onClick={refreshAll}
            disabled={refreshing}
            title="Refresh dashboard"
          >
            <RefreshCw
              size={17}
              className={refreshing ? "spin" : ""}
            />
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </header>

        {apiError && (
          <div className="error-message">
            {apiError}
          </div>
        )}

        {activePage === "Overview" && (
          <>
            <section className="stats-grid">
              <StatCard
                title="Total URLs Checked"
                value={statistics.total_checks}
                icon={Link}
                description="Total URL checks"
              />

              <StatCard
                title="Phishing Detected"
                value={statistics.phishing_detected}
                icon={ShieldAlert}
                description="Suspicious URLs detected"
              />

              <StatCard
                title="Legitimate URLs"
                value={statistics.legitimate_urls}
                icon={ShieldCheck}
                description="URLs classified as legitimate"
              />

              <StatCard
                title="Blocklist Entries"
                value={statistics.blocklist_entries}
                icon={Shield}
                description="Blocked URL entries"
              />
            </section>

            <section className="content-panel">
              <div className="panel-header">
                <h2>Recent URL Activity</h2>
              </div>

              {recentActivity.length === 0 ? (
                <p>No recent activity available.</p>
              ) : (
                <div className="table-container">
                  <table>
                    <thead>
                      <tr>
                        <th>URL</th>
                        <th>Verdict</th>
                        <th>Confidence</th>
                        <th>Model</th>
                      </tr>
                    </thead>

                    <tbody>
                      {recentActivity.map((item, index) => (
                        <tr key={item.id || `${item.url}-${index}`}>
                          <td className="url-cell">{item.url}</td>
                          <td>
                            <span
                              className={`verdict ${
                                item.verdict === "phishing"
                                  ? "danger"
                                  : "safe"
                              }`}
                            >
                              {item.verdict}
                            </span>
                          </td>
                          <td>
                            {typeof item.confidence === "number"
                              ? `${(item.confidence * 100).toFixed(2)}%`
                              : "N/A"}
                          </td>
                          <td>{item.model_version || "N/A"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <section className="content-panel">
              <h2>System Status</h2>

              <p>
                API: {systemStatus.api || "Unknown"}
              </p>
              <p>
                Database: {systemStatus.database || "Unknown"}
              </p>
              <p>
                Day 2 Model:{" "}
                {systemStatus.day2_model_loaded
                  ? "Loaded"
                  : "Not loaded"}
              </p>
            </section>
          </>
        )}

        {activePage === "URL History" && (
          <section className="content-panel">
            <h2>URL History</h2>
            <p>Previously checked URLs and their results.</p>
            {renderHistoryTable(historyData)}
          </section>
        )}

        {activePage === "Threats" && (
          <section className="content-panel">
            <h2>Detected Threats</h2>
            <p>URLs classified as phishing.</p>

            {renderHistoryTable(
              historyData.filter(
                (item) => item.verdict === "phishing"
              )
            )}
          </section>
        )}

        {isListPage && (
          <section className="content-panel">
            <h2>{activePage}</h2>

            <p>
              Manage URLs in your{" "}
              {listType === "allow" ? "allowlist" : "blocklist"}.
            </p>

            <form
              className="list-form"
              onSubmit={(event) => {
                event.preventDefault();
                addListEntry(listType);
              }}
            >
              <input
                type="url"
                placeholder="Enter URL (https://example.com)"
                value={urlInput}
                onChange={(event) => setUrlInput(event.target.value)}
                required
              />

              <input
                type="text"
                placeholder="Reason (optional)"
                value={reasonInput}
                onChange={(event) =>
                  setReasonInput(event.target.value)
                }
              />

              <button type="submit" disabled={saving}>
                <Plus size={17} />
                {saving ? "Saving..." : "Add URL"}
              </button>
            </form>

            {listError && (
              <p className="error-message">{listError}</p>
            )}

            {listLoading ? (
              <p>Loading entries...</p>
            ) : listEntries.length === 0 ? (
              <p>No entries found.</p>
            ) : (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>URL</th>
                      <th>Reason</th>
                      <th>Created</th>
                      <th>Action</th>
                    </tr>
                  </thead>

                  <tbody>
                    {listEntries.map((item) => (
                      <tr key={item.id}>
                        <td className="url-cell">{item.url}</td>
                        <td>{item.reason || "No reason provided"}</td>
                        <td>
                          {item.created_at
                            ? new Date(
                                item.created_at
                              ).toLocaleString()
                            : "N/A"}
                        </td>
                        <td>
                          <button
                            className="delete-button"
                            onClick={() =>
                              deleteListEntry(item.id, listType)
                            }
                          >
                            <Trash2 size={16} />
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}

        {activePage === "Settings" && (
          <section className="content-panel settings-panel">
            <h2>System Settings</h2>

            <div className="setting-item">
              <div>
                <h3>Backend API</h3>
                <p>{API}</p>
              </div>
            </div>

            <div className="setting-item">
              <div>
                <h3>Automatic dashboard refresh</h3>
                <p>Every 10 seconds</p>
              </div>
            </div>

            <div className="setting-item">
              <div>
                <h3>API connection</h3>

                <div className="connection-status">
                  {connectionStatus === "connected" && (
                    <>
                      <CheckCircle size={19} color="green" />
                      <span>Connected</span>
                    </>
                  )}

                  {connectionStatus === "disconnected" && (
                    <>
                      <XCircle size={19} color="red" />
                      <span>Disconnected</span>
                    </>
                  )}

                  {connectionStatus === "checking" && (
                    <>
                      <Activity size={19} />
                      <span>Checking connection...</span>
                    </>
                  )}
                </div>
              </div>

              <button
                className="refresh-button"
                onClick={testConnection}
                disabled={testingConnection}
              >
                {testingConnection ? (
                  <>
                    <RefreshCw size={16} className="spin" />
                    Testing...
                  </>
                ) : (
                  <>
                    <Wifi size={16} />
                    Test API Connection
                  </>
                )}
              </button>
            </div>

            <div className="setting-item">
              <div>
                <h3>Last successful connection</h3>
                <p>
                  {lastConnectedAt
                    ? formatDate(lastConnectedAt)
                    : "No successful connection yet"}
                </p>
              </div>
              <Clock size={20} />
            </div>

            <div className="setting-item">
              <div>
                <h3>Last dashboard refresh</h3>
                <p>
                  {lastRefreshAt
                    ? formatDate(lastRefreshAt)
                    : "Not refreshed yet"}
                </p>
              </div>
              <RefreshCw size={20} />
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
