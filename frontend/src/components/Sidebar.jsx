// src/components/Sidebar.jsx — navigation, sync action, user chip.
import { useApp } from "../context/AppContext.jsx";
import { Icon, Spinner, Avatar } from "./common.jsx";

export default function Sidebar() {
  const { view, setView, sync, syncing, auth, logout, emails, tasks } = useApp();
  const openTasks = tasks.filter((t) => t.status === "open").length;

  const NavItem = ({ id, icon, label, count }) => (
    <button className={`nav-item ${view === id ? "active" : ""}`} onClick={() => setView(id)}>
      <span className="ico">{icon}</span>
      <span>{label}</span>
      {count > 0 && <span className="count">{count}</span>}
    </button>
  );

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">✦</div>
        <div className="brand-text">
          <b>Inbox Assistant</b>
          <span>AI email triage</span>
        </div>
      </div>

      <nav className="nav">
        <NavItem id="inbox" icon={<Icon.inbox />} label="Inbox" count={emails.length} />
        <NavItem id="tasks" icon={<Icon.check />} label="Tasks" count={openTasks} />
        <NavItem id="insights" icon={<Icon.chart />} label="Impact" />
      </nav>

      <div className="sidebar-spacer" />

      <button className="sync-btn" onClick={sync} disabled={syncing}>
        {syncing ? <Spinner /> : <Icon.refresh width={16} height={16} />}
        <span>{syncing ? "Analyzing…" : "Sync & Analyze"}</span>
      </button>

      {auth.demo && <div className="demo-flag">◆ Demo Mode — sample data</div>}

      <div className="user-chip">
        <Avatar user={auth.user} />
        <div className="who">
          <b>{auth.user?.name || "You"}</b>
          <span>{auth.user?.email}</span>
        </div>
        <button className="logout-btn" onClick={logout} title="Sign out"><Icon.logout width={15} height={15} /></button>
      </div>
    </aside>
  );
}
