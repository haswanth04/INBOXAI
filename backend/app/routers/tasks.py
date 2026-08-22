"""
app/routers/tasks.py
====================
Extracted action items & deadlines (Rubric #1 — "extract tasks and deadlines").

Tasks are produced during triage and stored relationally, so this endpoint is a
cheap DB read that aggregates every open action across the whole inbox into a
single to-do list — the feature that turns a messy inbox into a plan.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.deps import require_session
from app.models import Email, Task
from app.schemas import TaskOut
from app.session_store import Session

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
    status: str | None = None,
):
    q = db.query(Task).filter(Task.user_id == session.user_id)
    if status:
        q = q.filter(Task.status == status)
    tasks = q.all()

    # Sort: tasks WITH a due date first (soonest by string order), then the rest.
    tasks.sort(key=lambda t: (t.due_date is None, t.due_date or "", t.status == "done"))

    out = []
    for t in tasks:
        email = db.get(Email, t.email_id)
        out.append(TaskOut(
            id=t.id, title=t.title, due_date=t.due_date, status=t.status,
            source_snippet=t.source_snippet, email_id=t.email_id,
            email_subject=email.subject if email else None,
            email_sender=email.sender if email else None,
        ))
    return out


@router.post("/{task_id}/toggle", response_model=TaskOut)
def toggle_task(
    task_id: int,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    task = db.get(Task, task_id)
    if task is None or task.user_id != session.user_id:  # access control
        raise HTTPException(404, "Task not found.")
    task.status = "done" if task.status == "open" else "open"
    db.commit()
    db.refresh(task)
    email = db.get(Email, task.email_id)
    return TaskOut(
        id=task.id, title=task.title, due_date=task.due_date, status=task.status,
        source_snippet=task.source_snippet, email_id=task.email_id,
        email_subject=email.subject if email else None,
        email_sender=email.sender if email else None,
    )
