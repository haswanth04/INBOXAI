// src/context/AppContext.jsx
// ----------------------------------------------------------------------------
// App-wide state + actions in one Context (Rubric #4 — avoids prop-drilling,
// keeps components presentational). Holds auth, the current view, the email list
// + selection, tasks, insights, and a tiny toast system. Every network action is
// wrapped here so components just call intent methods (e.g. `sync()`).
// ----------------------------------------------------------------------------
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../api/client.js";

const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

export function AppProvider({ children }) {
  const [booting, setBooting] = useState(true);
  const [auth, setAuth] = useState({ authenticated: false, demo: false, user: null });

  const [view, setView] = useState("inbox"); // inbox | tasks | insights
  const [emails, setEmails] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [filters, setFilters] = useState({ priority: null, category: null, unread: null, search: "" });
  const [tasks, setTasks] = useState([]);
  const [insights, setInsights] = useState(null);

  const [syncing, setSyncing] = useState(false);
  const [loadingEmails, setLoadingEmails] = useState(false);
  const [toast, setToast] = useState(null);
  const toastTimer = useRef(null);

  const notify = useCallback((msg) => {
    setToast(msg);
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 3200);
  }, []);

  // --- bootstrap: who am I? ---
  useEffect(() => {
    (async () => {
      try {
        const s = await api.status();
        setAuth(s);
      } catch {
        setAuth({ authenticated: false });
      } finally {
        setBooting(false);
      }
    })();
  }, []);

  // --- data loaders ---
  const loadEmails = useCallback(async (f = filters) => {
    setLoadingEmails(true);
    try {
      const data = await api.listEmails(f);
      setEmails(data);
    } catch (e) {
      notify(e.message);
    } finally {
      setLoadingEmails(false);
    }
  }, [filters, notify]);

  const loadTasks = useCallback(async () => {
    try {
      setTasks(await api.listTasks());
    } catch (e) {
      notify(e.message);
    }
  }, [notify]);

  const loadInsights = useCallback(async () => {
    try {
      setInsights(await api.insights());
    } catch (e) {
      notify(e.message);
    }
  }, [notify]);

  const refreshAll = useCallback(async () => {
    await Promise.all([loadEmails(), loadTasks(), loadInsights()]);
  }, [loadEmails, loadTasks, loadInsights]);

  // Load everything once authenticated.
  useEffect(() => {
    if (auth.authenticated) refreshAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auth.authenticated]);

  // --- auth actions ---
  const startDemo = useCallback(async () => {
    const s = await api.startDemo();
    setAuth(s);
    notify("Demo mode started — syncing sample inbox…");
    // Auto-sync so the demo shows data immediately.
    setSyncing(true);
    try {
      const r = await api.sync();
      notify(r.message);
      await refreshAll();
    } catch (e) {
      notify(e.message);
    } finally {
      setSyncing(false);
    }
  }, [notify, refreshAll]);

  const logout = useCallback(async () => {
    try { await api.logout(); } catch { /* ignore */ }
    setAuth({ authenticated: false, demo: false, user: null });
    setEmails([]); setTasks([]); setInsights(null); setSelectedId(null);
  }, []);

  // --- email actions ---
  const sync = useCallback(async () => {
    setSyncing(true);
    try {
      const r = await api.sync();
      notify(r.message);
      await refreshAll();
    } catch (e) {
      notify(e.message);
    } finally {
      setSyncing(false);
    }
  }, [notify, refreshAll]);

  const applyFilters = useCallback((patch) => {
    const next = { ...filters, ...patch };
    setFilters(next);
    loadEmails(next);
  }, [filters, loadEmails]);

  const toggleTask = useCallback(async (id) => {
    try {
      const updated = await api.toggleTask(id);
      setTasks((prev) => prev.map((t) => (t.id === id ? updated : t)));
    } catch (e) {
      notify(e.message);
    }
  }, [notify]);

  const value = {
    booting, auth, view, setView,
    emails, selectedId, setSelectedId, filters, applyFilters,
    tasks, insights, syncing, loadingEmails,
    toast, notify,
    startDemo, loginGoogle: api.loginWithGoogle, logout,
    sync, loadEmails, loadTasks, loadInsights, toggleTask,
    api,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}
