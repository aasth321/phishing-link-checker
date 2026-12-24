// Main layout: login screen, sidebar navigation and the selected page.

import { useState } from "react";
import {
  History,
  LayoutDashboard,
  LogOut,
  Search,
  Server,
  ShieldAlert,
  ShieldCheck,
  ShieldX,
} from "lucide-react";

import { AuthError, apiRequest, clearApiKey, getApiKey, saveApiKey } from "./api.js";
import CheckUrl from "./pages/CheckUrl.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import Lists from "./pages/Lists.jsx";
import Overview from "./pages/Overview.jsx";
import SystemPage from "./pages/SystemPage.jsx";
import "./App.css";

const PAGES = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Check URL", icon: Search },
  { name: "History", icon: History },
  { name: "Threats", icon: ShieldAlert },
  { name: "Allowlist", icon: ShieldCheck },
  { name: "Blocklist", icon: ShieldX },
  { name: "System", icon: Server },
];

function Login({ onLogin }) {
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      // Ask the backend whether this key is correct before saving it.
      await apiRequest("/api/auth/verify", { apiKey: key.trim() });
      saveApiKey(key.trim());
      onLogin();
    } catch (err) {
      setError(err instanceof AuthError ? "That API key is not correct." : err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-screen">
      <form className="login-card" onSubmit={submit}>
        <div className="brand-icon large">
          <ShieldCheck size={30} />
        </div>
        <h1>Phishing Link Protector</h1>
        <p>Admin dashboard. Enter the <code>ADMIN_API_KEY</code> from the backend&apos;s <code>.env</code> file.</p>
        <input
          type="password"
          placeholder="Admin API key"
          value={key}
          onChange={(event) => setKey(event.target.value)}
          autoFocus
          required
        />
        <button type="submit" disabled={busy}>
          {busy ? "Checking..." : "Log in"}
        </button>
        {error && <div className="error-message">{error}</div>}
      </form>
    </div>
  );
}

export default function App() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getApiKey()));
  const [page, setPage] = useState("Overview");

  function logout() {
    clearApiKey();
    setLoggedIn(false);
  }

  if (!loggedIn) return <Login onLogin={() => setLoggedIn(true)} />;

  // Every page receives onAuthError so an expired/wrong key returns to login.
  const shared = { onAuthError: logout };

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={22} />
          </div>
          <div>
            <h2>Phishing Link</h2>
            <span>PROTECTOR ADMIN</span>
          </div>
        </div>

        <nav>
          {PAGES.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${page === name ? "active" : ""}`}
              onClick={() => setPage(name)}
            >
              <Icon size={18} />
              {name}
            </button>
          ))}
        </nav>

        <button className="nav-item logout" onClick={logout}>
          <LogOut size={18} />
          Log out
        </button>
      </aside>

      <main className="content">
        {page === "Overview" && <Overview {...shared} onNavigate={setPage} />}
        {page === "Check URL" && <CheckUrl />}
        {page === "History" && <HistoryPage key="all" title="URL history" {...shared} />}
        {page === "Threats" && (
          <HistoryPage key="threats" title="Detected threats" fixedVerdict="phishing" {...shared} />
        )}
        {page === "Allowlist" && <Lists key="allow" listType="allow" {...shared} />}
        {page === "Blocklist" && <Lists key="block" listType="block" {...shared} />}
        {page === "System" && <SystemPage {...shared} onLogout={logout} />}
      </main>
    </div>
  );
}
