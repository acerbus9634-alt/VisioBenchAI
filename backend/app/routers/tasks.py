"""Task routes.

ground_truth and spec_json must never appear in any response here - the
answer is revealed only inside an evaluation result (blueprint section 7).
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Task
from ..schemas import GenerateRequest, ReplayOut, TaskOut
from ..services import question_generator as qg
from ..services.generators import CATEGORIES, get_generator
from ..services.generators.base import SpecRejected

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def task_out(task: Task) -> dict:
    """Public projection - no ground truth, no spec."""
    return {
        "id": task.id,
        "category": task.category,
        "difficulty": task.difficulty,
        "question_format": task.question_format,
        "question": task.question,
        "options": json.loads(task.options_json) if task.options_json else None,
        "image_url": f"/api/tasks/{task.id}/image",
        "seed": task.seed,
        "created_at": task.created_at,
    }


def _validate_filters(category: str | None, difficulty: str | None) -> None:
    if category and category not in CATEGORIES:
        raise HTTPException(422, detail=f"Unknown category '{category}'. Valid: {CATEGORIES}")
    if difficulty and difficulty not in config.DIFFICULTIES:
        raise HTTPException(422, detail=f"Unknown difficulty '{difficulty}'. "
                                        f"Valid: {list(config.DIFFICULTIES)}")


@router.post("/generate", response_model=list[TaskOut], status_code=201)
def generate_tasks(payload: GenerateRequest, db: Session = Depends(get_db)):
    categories = payload.categories or CATEGORIES
    if not categories:
        raise HTTPException(422, detail="'categories' must not be an empty list.")
    unknown = [c for c in categories if c not in CATEGORIES]
    if unknown:
        raise HTTPException(422, detail=f"Unknown categories: {unknown}. "
                                        f"Valid: {CATEGORIES}")

    created, errors = [], []
    for i in range(payload.count):
        category = categories[i % len(categories)]
        try:
            row = qg.generate_task(category, payload.difficulty)
        except SpecRejected as exc:
            errors.append(str(exc))
            continue
        task = Task(**row)
        db.add(task)
        created.append(task)

    if not created:
        db.rollback()
        raise HTTPException(500, detail=f"No tasks could be generated: {errors[:3]}")

    db.commit()
    for task in created:
        db.refresh(task)
    return [task_out(t) for t in created]


@router.get("", response_model=list[TaskOut])
def list_tasks(
    category: str | None = None,
    difficulty: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    _validate_filters(category, difficulty)
    query = db.query(Task)
    if category:
        query = query.filter(Task.category == category)
    if difficulty:
        query = query.filter(Task.difficulty == difficulty)
    tasks = query.order_by(Task.id.desc()).offset(offset).limit(limit).all()
    return [task_out(t) for t in tasks]


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, detail=f"Task {task_id} not found")
    return task_out(task)


@router.get("/{task_id}/image")
def get_task_image(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, detail=f"Task {task_id} not found")
    path = qg.resolve_image(task.image_path)
    if not path.exists():
        raise HTTPException(404, detail="Image file is missing on disk")
    media_type = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return FileResponse(path, media_type=media_type)


@router.get("/{task_id}/replay", response_model=ReplayOut)
def replay_task(task_id: int, db: Session = Depends(get_db)):
    """Rerun the stored seed and prove image + spec match (blueprint section 1)."""
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, detail=f"Task {task_id} not found")
    return qg.reproduce(task.category, task.difficulty, task.seed,
                        task.spec_json, task.image_path)
