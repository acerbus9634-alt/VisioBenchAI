"""Analytics computed from raw rows (blueprint section 8)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Evaluation, Task
from ..services.generators import CATEGORIES

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _accuracy(correct: int, evaluated: int) -> float | None:
    return round(correct / evaluated, 4) if evaluated else None


@router.get("")
def analytics(db: Session = Depends(get_db)):
    task_total = db.query(func.count(Task.id)).scalar() or 0

    tasks_by_category = dict(
        db.query(Task.category, func.count(Task.id)).group_by(Task.category).all()
    )
    tasks_by_difficulty = dict(
        db.query(Task.difficulty, func.count(Task.id)).group_by(Task.difficulty).all()
    )

    total_evals = db.query(func.count(Evaluation.id)).scalar() or 0
    correct = db.query(func.count(Evaluation.id)).filter(Evaluation.is_correct.is_(True)).scalar() or 0
    incorrect = db.query(func.count(Evaluation.id)).filter(Evaluation.is_correct.is_(False)).scalar() or 0
    failed = db.query(func.count(Evaluation.id)).filter(Evaluation.error_message.isnot(None)).scalar() or 0
    evaluated = correct + incorrect

    # Group evaluations through their task so keys are category / difficulty.
    by_category = []
    for cat in CATEGORIES:
        ids = [t.id for t in db.query(Task).filter(Task.category == cat).all()]
        if not ids:
            continue
        count = db.query(func.count(Evaluation.id)).filter(Evaluation.task_id.in_(ids)).scalar() or 0
        if not count:
            continue
        ok = db.query(func.count(Evaluation.id)).filter(
            Evaluation.task_id.in_(ids), Evaluation.is_correct.is_(True)).scalar() or 0
        by_category.append({"key": cat, "evaluated": int(count), "correct": int(ok),
                            "accuracy": _accuracy(int(ok), int(count))})

    by_difficulty = []
    for diff in ("easy", "medium", "hard"):
        ids = [t.id for t in db.query(Task).filter(Task.difficulty == diff).all()]
        if not ids:
            continue
        count = db.query(func.count(Evaluation.id)).filter(Evaluation.task_id.in_(ids)).scalar() or 0
        if not count:
            continue
        ok = db.query(func.count(Evaluation.id)).filter(
            Evaluation.task_id.in_(ids), Evaluation.is_correct.is_(True)).scalar() or 0
        by_difficulty.append({"key": diff, "evaluated": int(count), "correct": int(ok),
                              "accuracy": _accuracy(int(ok), int(count))})

    by_model = []
    for (name,) in db.query(Evaluation.model_name).distinct().all():
        count = db.query(func.count(Evaluation.id)).filter(Evaluation.model_name == name).scalar() or 0
        ok = db.query(func.count(Evaluation.id)).filter(
            Evaluation.model_name == name, Evaluation.is_correct.is_(True)).scalar() or 0
        by_model.append({"key": name, "evaluated": int(count), "correct": int(ok),
                         "accuracy": _accuracy(int(ok), int(count))})

    recent = []
    for ev in db.query(Evaluation).order_by(Evaluation.id.desc()).limit(10).all():
        task = db.get(Task, ev.task_id)
        recent.append({
            "id": ev.id, "task_id": ev.task_id, "model_name": ev.model_name,
            "is_correct": ev.is_correct, "error_message": ev.error_message,
            "category": task.category if task else None,
            "difficulty": task.difficulty if task else None,
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        })

    return {
        "tasks": {
            "total": task_total,
            "by_category": {c: tasks_by_category.get(c, 0) for c in CATEGORIES},
            "by_difficulty": dict(tasks_by_difficulty),
        },
        "evaluations": {
            "total": total_evals,
            "correct": correct,
            "incorrect": incorrect,
            "errors": failed,
            "accuracy": _accuracy(correct, evaluated),
        },
        "by_category": by_category,
        "by_difficulty": by_difficulty,
        "by_model": by_model,
        "recent": recent,
    }
