// src/components/TasksView.jsx — the aggregated to-do list mined from the inbox.
import { useApp } from "../context/AppContext.jsx";
import { Icon } from "./common.jsx";

export default function TasksView() {
  const { tasks, toggleTask, setSelectedId, setView } = useApp();
  const open = tasks.filter((t) => t.status === "open");
  const done = tasks.filter((t) => t.status === "done");

  const goToEmail = (id) => { setSelectedId(id); setView("inbox"); };

  const Row = (t) => (
    <div className="task-row" key={t.id}>
      <button className={`task-check ${t.status === "done" ? "done" : ""}`} onClick={() => toggleTask(t.id)}>
        {t.status === "done" && <Icon.check width={13} height={13} />}
      </button>
      <div className="task-body" style={{ flex: 1 }}>
        <div className={`t-title ${t.status === "done" ? "done" : ""}`}>{t.title}</div>
        <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 5, flexWrap: "wrap" }}>
          {t.due_date && <span className="task-due"><Icon.clock width={12} height={12} /> {t.due_date}</span>}
          <button className="task-email-link" onClick={() => goToEmail(t.email_id)}>
            ↪ {t.email_subject || "view email"} · {t.email_sender}
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Tasks &amp; Deadlines</h1>
          <span className="sub">{open.length} open · auto-extracted from your inbox</span>
        </div>
      </div>
      <div className="content">
        <div className="page">
          {tasks.length === 0 ? (
            <div className="center-state">
              <div>
                <Icon.check width={34} height={34} />
                <p style={{ marginTop: 12, fontWeight: 600 }}>No tasks yet</p>
                <p className="muted mt-8">Sync your inbox — the AI pulls out every action item and deadline for you.</p>
              </div>
            </div>
          ) : (
            <>
              <div className="task-list-card">{open.length ? open.map(Row) : <div style={{ padding: 20 }} className="muted">🎉 All caught up — no open tasks.</div>}</div>
              {done.length > 0 && (
                <>
                  <h3 style={{ margin: "24px 0 12px", fontSize: 15, color: "var(--text-secondary)" }}>Completed ({done.length})</h3>
                  <div className="task-list-card" style={{ opacity: 0.7 }}>{done.map(Row)}</div>
                </>
              )}
            </>
          )}
        </div>
      </div>
    </>
  );
}
