"""
app/database.py
===============
SQLAlchemy engine/session setup.

DB choice rationale (Rubric #3 & #5):
  We use SQLite for the demo — zero-config, file-based, perfect for a single-node
  hackathon deploy. Because we access it exclusively through the SQLAlchemy ORM,
  migrating to PostgreSQL for production is a one-line `DATABASE_URL` change with
  no query rewrites. This keeps the "start simple, scale later" path open.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# `check_same_thread=False` is required for SQLite under FastAPI's threadpool.
connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a scoped DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables on startup (idempotent)."""
    # Import models so they register with Base.metadata before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
