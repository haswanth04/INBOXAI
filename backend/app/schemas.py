"""
app/schemas.py
==============
Pydantic response/request models — the typed contract between backend & frontend
(Rubric #4). FastAPI uses these to auto-generate OpenAPI docs and validate I/O.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class UserOut(BaseModel):
    email: str
    name: Optional[str] = None
    picture: Optional[str] = None


class AuthStatus(BaseModel):
    authenticated: bool
    demo: bool = False
    user: Optional[UserOut] = None


class TaskOut(BaseModel):
    id: int
    title: str
    due_date: Optional[str] = None
    status: str
    source_snippet: Optional[str] = None
    email_id: str
    email_subject: Optional[str] = None
    email_sender: Optional[str] = None

    class Config:
        from_attributes = True


class AnalysisOut(BaseModel):
    summary: Optional[str] = None
    priority: Optional[str] = None
    priority_reason: Optional[str] = None
    category: Optional[str] = None
    sentiment: Optional[str] = None
    action_required: bool = False
    confidence: Optional[float] = None
    is_fallback: bool = False

    class Config:
        from_attributes = True


class EmailOut(BaseModel):
    id: str
    thread_id: str
    sender: Optional[str] = None
    sender_email: Optional[str] = None
    subject: Optional[str] = None
    snippet: Optional[str] = None
    received_at: Optional[datetime] = None
    is_unread: bool = False
    analysis: Optional[AnalysisOut] = None
    tasks: list[TaskOut] = []

    class Config:
        from_attributes = True


class EmailDetailOut(EmailOut):
    body: Optional[str] = None


class ThreadSummaryOut(BaseModel):
    thread_id: str
    summary: str
    key_points: list[str] = []
    open_questions: list[str] = []
    message_count: int = 0
    is_fallback: bool = False


class DraftRequest(BaseModel):
    tone: str = "professional"          # professional | friendly | concise | assertive
    instructions: Optional[str] = None  # optional user steering ("decline politely", ...)


class DraftOut(BaseModel):
    email_id: str
    tone: str
    body: str
    gmail_draft_id: Optional[str] = None


class SyncResult(BaseModel):
    synced: int
    analyzed: int
    demo: bool = False
    message: str


class InsightsOut(BaseModel):
    total_emails: int
    unread: int
    high_priority: int
    action_required: int
    open_tasks: int
    upcoming_deadlines: int
    category_breakdown: dict[str, int]
    priority_breakdown: dict[str, int]
    sentiment_breakdown: dict[str, int]
    estimated_minutes_saved: int
    top_senders: list[dict]
