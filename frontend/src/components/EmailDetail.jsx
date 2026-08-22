// src/components/EmailDetail.jsx
// The "reading" surface: original email + all AI-derived intelligence for it.
import { useEffect, useState } from "react";
import { useApp } from "../context/AppContext.jsx";
import DraftPanel from "./DraftPanel.jsx";
import { Icon, PriorityBadge, CategoryChip, Spinner, relativeTime } from "./common.jsx";

export default function EmailDetail({ emailId }) {
  const { api, notify, loadTasks, loadInsights } = useApp();
  const [email, setEmail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [thread, setThread] = useState(null);
  const [threadLoading, setThreadLoading] = useState(false);
  const [showBody, setShowBody] = useState(false);

  useEffect(() => {
    let alive = true;
    setLoading(true); setThread(null); setShowBody(false);
    api.getEmail(emailId)
      .then((e) => { if (alive) setEmail(e); })
      .catch((err) => notify(err.message))
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [emailId]);

  const onSummarizeThread = async () => {
    setThreadLoading(true);
    try {
      setThread(await api.summarizeThread(emailId));
    } catch (e) {
      notify(e.message);
    } finally {
      setThreadLoading(false);
    }
  };

  const onToggleTask = async (taskId) => {
    try {
      const updated = await api.toggleTask(taskId);
      setEmail((prev) => ({ ...prev, tasks: prev.tasks.map((t) => (t.id === taskId ? updated : t)) }));
      loadTasks(); loadInsights();
    } catch (e) {
      notify(e.message);
    }
  };

  if (loading) return <div className="loading-row" style={{ padding: 20 }}><Spinner dark /> Loading email…</div>;
  if (!email) return null;
  const a = email.analysis || {};

  return (
    <div className="fade-in" key={emailId}>
      {/* Header */}
      <div className="detail-header">
        <h2>{email.subject || "(no subject)"}</h2>
        <div className="detail-meta">
          <strong>{email.sender}</strong>
          <span className="muted">{email.sender_email}</span>
          <span className="muted">· {relativeTime(email.received_at)}</span>
        </div>
        <div className="detail-badges">
          <PriorityBadge priority={a.priority} />
          <CategoryChip category={a.category} />
          {a.sentiment && <span className="chip">mood: {a.sentiment}</span>}
          {a.action_required && <span className="chip chip-ai">action required</span>}
          {typeof a.confidence === "number" && (
            <span className="chip" title="Model self-reported confidence">conf {Math.round(a.confidence * 100)}%</span>
          )}
          {a.is_fallback && <span className="chip chip-warn">offline analysis</span>}
        </div>
      </div>

      {/* AI summary */}
      <div className="ai-card">
        <div className="ai-card-title"><Icon.sparkle width={15} height={15} /> AI Summary</div>
        <div className="ai-summary">{a.summary || "No summary available."}</div>
        {a.priority_reason && <div className="reason">Why this priority: {a.priority_reason}</div>}
        <button className="btn btn-sm mt-16" onClick={onSummarizeThread} disabled={threadLoading}>
          {threadLoading ? <Spinner dark /> : <Icon.thread width={14} height={14} />} Summarize whole thread
        </button>
      </div>

      {/* Thread summary (on demand) */}
      {thread && (
        <div className="ai-card fade-in">
          <div className="ai-card-title"><Icon.thread width={15} height={15} /> Thread Summary · {thread.message_count} messages</div>
          <div className="ai-summary" style={{ fontSize: 14 }}>{thread.summary}</div>
          {thread.key_points?.length > 0 && (
            <div className="mt-16">
              <b style={{ fontSize: 12.5 }}>Key points</b>
              <ul style={{ margin: "6px 0 0 18px", fontSize: 13, color: "var(--text-secondary)" }}>
                {thread.key_points.map((k, i) => <li key={i} style={{ marginBottom: 3 }}>{k}</li>)}
              </ul>
            </div>
          )}
          {thread.open_questions?.length > 0 && (
            <div className="mt-16">
              <b style={{ fontSize: 12.5, color: "var(--p-med-fg)" }}>Open questions</b>
              <ul style={{ margin: "6px 0 0 18px", fontSize: 13, color: "var(--text-secondary)" }}>
                {thread.open_questions.map((k, i) => <li key={i} style={{ marginBottom: 3 }}>{k}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Tasks */}
      {email.tasks?.length > 0 && (
        <div className="ai-card">
          <div className="ai-card-title"><Icon.check width={15} height={15} /> Extracted Tasks & Deadlines</div>
          {email.tasks.map((t) => (
            <div className="task-item" key={t.id}>
              <button className={`task-check ${t.status === "done" ? "done" : ""}`} onClick={() => onToggleTask(t.id)}>
                {t.status === "done" && <Icon.check width={13} height={13} />}
              </button>
              <div className="task-body">
                <div className={`t-title ${t.status === "done" ? "done" : ""}`}>{t.title}</div>
                {t.due_date && <span className="task-due"><Icon.clock width={12} height={12} /> {t.due_date}</span>}
                {t.source_snippet && <div className="task-src">“{t.source_snippet}”</div>}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Original email body */}
      <button className="btn btn-ghost btn-sm" onClick={() => setShowBody((s) => !s)}>
        {showBody ? "▾ Hide original message" : "▸ Show original message"}
      </button>
      {showBody && <div className="email-body mt-8">{email.body || email.snippet}</div>}

      {/* Draft reply */}
      <div className="mt-16">
        <DraftPanel email={email} />
      </div>
    </div>
  );
}
