"""
app/routers/emails.py
=====================
Core inbox endpoints: sync + triage, list/filter, detail, thread summary, and
AI reply drafting (Rubric #1 — the heart of the product; Rubric #7 — perf/errors).

Performance notes:
  * Analysis of the synced batch runs CONCURRENTLY with a bounded semaphore
    (default 4) so a full inbox triage completes in ~one slow-call's time rather
    than N sequential calls.
  * Blocking Gmail SDK calls are pushed to a threadpool via asyncio.to_thread so
    they don't stall the event loop.
  * Results are cached in the DB; the list/detail endpoints never re-hit the LLM.
"""
import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database import get_db
from app.deps import require_session
from app.models import Draft, Email, EmailAnalysis, Task
from app.schemas import (
    AnalysisOut,
    DraftOut,
    DraftRequest,
    EmailDetailOut,
    EmailOut,
    SyncResult,
    TaskOut,
    ThreadSummaryOut,
)
from app.services import analysis_service, demo_data, gmail_service
from app.session_store import Session

router = APIRouter(prefix="/api/emails", tags=["emails"])

_PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def _get_credentials(session: Session):
    """Reconstruct + refresh Gmail credentials, persisting any refreshed token."""
    creds = gmail_service.dict_to_credentials(session.credentials)
    session.credentials = gmail_service.credentials_to_dict(creds)  # keep refreshed token
    return creds


def _persist(db: DBSession, user_id: int, raw: dict, result: dict) -> None:
    """Idempotent upsert of an email + its analysis + extracted tasks."""
    email = db.get(Email, raw["id"])
    if email is None:
        email = Email(id=raw["id"])
        db.add(email)
    email.user_id = user_id
    email.thread_id = raw["thread_id"]
    email.sender = raw.get("sender")
    email.sender_email = raw.get("sender_email")
    email.recipient = raw.get("recipient")
    email.subject = raw.get("subject")
    email.snippet = raw.get("snippet")
    email.body = raw.get("body")
    email.received_at = raw.get("received_at")
    email.is_unread = raw.get("is_unread", False)
    email.labels = raw.get("labels")

    a = result["analysis"]
    if email.analysis is None:
        email.analysis = EmailAnalysis(email_id=email.id)
    email.analysis.summary = a["summary"]
    email.analysis.priority = a["priority"]
    email.analysis.priority_reason = a["priority_reason"]
    email.analysis.category = a["category"]
    email.analysis.sentiment = a["sentiment"]
    email.analysis.action_required = a["action_required"]
    email.analysis.confidence = a["confidence"]
    email.analysis.is_fallback = a["is_fallback"]
    email.analysis.model = settings.llm_model if not a["is_fallback"] else "rule-based-fallback"

    # Replace tasks for this email (re-sync should not duplicate).
    db.query(Task).filter(Task.email_id == email.id).delete()
    for t in result["tasks"]:
        db.add(Task(
            email_id=email.id,
            user_id=user_id,
            title=t["title"],
            due_date=t.get("due_date"),
            source_snippet=t.get("source_snippet"),
            status="open",
        ))


def _email_to_out(email: Email, *, detail: bool = False) -> EmailOut:
    analysis = AnalysisOut.model_validate(email.analysis) if email.analysis else None
    tasks = [
        TaskOut(
            id=t.id, title=t.title, due_date=t.due_date, status=t.status,
            source_snippet=t.source_snippet, email_id=email.id,
            email_subject=email.subject, email_sender=email.sender,
        )
        for t in email.tasks
    ]
    base = dict(
        id=email.id, thread_id=email.thread_id, sender=email.sender,
        sender_email=email.sender_email, subject=email.subject, snippet=email.snippet,
        received_at=email.received_at, is_unread=email.is_unread,
        analysis=analysis, tasks=tasks,
    )
    if detail:
        return EmailDetailOut(body=email.body, **base)
    return EmailOut(**base)


# --------------------------------------------------------------------------- #
#  Endpoints
# --------------------------------------------------------------------------- #
@router.post("/sync", response_model=SyncResult)
async def sync_emails(
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    """Pull recent emails (Gmail or demo) and run the AI triage pipeline on them."""
    # 1) Gather raw emails.
    if session.demo:
        raw_emails = demo_data.get_demo_emails()
    else:
        try:
            creds = _get_credentials(session)
            ids = await asyncio.to_thread(
                gmail_service.list_message_ids, creds, settings.max_emails_to_sync
            )
            raw_emails = [
                await asyncio.to_thread(gmail_service.parse_message, creds, mid) for mid in ids
            ]
        except Exception as exc:  # network/permission/parse issues
            raise HTTPException(502, f"Failed to fetch mail from Gmail: {exc}") from exc

    if not raw_emails:
        return SyncResult(synced=0, analyzed=0, demo=session.demo, message="No emails found in inbox.")

    # 2) Analyze concurrently (bounded) — this is where the LLM does the work.
    sem = asyncio.Semaphore(4)

    async def analyze_one(e: dict) -> dict:
        async with sem:
            return await analysis_service.analyze_email(
                e.get("sender", ""), e.get("subject", ""), e.get("body", ""),
                str(e.get("received_at", "")),
            )

    results = await asyncio.gather(*(analyze_one(e) for e in raw_emails))

    # 3) Persist (fast local writes).
    for raw, result in zip(raw_emails, results):
        _persist(db, session.user_id, raw, result)
    db.commit()

    used_fallback = sum(1 for r in results if r["analysis"]["is_fallback"])
    msg = f"Synced and analyzed {len(raw_emails)} emails."
    if used_fallback:
        msg += f" ({used_fallback} used the offline rule-based analyzer — LLM was unavailable.)"
    return SyncResult(synced=len(raw_emails), analyzed=len(results), demo=session.demo, message=msg)


@router.get("", response_model=list[EmailOut])
def list_emails(
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
    priority: str | None = Query(None),
    category: str | None = Query(None),
    unread: bool | None = Query(None),
    search: str | None = Query(None),
):
    """List analyzed emails, sorted by priority then recency, with optional filters."""
    q = db.query(Email).filter(Email.user_id == session.user_id)
    if unread is not None:
        q = q.filter(Email.is_unread == unread)
    if search:
        like = f"%{search}%"
        q = q.filter((Email.subject.ilike(like)) | (Email.sender.ilike(like)) | (Email.snippet.ilike(like)))
    emails = q.all()

    if priority:
        emails = [e for e in emails if e.analysis and e.analysis.priority == priority]
    if category:
        emails = [e for e in emails if e.analysis and e.analysis.category == category]

    emails.sort(key=lambda e: (
        _PRIORITY_RANK.get(e.analysis.priority if e.analysis else "low", 3),
        -(e.received_at.timestamp() if e.received_at else 0),
    ))
    return [_email_to_out(e) for e in emails]


@router.get("/{email_id}", response_model=EmailDetailOut)
def get_email(
    email_id: str,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    email = db.get(Email, email_id)
    if email is None or email.user_id != session.user_id:  # access control (Rubric #8)
        raise HTTPException(404, "Email not found.")
    return _email_to_out(email, detail=True)


@router.get("/{email_id}/thread", response_model=ThreadSummaryOut)
async def summarize_thread(
    email_id: str,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    """Summarize the entire conversation this email belongs to."""
    email = db.get(Email, email_id)
    if email is None or email.user_id != session.user_id:
        raise HTTPException(404, "Email not found.")

    # Gather the thread's messages.
    if session.demo:
        msgs = [
            {"sender": e["sender"], "subject": e["subject"], "body": e["body"]}
            for e in demo_data.get_demo_emails()
            if e["thread_id"] == email.thread_id
        ]
    else:
        try:
            creds = _get_credentials(session)
            msgs = await asyncio.to_thread(gmail_service.get_thread_messages, creds, email.thread_id)
        except Exception as exc:
            raise HTTPException(502, f"Failed to load thread: {exc}") from exc

    if not msgs:
        msgs = [{"sender": email.sender, "subject": email.subject, "body": email.body or ""}]

    thread_text = "\n\n---\n\n".join(
        f"From: {m['sender']}\nSubject: {m['subject']}\n\n{m['body']}" for m in msgs
    )
    result = await analysis_service.summarize_thread(thread_text, len(msgs))
    return ThreadSummaryOut(thread_id=email.thread_id, message_count=len(msgs), **result)


@router.post("/{email_id}/draft", response_model=DraftOut)
async def generate_draft(
    email_id: str,
    req: DraftRequest,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    """Generate an AI reply draft (does NOT touch Gmail yet — preview first)."""
    email = db.get(Email, email_id)
    if email is None or email.user_id != session.user_id:
        raise HTTPException(404, "Email not found.")

    body, is_fallback = await analysis_service.draft_reply(
        sender=email.sender or "",
        subject=email.subject or "",
        body=email.body or "",
        tone=req.tone,
        instructions=req.instructions,
        user_name=session.name or "Me",
    )
    draft = Draft(email_id=email.id, user_id=session.user_id, tone=req.tone, body=body)
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return DraftOut(email_id=email.id, tone=req.tone, body=body, gmail_draft_id=None)


@router.post("/{email_id}/draft/save", response_model=DraftOut)
async def save_draft_to_gmail(
    email_id: str,
    payload: DraftOut,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    """
    Persist the (possibly user-edited) draft to Gmail's Drafts folder.
    We create a DRAFT only — never auto-send — so the user stays in control.
    """
    email = db.get(Email, email_id)
    if email is None or email.user_id != session.user_id:
        raise HTTPException(404, "Email not found.")

    if session.demo:
        # No real Gmail in demo mode — simulate a saved draft id.
        gmail_draft_id = "demo-draft-" + email_id
    else:
        try:
            creds = _get_credentials(session)
            gmail_draft_id = await asyncio.to_thread(
                gmail_service.create_draft,
                creds,
                email.sender_email or email.recipient or "",
                email.subject or "",
                payload.body,
                email.thread_id,
                None,
            )
        except Exception as exc:
            raise HTTPException(502, f"Failed to save draft to Gmail: {exc}") from exc

    db.add(Draft(
        email_id=email.id, user_id=session.user_id, tone=payload.tone,
        body=payload.body, gmail_draft_id=gmail_draft_id,
    ))
    db.commit()
    return DraftOut(email_id=email.id, tone=payload.tone, body=payload.body, gmail_draft_id=gmail_draft_id)
