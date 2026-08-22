"""
run.py
======
Convenience launcher so you can start the backend with `python run.py`
(equivalent to `uvicorn app.main:app --reload --port 8000`).
"""
import uvicorn

from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.backend_port,
        reload=True,
    )
