// src/App.jsx — top-level router between the login screen and the app shell.
import { useApp } from "./context/AppContext.jsx";
import Login from "./components/Login.jsx";
import Sidebar from "./components/Sidebar.jsx";
import Inbox from "./components/Inbox.jsx";
import TasksView from "./components/TasksView.jsx";
import InsightsView from "./components/InsightsView.jsx";
import { Spinner } from "./components/common.jsx";

export default function App() {
  const { booting, auth, view, toast } = useApp();

  if (booting) {
    return (
      <div className="center-state">
        <div className="loading-row"><Spinner dark /> Loading your assistant…</div>
      </div>
    );
  }

  if (!auth.authenticated) return <Login />;

  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main">
        {view === "inbox" && <Inbox />}
        {view === "tasks" && <TasksView />}
        {view === "insights" && <InsightsView />}
      </main>
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
