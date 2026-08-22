// src/components/DraftPanel.jsx — generate, edit, and save an AI reply draft.
import { useState } from "react";
import { useApp } from "../context/AppContext.jsx";
import { Icon, Spinner } from "./common.jsx";

const TONES = ["professional", "friendly", "concise", "assertive"];

export default function DraftPanel({ email }) {
  const { api, notify, auth } = useApp();
  const [tone, setTone] = useState("professional");
  const [instructions, setInstructions] = useState("");
  const [draft, setDraft] = useState("");
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedId, setSavedId] = useState(null);

  const generate = async () => {
    setGenerating(true); setSavedId(null);
    try {
      const res = await api.generateDraft(email.id, { tone, instructions: instructions || null });
      setDraft(res.body);
    } catch (e) {
      notify(e.message);
    } finally {
      setGenerating(false);
    }
  };

  const save = async () => {
    setSaving(true);
    try {
      const res = await api.saveDraft(email.id, { email_id: email.id, tone, body: draft });
      setSavedId(res.gmail_draft_id);
      notify(auth.demo ? "Draft saved (demo — not sent to Gmail)" : "✓ Draft saved to your Gmail Drafts");
    } catch (e) {
      notify(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="draft-panel">
      <div className="ai-card-title"><Icon.send width={15} height={15} /> Draft a Reply</div>

      <div className="tone-row">
        {TONES.map((t) => (
          <button key={t} className={`filter-pill ${tone === t ? "active" : ""}`} onClick={() => setTone(t)}>
            {t}
          </button>
        ))}
      </div>

      <div className="draft-actions" style={{ marginTop: 0, marginBottom: 12 }}>
        <input
          className="instructions-input"
          placeholder="Optional steering, e.g. “politely decline and propose next week”"
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
        />
        <button className="btn btn-primary" onClick={generate} disabled={generating}>
          {generating ? <Spinner /> : <Icon.sparkle width={15} height={15} />}
          {draft ? "Regenerate" : "Generate"}
        </button>
      </div>

      {draft ? (
        <>
          <textarea className="draft-textarea" value={draft} onChange={(e) => setDraft(e.target.value)} />
          <div className="draft-actions">
            <button className="btn btn-primary" onClick={save} disabled={saving}>
              {saving ? <Spinner /> : <Icon.send width={15} height={15} />} Save to Gmail Drafts
            </button>
            {savedId && <span className="chip chip-ai">✓ saved · {savedId.slice(0, 18)}</span>}
            <span className="muted" style={{ fontSize: 11.5, marginLeft: "auto" }}>
              You review &amp; edit before anything is saved. Nothing is auto-sent.
            </span>
          </div>
        </>
      ) : (
        <p className="muted" style={{ fontSize: 12.5 }}>
          Pick a tone and hit Generate. The AI drafts a reply grounded in this email; you can edit it, then
          save it to your Gmail Drafts folder.
        </p>
      )}
    </div>
  );
}
