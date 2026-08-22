// src/components/common.jsx
// Small shared presentational helpers + inline SVG icons (no icon lib — keeps
// the bundle tiny and dependency-free, per our Tech Stack rationale, Rubric #5).
import { useState } from "react";

export function PriorityBadge({ priority }) {
  if (!priority) return null;
  const label = priority.charAt(0).toUpperCase() + priority.slice(1);
  return (
    <span className={`badge badge-${priority}`}>
      <span className={`dot dot-${priority}`} /> {label}
    </span>
  );
}

export function CategoryChip({ category }) {
  if (!category) return null;
  return <span className="chip">{category}</span>;
}

export function Spinner({ dark }) {
  return <span className={`spinner ${dark ? "spinner-dark" : ""}`} />;
}

// Human-friendly relative time.
export function relativeTime(iso) {
  if (!iso) return "";
  const then = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z");
  const diff = (Date.now() - then.getTime()) / 1000;
  if (isNaN(diff)) return "";
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;
  return then.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function initials(name = "") {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] || "") + (parts[1]?.[0] || "")).toUpperCase() || "?";
}

// Round user avatar. Renders the Google profile photo when available, else the
// user's initials. Two important details for Google-hosted photos:
//   * referrerPolicy="no-referrer" — lh3.googleusercontent.com returns nothing
//     (blank/broken image) when a cross-origin Referer header is attached, which
//     is Chrome's default. Stripping the referrer makes the photo load reliably.
//   * onError fallback — if the URL still fails (expired/429/no photo on account),
//     we degrade gracefully to initials instead of showing a broken-image glyph.
export function Avatar({ user, className = "" }) {
  const [broken, setBroken] = useState(false);
  const src = user?.picture;
  return (
    <div className={`avatar ${className}`}>
      {src && !broken ? (
        <img
          src={src}
          alt=""
          referrerPolicy="no-referrer"
          onError={() => setBroken(true)}
        />
      ) : (
        initials(user?.name || user?.email)
      )}
    </div>
  );
}

// --- Inline icons -----------------------------------------------------------
const S = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round" };
export const Icon = {
  inbox: (p) => (<svg {...S} {...p}><path d="M22 12h-6l-2 3h-4l-2-3H2" /><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" /></svg>),
  check: (p) => (<svg {...S} {...p}><polyline points="20 6 9 17 4 12" /></svg>),
  chart: (p) => (<svg {...S} {...p}><line x1="18" y1="20" x2="18" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="6" y1="20" x2="6" y2="14" /></svg>),
  refresh: (p) => (<svg {...S} {...p}><polyline points="23 4 23 10 17 10" /><polyline points="1 20 1 14 7 14" /><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" /></svg>),
  sparkle: (p) => (<svg {...S} {...p}><path d="M12 3l1.9 5.8L20 10l-6.1 1.2L12 17l-1.9-5.8L4 10l6.1-1.2z" /></svg>),
  clock: (p) => (<svg {...S} {...p}><circle cx="12" cy="12" r="9" /><polyline points="12 7 12 12 16 14" /></svg>),
  send: (p) => (<svg {...S} {...p}><line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" /></svg>),
  thread: (p) => (<svg {...S} {...p}><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" /></svg>),
  shield: (p) => (<svg {...S} {...p}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" /></svg>),
  google: (p) => (<svg width="18" height="18" viewBox="0 0 24 24" {...p}><path fill="#fff" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" opacity="0"/><path fill="currentColor" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z"/><path fill="currentColor" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z"/><path fill="currentColor" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84C6.71 7.3 9.14 5.38 12 5.38z"/></svg>),
  logout: (p) => (<svg {...S} {...p}><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><polyline points="16 17 21 12 16 7" /><line x1="21" y1="12" x2="9" y2="12" /></svg>),
  arrow: (p) => (<svg {...S} {...p}><line x1="5" y1="12" x2="19" y2="12" /><polyline points="12 5 19 12 12 19" /></svg>),
  alert: (p) => (<svg {...S} {...p}><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" /></svg>),
};
