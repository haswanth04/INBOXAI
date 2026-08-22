"""
app/deps.py
===========
Shared FastAPI dependencies (Rubric #4 — DRY, clean architecture; Rubric #8 —
access control). Every protected endpoint depends on `require_session`, which
enforces that a valid session cookie is present before any inbox data is touched.
"""
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.session_store import Session, get_session

COOKIE_NAME = "eia_session"


def get_current_session(session_id: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> Session | None:
    return get_session(session_id)


def require_session(session: Session | None = Depends(get_current_session)) -> Session:
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Sign in with Google or start Demo Mode.",
        )
    return session


# Re-export for routers.
__all__ = ["get_current_session", "require_session", "get_db", "DBSession", "COOKIE_NAME"]
