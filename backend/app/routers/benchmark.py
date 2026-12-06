"""Benchmark route: generate a batch of tasks and evaluate them in one run."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Evaluation, Task
from ..schemas import BenchmarkRequest, EvaluationOut
from ..services import evaluator, question_generator as qg
from ..services.generators import CATEGORIES
from ..services.generators.base import SpecRejected
from ..services.model_adapters import AVAILABLE_MODELS, AdapterError, get_adapter
from .evaluations import evaluation_out

router = APIRouter(prefix="/api/benchmark", tags=["benchmark"])

MAX_CONSECUTIVE_ERRORS = 5


@router.post("/run")
def run_benchmark(payload: BenchmarkRequest, db: Session = Depends(get_db)):
    model_name = (payload.model_name or "").strip().lower()
    if model_name == "manual":
        raise HTTPException(422, detail="A benchmark run needs a model adapter. "
                                        "Use 'gemini' or 'mock', or evaluate "
                                        "manually from the Evaluate section.")
    if model_name not in AVAILABLE_MODELS:
        raise HTTPException(422, detail=f"Unknown model '{model_name}'. "
                                        f"Valid: {AVAILABLE_MODELS}")

    categories = payload.categories or CATEGORIES
    unknown = [c for c in categories if c not in CATEGORIES]
    if unknown:
        raise HTTPException(422, detail=f"Unknown categories: {unknown}. "
                                        f"Valid: {CATEGORIES}")

    adapter = get_adapter(model_name)
    if not adapter.is_configured():
        raise HTTPException(400, detail="GEMINI_API_KEY is not set. Copy .env.example "
                                        "to .env and add your key, or run the benchmark "
                                        "with model_name='mock' (results are clearly "
                                        "labelled as mocked).")

    tasks: list[Task] = []
    generation_errors: list[str] = []
    for category in categories:
        for _ in range(payload.per_category):
            try:
                row = qg.generate_task(category, payload.difficulty)
            except SpecRejected as exc:
                generation_errors.append(str(exc))
                continue
            task = Task(**row)
            db.add(task)
            tasks.append(task)
    if not tasks:
        db.rollback()
        raise HTTPException(500, detail=f"No tasks generated: {generation_errors[:3]}")
    db.commit()
    for task in tasks:
        db.refresh(task)

    correct = incorrect = errors = 0
    consecutive_errors = 0
    evaluations: list[Evaluation] = []

    for task in tasks:
        if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
            break
        options = json.loads(task.options_json) if task.options_json else None
        prompt = qg.build_prompt(task.question, task.question_format, options)
        error_message = None
        try:
            response_text = adapter.answer(str(qg.resolve_image(task.image_path)), prompt)
        except AdapterError as exc:
            response_text = None
            error_message = str(exc)

        if error_message:
            errors += 1
            consecutive_errors += 1
            is_correct = None
        else:
            consecutive_errors = 0
            is_correct = evaluator.evaluate(
                task.question_format, task.ground_truth, response_text,
                options, task.tolerance,
            )
            correct += int(is_correct)
            incorrect += int(not is_correct)

        ev = Evaluation(
            task_id=task.id, model_name=model_name, model_response=response_text,
            is_correct=is_correct, error_message=error_message,
        )
        db.add(ev)
        evaluations.append(ev)

    db.commit()
    for ev in evaluations:
        db.refresh(ev)

    evaluated = correct + incorrect
    return {
        "model_name": model_name,
        "difficulty": payload.difficulty,
        "requested": payload.per_category * len(categories),
        "generated": len(tasks),
        "evaluated": evaluated,
        "correct": correct,
        "incorrect": incorrect,
        "errors": errors,
        "skipped": len(tasks) - len(evaluations),
        "accuracy": round(correct / evaluated, 4) if evaluated else None,
        "generation_errors": generation_errors[:5],
        "results": [evaluation_out(ev, db.get(Task, ev.task_id)) for ev in evaluations],
    }
