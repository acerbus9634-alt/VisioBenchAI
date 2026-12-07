"""Render entrypoint shim.

Render's default start command is `uvicorn main:app` from the repo root, but
the real application package lives in backend/app/. This module puts backend/
on sys.path and re-exports the FastAPI `app`, so both of these work:

    uvicorn main:app          (repo root, Render default)
    uvicorn app.main:app      (from backend/, local dev)
"""

from __future__ import annotations

import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parent / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.main import app  # noqa: E402,F401 - re-exported ASGI application

__all__ = ["app"]
