// src/components/EmailCard.jsx — one row in the triaged list.
import { PriorityBadge, CategoryChip, relativeTime } from "./common.jsx";

export default function EmailCard({ email, selected, onClick }) {
  const a = email.analysis;
  const taskCount = email.tasks?.length || 0;

  return (
    <div className={`email-card ${selected ? "selected" : ""}`} onClick={onClick}>
      <div className="ec-top">
        {email.is_unread && <span className="ec-unread-dot" title="Unread" />}
        <span className="ec-sender">{email.sender || email.sender_email || "Unknown"}</span>
        <span className="ec-time">{relativeTime(email.received_at)}</span>
      </div>
      <div className="ec-subject">{email.subject || "(no subject)"}</div>
      <div className="ec-summary">{a?.summary || email.snippet}</div>
      <div className="ec-meta">
        {a?.priority && <PriorityBadge priority={a.priority} />}
        {a?.category && <CategoryChip category={a.category} />}
        {taskCount > 0 && <span className="chip chip-ai">✅ {taskCount} task{taskCount > 1 ? "s" : ""}</span>}
        {a?.is_fallback && <span className="chip chip-warn" title="LLM unavailable — heuristic analysis">offline analysis</span>}
      </div>
    </div>
  );
}
