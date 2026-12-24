// Small building blocks shared by several pages.

import { SOURCE_LABELS } from "./api.js";

export function VerdictBadge({ verdict }) {
  return (
    <span className={`badge ${verdict === "phishing" ? "danger" : "safe"}`}>
      {verdict === "phishing" ? "Phishing" : "Legitimate"}
    </span>
  );
}

export function SourceBadge({ source }) {
  return <span className={`badge source ${source}`}>{SOURCE_LABELS[source] || source}</span>;
}

export function StatCard({ title, value, note, icon: Icon, tone = "" }) {
  return (
    <div className={`stat-card ${tone}`}>
      <div className="stat-card-header">
        <span>{title}</span>
        <Icon size={20} />
      </div>
      <strong>{value ?? "-"}</strong>
      {note && <p>{note}</p>}
    </div>
  );
}

export function ErrorMessage({ message }) {
  return message ? <div className="error-message">{message}</div> : null;
}

export function EmptyState({ children }) {
  return <p className="empty-state">{children}</p>;
}
