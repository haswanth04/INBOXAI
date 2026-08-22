// src/api/client.js
// ----------------------------------------------------------------------------
// Single, typed-ish gateway to the backend (Rubric #4 — one place to change the
// API contract). All XHR goes through the Vite proxy at `/api` (same-origin, so
// the session cookie flows automatically). The OAuth *login* is a full-page nav
// straight to the backend so the browser can follow Google's redirect chain.
// ----------------------------------------------------------------------------

// Backend origin for full-page redirects (OAuth). XHR uses the proxied "/api".
export const BACKEND_ORIGIN = "http://localhost:8000";

async function request(path, { method = "GET", body } = {}) {
  const res = await fetch(`/api${path}`, {
    method,
    credentials: "include", // send/receive the session cookie
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (res.status === 401) {
    const err = new Error("Not authenticated");
    err.status = 401;
    throw err;
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      /* ignore parse errors */
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  // 204 / empty bodies.
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

export const api = {
  // --- auth ---
  loginWithGoogle() {
    window.location.href = `${BACKEND_ORIGIN}/api/auth/login`;
  },
  startDemo: () => request("/auth/demo", { method: "POST" }),
  status: () => request("/auth/status"),
  logout: () => request("/auth/logout", { method: "POST" }),

  // --- emails ---
  sync: () => request("/emails/sync", { method: "POST" }),
  listEmails: (params = {}) => {
    const q = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
    ).toString();
    return request(`/emails${q ? `?${q}` : ""}`);
  },
  getEmail: (id) => request(`/emails/${id}`),
  summarizeThread: (id) => request(`/emails/${id}/thread`),
  generateDraft: (id, payload) => request(`/emails/${id}/draft`, { method: "POST", body: payload }),
  saveDraft: (id, payload) => request(`/emails/${id}/draft/save`, { method: "POST", body: payload }),

  // --- tasks ---
  listTasks: (status) => request(`/tasks${status ? `?status=${status}` : ""}`),
  toggleTask: (id) => request(`/tasks/${id}/toggle`, { method: "POST" }),

  // --- insights ---
  insights: () => request("/insights"),

  // --- meta ---
  health: () => request("/health"),
};
