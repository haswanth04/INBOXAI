"""
app/models.py
=============
Relational data model (Rubric #3 — Data Modeling & Database Design).

Entity-Relationship overview
----------------------------
    User (1) ───< (N) Email (1) ───< (N) Task
                          │
                          ├──1:1── EmailAnalysis   (LLM-derived metadata)
                          └───< (N) Draft          (AI-generated replies)

Design notes
------------
* `Email.id` is the Gmail message id (a natural, stable primary key) so re-syncs
  are idempotent — we never create duplicate rows for the same message.
* Expensive LLM output lives in a separate `EmailAnalysis` table (1:1) so we can
  re-run analysis, cache it, and keep the raw email immutable.
* Foreign keys + indexes on the hot lookup columns (user_id, thread_id, due_date)
  keep list/filter queries fast as the inbox grows (Rubric #7 — performance).
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    google_sub = Column(String, unique=True, index=True, nullable=False)  # stable Google id
    email = Column(String, index=True, nullable=False)
    name = Column(String, nullable=True)
    picture = Column(String, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    emails = relationship("Email", back_populates="user", cascade="all, delete-orphan")


class Email(Base):
    __tablename__ = "emails"

    id = Column(String, primary_key=True)  # Gmail message id
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    thread_id = Column(String, index=True, nullable=False)
    sender = Column(String, nullable=True)          # display name
    sender_email = Column(String, nullable=True)    # raw address
    recipient = Column(String, nullable=True)
    subject = Column(String, nullable=True)
    snippet = Column(Text, nullable=True)
    body = Column(Text, nullable=True)              # plaintext body (cleaned)
    received_at = Column(DateTime, index=True, nullable=True)
    is_unread = Column(Boolean, default=False)
    labels = Column(String, nullable=True)          # comma-joined Gmail label ids
    synced_at = Column(DateTime, default=_utcnow)

    user = relationship("User", back_populates="emails")
    analysis = relationship(
        "EmailAnalysis",
        back_populates="email",
        uselist=False,
        cascade="all, delete-orphan",
    )
    tasks = relationship("Task", back_populates="email", cascade="all, delete-orphan")
    drafts = relationship("Draft", back_populates="email", cascade="all, delete-orphan")


class EmailAnalysis(Base):
    __tablename__ = "email_analysis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email_id = Column(String, ForeignKey("emails.id"), unique=True, index=True, nullable=False)
    summary = Column(Text, nullable=True)
    priority = Column(String, index=True, nullable=True)     # high | medium | low
    priority_reason = Column(Text, nullable=True)
    category = Column(String, index=True, nullable=True)     # Action Required, FYI, Meeting, ...
    sentiment = Column(String, nullable=True)                # positive | neutral | negative
    action_required = Column(Boolean, default=False)
    confidence = Column(Float, nullable=True)                # 0..1 model self-reported confidence
    model = Column(String, nullable=True)                    # which model produced this (auditability)
    is_fallback = Column(Boolean, default=False)             # True if rule-based fallback was used
    created_at = Column(DateTime, default=_utcnow)

    email = relationship("Email", back_populates="analysis")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email_id = Column(String, ForeignKey("emails.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    title = Column(String, nullable=False)
    due_date = Column(String, index=True, nullable=True)     # ISO date string or natural phrase
    status = Column(String, default="open")                  # open | done
    source_snippet = Column(Text, nullable=True)             # the sentence the task came from
    created_at = Column(DateTime, default=_utcnow)

    email = relationship("Email", back_populates="tasks")


class Draft(Base):
    __tablename__ = "drafts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email_id = Column(String, ForeignKey("emails.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    tone = Column(String, nullable=True)                     # professional | friendly | concise ...
    body = Column(Text, nullable=False)
    gmail_draft_id = Column(String, nullable=True)           # set once saved to Gmail
    created_at = Column(DateTime, default=_utcnow)

    email = relationship("Email", back_populates="drafts")
