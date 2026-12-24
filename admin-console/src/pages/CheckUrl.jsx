// Check any URL from the dashboard and see the full explanation.

import { useState } from "react";
import { Search } from "lucide-react";

import { apiRequest, formatPercent } from "../api.js";
import { ErrorMessage, SourceBadge, VerdictBadge } from "../components.jsx";

const EXAMPLES = [
  "https://en.wikipedia.org/wiki/Phishing",
  "https://some-small-bakery.com/menu.html",
  "http://paypal-secure-login.verify-account.xyz/signin",
  "http://appleid.apple.com.verify-user.info/login",
];

export default function CheckUrl() {
  const [url, setUrl] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);

  async function check(target) {
    setChecking(true);
    setError("");
    setResult(null);
    try {
      // /api/check is public, so no API key is needed here.
      setResult(await apiRequest("/api/check", {
        method: "POST",
        body: { url: target, client: "dashboard" },
        apiKey: "",
      }));
    } catch (err) {
      setError(err.message);
    } finally {
      setChecking(false);
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          <h1>Check a URL</h1>
          <p>The same check the extension runs. The website itself is never opened.</p>
        </div>
      </header>

      <section className="panel">
        <form
          className="list-form"
          onSubmit={(event) => {
            event.preventDefault();
            check(url.trim());
          }}
        >
          <input
            placeholder="https://example.com/login"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            maxLength={4096}
            required
          />
          <button type="submit" disabled={checking}>
            <Search size={16} /> {checking ? "Checking..." : "Check"}
          </button>
        </form>

        <div className="examples">
          Try:
          {EXAMPLES.map((example) => (
            <button
              key={example}
              className="link-button mono"
              onClick={() => {
                setUrl(example);
                check(example);
              }}
            >
              {example}
            </button>
          ))}
        </div>

        <ErrorMessage message={error} />
      </section>

      {result && (
        <section className={`panel result ${result.verdict}`}>
          <div className="result-header">
            <VerdictBadge verdict={result.verdict} />
            <span className="mono url-cell">{result.normalized_url}</span>
          </div>

          <div className="result-facts">
            <div>
              <span className="fact-label">Decided by</span>
              <SourceBadge source={result.decision_source} />
            </div>
            <div>
              <span className="fact-label">Phishing probability</span>
              <strong>{formatPercent(result.phishing_probability)}</strong>
            </div>
            <div>
              <span className="fact-label">Warning threshold</span>
              <strong>{formatPercent(result.threshold)}</strong>
            </div>
            <div>
              <span className="fact-label">Model version</span>
              <strong className="mono small-text">{result.model_version}</strong>
            </div>
          </div>

          {typeof result.phishing_probability === "number" && (
            <div className="probability-bar" title="Phishing probability">
              <div style={{ width: `${result.phishing_probability * 100}%` }} />
              <i style={{ left: `${result.threshold * 100}%` }} />
            </div>
          )}

          <h2>Why</h2>
          <ul className="reasons">
            {result.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>

          {result.top_features.length > 0 && (
            <>
              <h2>Strongest model features</h2>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Feature</th>
                      <th>Contribution to phishing score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.top_features.map((feature) => (
                      <tr key={feature.feature}>
                        <td>{feature.description}</td>
                        <td className={feature.contribution > 0 ? "text-danger" : "text-safe"}>
                          {feature.contribution > 0 ? "+" : ""}
                          {feature.contribution.toFixed(3)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="hint">
                Positive numbers push towards phishing, negative towards legitimate. This shows
                how the model reached its answer; it is not proof that a site is safe or dangerous.
              </p>
            </>
          )}
        </section>
      )}
    </>
  );
}
