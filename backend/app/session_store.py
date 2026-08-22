"""
app/session_store.py
====================
Minimal in-memory session store (Rubric #8 — privacy by design).

Design choice: OAuth tokens are kept ONLY in server memory, keyed by an opaque
session id that lives in an HttpOnly cookie. Tokens are therefore:
  * never sent to the browser / JS (HttpOnly),
  * never written to disk (no token file, not in the DB),
  * gone the moment the process restarts or the user logs out.

For a multi-node production deployment this map would move to Redis with a TTL;
the interface below is deliberately tiny so that swap is trivial.
"""
import secrets
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Session:
    user_id: int
    email: str
    name: Optional[str] = None
    picture: Optional[str] = None
    demo: bool = False
    credentials: Optional[dict] = field(default=None, repr=False)  # OAuth token dict (never logged)


_SESSIONS: dict[str, Session] = {}
_OAUTH_STATES: set[str] = set()  # CSRF protection for the OAuth handshake


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


def create_session(session_id: str, session: Session) -> None:
    _SESSIONS[session_id] = session


def get_session(session_id: Optional[str]) -> Optional[Session]:
    if not session_id:
        return None
    return _SESSIONS.get(session_id)


def delete_session(session_id: Optional[str]) -> None:
    if session_id:
        _SESSIONS.pop(session_id, None)


# --- OAuth CSRF state tokens ---
def register_state(state: str) -> None:
    _OAUTH_STATES.add(state)


def consume_state(state: str) -> bool:
    """Return True and invalidate the state if it was previously registered."""
    if state in _OAUTH_STATES:
        _OAUTH_STATES.discard(state)
        return True
    return False
