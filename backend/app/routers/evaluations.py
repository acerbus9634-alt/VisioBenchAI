"""Evaluation routes - the only place ground truth is revealed."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Evaluation, Task
from ..schemas import EvaluationCreate, EvaluationOut
from ..services import evaluator, question_generator as qg
from ..services.model_adapters import AVAILABLE_MODELS, AdapterError, get_adapter

router = APIRouter(prefix="/api/evaluations", tags=["evaluations"])


def evaluation_out(ev: Evaluation, task: Task) -> dict:
    return {
        "id": ev.id,
        "task_id": ev.task_id,
        "model_name": ev.model_name,
        "model_response": ev.model_response,
        "is_correct": ev.is_correct,
        "error_message": ev.error_message,
        # Reveal happens here, and only here:
        "ground_truth": task.ground_truth,
        "question": task.question,
        "question_format": task.question_format,
        "category": task.category,
        "difficulty": task.difficulty,
        "created_at": ev.created_at,
    }


@router.post("", response_model=EvaluationOut)
def create_evaluation(payload: EvaluationCreate, db: Session = Depends(get_db)):
    task = db.get(Task, payload.task_id)
    if task is None:
        raise HTTPException(404, detail=f"Task {payload.task_id} not found")

    model_name = (payload.model_name or "manual").strip().lower()
    options = json.loads(task.options_json) if task.options_json else None
    response_text: str | None = None
    error_message: str | None = None

    if model_name == "manual":
        if payload.model_response is None or not payload.model_response.strip():
            raise HTTPException(422, detail="'model_response' is required when "
                                            "model_name is 'manual'")
        response_text = payload.model_response
    else:
        if model_name not in AVAILABLE_MODELS:
            raise HTTPException(422, detail=f"Unknown model '{model_name}'. "
                                            f"Valid: {AVAILABLE_MODELS}")
        adapter = get_adapter(model_name)
        if not adapter.is_configured():
            # Say so clearly, record nothing, point the UI at manual mode.
            raise HTTPException(400, detail="GEMINI_API_KEY is not set. Copy .env.example "
                                            "to .env and add your key, or use Manual "
                                            "Evaluation.")
        prompt = qg.build_prompt(task.question, task.question_format, options)
        try:
            response_text = adapter.answer(str(qg.resolve_image(task.image_path)), prompt)
        except AdapterError as exc:
            error_message = str(exc)

    if error_message:
        is_correct = None  # an errored call is neither right nor wrong
    else:
        is_correct = evaluator.evaluate(
            task.question_format, task.ground_truth, response_text,
            options, task.tolerance,
        )

    ev = Evaluation(
        task_id=task.id,
        model_name=model_name,
        model_response=response_text,
        is_correct=is_correct,
        error_message=error_message,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return evaluation_out(ev, task)


@router.get("", response_model=list[EvaluationOut])
def list_evaluations(
    task_id: int | None = None,
    model_name: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Evaluation)
    if task_id is not None:
        query = query.filter(Evaluation.task_id == task_id)
    if model_name:
        query = query.filter(Evaluation.model_name == model_name)
    rows = query.order_by(Evaluation.id.desc()).offset(offset).limit(limit).all()
    out = []
    for ev in rows:
        task = db.get(Task, ev.task_id)
        if task:
            out.append(evaluation_out(ev, task))
    return out
