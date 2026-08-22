// src/components/Inbox.jsx — master (list) + detail layout with filters/search.
import { useEffect, useState } from "react";
import { useApp } from "../context/AppContext.jsx";
import EmailCard from "./EmailCard.jsx";
import EmailDetail from "./EmailDetail.jsx";
import { Icon, Spinner } from "./common.jsx";

const PRIORITIES = [
  { id: null, label: "All" },
  { id: "high", label: "High" },
  { id: "medium", label: "Medium" },
  { id: "low", label: "Low" },
];

export default function Inbox() {
  const { emails, loadingEmails, filters, applyFilters, selectedId, setSelectedId, sync, syncing } = useApp();
  const [searchInput, setSearchInput] = useState(filters.search || "");

  // Debounced search.
  useEffect(() => {
    const t = setTimeout(() => {
      if (searchInput !== filters.search) applyFilters({ search: searchInput });
    }, 350);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchInput]);

  const empty = !loadingEmails && emails.length === 0;

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Inbox</h1>
          <span className="sub">Sorted by AI priority · most urgent first</span>
        </div>
      </div>

      <div className="content">
        <div className={`inbox ${selectedId ? "" : "show-list"}`}>
          {/* ---- List pane ---- */}
          <div className="list-pane">
            <div className="list-toolbar">
              <input
                className="search-box"
                placeholder="Search sender, subject, summary…"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
              />
              <div className="filter-row">
                {PRIORITIES.map((p) => (
                  <button
                    key={p.label}
                    className={`filter-pill ${filters.priority === p.id ? "active" : ""}`}
                    onClick={() => applyFilters({ priority: p.id })}
                  >
                    {p.label}
                  </button>
                ))}
                <button
                  className={`filter-pill ${filters.unread ? "active" : ""}`}
                  onClick={() => applyFilters({ unread: filters.unread ? null : true })}
                >
                  Unread
                </button>
              </div>
            </div>

            {loadingEmails && (
              <div style={{ padding: 16 }}>
                {[0, 1, 2, 3].map((i) => (
                  <div key={i} className="skeleton" style={{ height: 64, marginBottom: 10 }} />
                ))}
              </div>
            )}

            {empty && (
              <div className="center-state">
                <div>
                  <Icon.inbox width={34} height={34} />
                  <p style={{ marginTop: 12, fontWeight: 600 }}>No emails yet</p>
                  <p className="muted" style={{ marginTop: 4, fontSize: 13 }}>
                    Hit “Sync & Analyze” to pull and triage your inbox.
                  </p>
                  <button className="btn btn-primary" style={{ marginTop: 14 }} onClick={sync} disabled={syncing}>
                    {syncing ? <Spinner /> : <Icon.refresh width={15} height={15} />} Sync & Analyze
                  </button>
                </div>
              </div>
            )}

            {emails.map((e) => (
              <EmailCard key={e.id} email={e} selected={e.id === selectedId} onClick={() => setSelectedId(e.id)} />
            ))}
          </div>

          {/* ---- Detail pane ---- */}
          <div className="detail-pane">
            {selectedId ? (
              <EmailDetail emailId={selectedId} />
            ) : (
              <div className="detail-empty">
                <div>
                  <div className="big">✦</div>
                  <p style={{ fontWeight: 600, fontFamily: "var(--font-serif)", fontSize: 18 }}>Select an email</p>
                  <p className="muted mt-8">Its AI summary, priority, extracted tasks, and a draft reply will appear here.</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
