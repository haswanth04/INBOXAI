// src/components/Login.jsx — entry screen with Google OAuth + one-click demo.
import { useState } from "react";
import { useApp } from "../context/AppContext.jsx";
import { Icon, Spinner } from "./common.jsx";

const FEATURES = [
  ["📝", "Summarizes long threads", "Catch up on a 10-message chain in one sentence."],
  ["🔥", "Surfaces what matters", "AI ranks every email High / Medium / Low with a reason."],
  ["✅", "Extracts tasks & deadlines", "Turns 'please review by Friday' into a tracked to-do."],
  ["✍️", "Drafts replies for you", "Tone-matched drafts saved straight to Gmail — never auto-sent."],
];

export default function Login() {
  const { loginGoogle, startDemo } = useApp();
  const [demoLoading, setDemoLoading] = useState(false);

  const onDemo = async () => {
    setDemoLoading(true);
    try {
      await startDemo();
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="login-wrap">
      <div className="login-card fade-in">
        <div className="login-mark">✦</div>
        <h1>Inbox Assistant</h1>
        <p className="tag">
          Your AI chief-of-staff for email — summarize, triage, extract tasks, and draft replies.
        </p>

        <div className="login-features">
          {FEATURES.map(([emoji, title, desc]) => (
            <div className="login-feature" key={title}>
              <div className="fi">{emoji}</div>
              <div>
                <b>{title}</b>
                <div className="muted" style={{ fontSize: 12.5 }}>{desc}</div>
              </div>
            </div>
          ))}
        </div>

        <button className="login-btn-google" onClick={loginGoogle}>
          <Icon.google /> Sign in with Google
        </button>
        <button className="login-btn-demo" onClick={onDemo} disabled={demoLoading}>
          {demoLoading ? <span className="loading-row"><Spinner dark /> Starting demo…</span> : "Try Demo Mode — no account needed"}
        </button>

        <p className="login-fine">
          🔒 We request read-only Gmail access plus draft-compose. We never send or delete mail.
          OAuth tokens stay in server memory only and are never written to disk.
          Demo Mode uses realistic sample data — no Google account required.
        </p>
      </div>
    </div>
  );
}
