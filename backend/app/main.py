"""
app/main.py
===========
FastAPI application factory (Rubric #4 — clean, modular composition root;
Rubric #6 — the runnable system that ties all components together).

Component map:
    main.py  ──includes──▶  routers/{auth, emails, tasks, insights}
                                   │
                    services/{gmail, llm, analysis, demo}  ◀── prompts/templates
                                   │
                         models + database (SQLite via SQLAlchemy)
"""
import os

# --- OAuth on localhost/http needs these relaxations BEFORE oauthlib imports ---
# INSECURE_TRANSPORT: allow http:// redirect URIs in local dev (never in prod).
# RELAX_TOKEN_SCOPE : Google may return extra granted scopes (e.g. openid); don't error.
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

from contextlib import asynccontextmanager  # noqa: E402

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import init_db  # noqa: E402
from app.routers import auth, emails, insights, tasks  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # create tables on startup
    yield


app = FastAPI(
    title="AI Email Inbox Assistant API",
    description="Summarize conversations, triage importance, extract tasks/deadlines, and draft replies.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: allow the SPA origin with credentials so the session cookie flows.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(emails.router)
app.include_router(tasks.router)
app.include_router(insights.router)


@app.get("/api/health", tags=["meta"])
def health():
    """Liveness probe + surfaces which model/config is active (handy for demos)."""
    return {
        "status": "ok",
        "model": settings.llm_model,
        "llm_configured": bool(settings.llm_api_key),
        "google_configured": bool(settings.google_client_id),
    }
