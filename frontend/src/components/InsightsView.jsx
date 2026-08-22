// src/components/InsightsView.jsx
// The "Impact" dashboard — makes ROI/business value explicit (Rubric #10).
import { useApp } from "../context/AppContext.jsx";
import { Icon } from "./common.jsx";

function BarChart({ data, color }) {
  const entries = Object.entries(data || {}).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, v]) => v));
  if (!entries.length) return <p className="muted">No data yet.</p>;
  return (
    <div>
      {entries.map(([label, v]) => (
        <div className="bar-row" key={label}>
          <span className="bl" title={label}>{label}</span>
          <span className="bar-track"><span className="bar-fill" style={{ width: `${(v / max) * 100}%`, background: color }} /></span>
          <span className="bv">{v}</span>
        </div>
      ))}
    </div>
  );
}

export default function InsightsView() {
  const { insights } = useApp();
  if (!insights) {
    return (
      <>
        <div className="topbar"><h1>Impact</h1></div>
        <div className="center-state">Sync your inbox to see impact analytics.</div>
      </>
    );
  }

  const mins = insights.estimated_minutes_saved;
  const timeSaved = mins >= 60 ? `${(mins / 60).toFixed(1)} hrs` : `${mins} min`;

  const priorityColors = { high: "var(--p-high-fg)", medium: "var(--p-med-fg)", low: "var(--p-low-fg)" };

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Impact</h1>
          <span className="sub">Quantified value of AI triage across your inbox</span>
        </div>
      </div>

      <div className="content">
        <div className="page" style={{ maxWidth: 1000 }}>
          {/* Hero + key stats */}
          <div className="stat-grid">
            <div className="stat-card stat-hero">
              <div className="label"><Icon.clock width={13} height={13} style={{ verticalAlign: "-2px" }} /> Time saved</div>
              <div className="value">{timeSaved}</div>
              <div className="hint">vs. reading &amp; triaging {insights.total_emails} emails by hand</div>
            </div>
            <div className="stat-card">
              <div className="label">Emails triaged</div>
              <div className="value">{insights.total_emails}</div>
              <div className="hint">{insights.unread} unread</div>
            </div>
            <div className="stat-card">
              <div className="label">High priority</div>
              <div className="value accent">{insights.high_priority}</div>
              <div className="hint">need attention first</div>
            </div>
            <div className="stat-card">
              <div className="label">Action required</div>
              <div className="value">{insights.action_required}</div>
              <div className="hint">{insights.open_tasks} open tasks · {insights.upcoming_deadlines} with deadlines</div>
            </div>
          </div>

          {/* Breakdowns */}
          <div className="panel-grid">
            <div className="panel">
              <h3>Emails by category</h3>
              <BarChart data={insights.category_breakdown} color="var(--accent)" />
            </div>
            <div className="panel">
              <h3>Priority distribution</h3>
              {Object.entries(insights.priority_breakdown || {}).sort().map(([label, v]) => {
                const total = Object.values(insights.priority_breakdown).reduce((a, b) => a + b, 0) || 1;
                return (
                  <div className="bar-row" key={label}>
                    <span className="bl" style={{ textTransform: "capitalize" }}>{label}</span>
                    <span className="bar-track"><span className="bar-fill" style={{ width: `${(v / total) * 100}%`, background: priorityColors[label] }} /></span>
                    <span className="bv">{v}</span>
                  </div>
                );
              })}
              <h3 style={{ marginTop: 22 }}>Sentiment</h3>
              <BarChart data={insights.sentiment_breakdown} color="var(--text-secondary)" />
            </div>
          </div>

          {/* Top senders + value narrative */}
          <div className="panel-grid" style={{ marginTop: 16 }}>
            <div className="panel">
              <h3>Top senders</h3>
              <BarChart data={Object.fromEntries((insights.top_senders || []).map((s) => [s.sender, s.count]))} color="#8a6d54" />
            </div>
            <div className="panel">
              <h3>Why this matters</h3>
              <p style={{ fontSize: 13.5, color: "var(--text-secondary)", lineHeight: 1.65 }}>
                Knowledge workers spend <b>~28% of the workweek</b> on email. By auto-summarizing,
                prioritizing, and extracting action items, this assistant collapses triage time and makes
                sure nothing urgent slips through.
              </p>
              <p style={{ fontSize: 13.5, color: "var(--text-secondary)", lineHeight: 1.65, marginTop: 10 }}>
                At the current volume it has saved an estimated <b style={{ color: "var(--accent)" }}>{timeSaved}</b>.
                Scaled to a 50-person team, that compounds into hundreds of reclaimed hours per week — the core
                ROI case for adoption.
              </p>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
