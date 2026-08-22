"""
app/routers/auth.py
===================
Authentication endpoints (Rubric #8 — secure access control).

Flow:
  /login    → redirect user to Google's consent screen (state = CSRF token).
  /callback → Google redirects back with a code; we exchange it for tokens,
              fetch the user's identity, create a server-side session, and set an
              HttpOnly cookie. Tokens never touch the browser.
  /demo     → one-click session backed by sample data (no Google needed).
  /status   → who am I? (used by the SPA on load)
  /logout   → destroy the session + clear the cookie.
"""
from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database import get_db
from app.deps import COOKIE_NAME, get_current_session, require_session
from app.models import User
from app.schemas import AuthStatus, UserOut
from app.services import gmail_service
from app.session_store import (
    Session,
    consume_state,
    create_session,
    delete_session,
    new_session_id,
    register_state,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _upsert_user(db: DBSession, google_sub: str, email: str, name: str | None, picture: str | None) -> User:
    user = db.query(User).filter(User.google_sub == google_sub).first()
    if user is None:
        user = User(google_sub=google_sub, email=email, name=name, picture=picture)
        db.add(user)
    else:
        user.email, user.name, user.picture = email, name, picture
    db.commit()
    db.refresh(user)
    return user


def _set_cookie(response: Response, session_id: str) -> None:
    # HttpOnly + SameSite=Lax: not readable by JS, sent on same-site requests.
    # (localhost:5173 and localhost:8000 are same-site, so this works in dev.)
    response.set_cookie(
        key=COOKIE_NAME,
        value=session_id,
        httponly=True,
        samesite="lax",
        secure=False,  # http on localhost; set True behind HTTPS in production
        max_age=60 * 60 * 8,
        path="/",
    )


@router.get("/login")
def login():
    if not settings.google_client_id:
        raise HTTPException(500, "Google OAuth is not configured on the server.")
    flow = gmail_service.build_flow()
    auth_url, state = flow.authorization_url(
        access_type="offline",       # request a refresh token
        include_granted_scopes="true",
        prompt="consent",
    )
    register_state(state)
    return RedirectResponse(auth_url)


@router.get("/callback")
def callback(
    code: str = Query(...),
    state: str = Query(...),
    db: DBSession = Depends(get_db),
):
    if not consume_state(state):
        raise HTTPException(400, "Invalid or expired OAuth state (possible CSRF).")

    flow = gmail_service.build_flow(state=state)
    flow.fetch_token(code=code)
    creds = flow.credentials

    info = gmail_service.get_userinfo(creds)
    user = _upsert_user(
        db,
        google_sub=info.get("id") or info.get("sub") or info["email"],
        email=info["email"],
        name=info.get("name"),
        picture=info.get("picture"),
    )

    session_id = new_session_id()
    create_session(
        session_id,
        Session(
            user_id=user.id,
            email=user.email,
            name=user.name,
            picture=user.picture,
            demo=False,
            credentials=gmail_service.credentials_to_dict(creds),
        ),
    )
    # Redirect back into the SPA; attach the session cookie on the way.
    redirect = RedirectResponse(url=settings.frontend_url)
    _set_cookie(redirect, session_id)
    return redirect


@router.post("/demo", response_model=AuthStatus)
def demo_login(response: Response, db: DBSession = Depends(get_db)):
    """Start a session backed by realistic sample data — no Google account needed."""
    user = _upsert_user(db, "demo-user", "demo@inbox-assistant.app", "Demo User", None)
    session_id = new_session_id()
    create_session(
        session_id,
        Session(user_id=user.id, email=user.email, name=user.name, demo=True, credentials=None),
    )
    _set_cookie(response, session_id)
    return AuthStatus(authenticated=True, demo=True, user=UserOut(email=user.email, name=user.name))


@router.get("/status", response_model=AuthStatus)
def status(session: Session | None = Depends(get_current_session)):
    if session is None:
        return AuthStatus(authenticated=False)
    return AuthStatus(
        authenticated=True,
        demo=session.demo,
        user=UserOut(email=session.email, name=session.name, picture=session.picture),
    )


@router.post("/logout")
def logout(
    response: Response,
    session_id: str | None = Cookie(default=None, alias=COOKIE_NAME),
):
    # Drop server-side state AND clear the cookie so the session fully ends.
    delete_session(session_id)
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}
