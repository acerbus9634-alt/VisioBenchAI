"""VisioBench AI - FastAPI entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import config
from .database import Base, SessionLocal, engine
from .models import Evaluation, Task  # noqa: F401 - registers tables on Base
from .routers import analytics, benchmark, evaluations, tasks
from .services.generators import CATEGORIES

config.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # create_all on startup: existing data is never dropped (blueprint section 7).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="VisioBench AI", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks.router)
app.include_router(evaluations.router)
app.include_router(benchmark.router)
app.include_router(analytics.router)


@app.get("/api/health")
def health():
    db = SessionLocal()
    try:
        task_count = db.query(Task).count()
        eval_count = db.query(Evaluation).count()
    finally:
        db.close()
    return {
        "status": "ok",
        "tasks": task_count,
        "evaluations": eval_count,
        "gemini_key_set": bool(config.GEMINI_API_KEY),
        "gemini_model": config.GEMINI_MODEL,
        "categories": CATEGORIES,
        "difficulties": list(config.DIFFICULTIES),
    }


# Static files last: generated images first, then the UI at the root.
app.mount("/generated", StaticFiles(directory=str(config.IMAGES_DIR)), name="generated")
if config.FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(config.FRONTEND_DIR), html=True),
              name="frontend")
