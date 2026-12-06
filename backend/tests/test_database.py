"""Database: tasks survive a session restart, create_all never drops data."""

import json
from datetime import datetime

from app.database import Base, SessionLocal
from app.models import Evaluation, Task


def _row(**overrides) -> Task:
    base = dict(
        category="bar", difficulty="easy", question_format="direct",
        image_path="generated_tasks/x.png", question="Which bar is tallest?",
        options_json=None, tolerance=0.0, ground_truth="Apples",
        spec_json=json.dumps({"type": "bar", "values": [1]}),
        seed=123, created_at=datetime.utcnow(),
    )
    base.update(overrides)
    return Task(**base)


def test_create_then_reopen_session_row_still_there():
    db = SessionLocal()
    task = _row()
    db.add(task)
    db.commit()
    task_id = task.id
    db.close()

    fresh = SessionLocal()  # brand new session = "after a restart"
    try:
        again = fresh.get(Task, task_id)
        assert again is not None, "task lost after reopening the session"
        assert again.ground_truth == "Apples"
        assert again.seed == 123
    finally:
        fresh.close()


def test_create_all_twice_does_not_drop_data():
    db = SessionLocal()
    task = _row(category="pie")
    db.add(task)
    db.commit()
    task_id = task.id

    # Startup runs create_all on every boot - existing data must survive.
    Base.metadata.create_all(bind=db.get_bind())
    db.commit()
    assert db.get(Task, task_id) is not None

    db.delete(task)
    db.commit()
    db.close()


def test_evaluation_row_roundtrip():
    db = SessionLocal()
    task = _row()
    db.add(task)
    db.commit()

    ev = Evaluation(task_id=task.id, model_name="mock",
                    model_response="[MOCKED] 42", is_correct=False,
                    error_message=None)
    db.add(ev)
    db.commit()
    ev_id = ev.id
    db.close()

    fresh = SessionLocal()
    try:
        stored = fresh.get(Evaluation, ev_id)
        assert stored is not None
        assert stored.model_name == "mock"
        assert stored.is_correct is False
        assert stored.model_response.startswith("[MOCKED]")
    finally:
        fresh.close()


def test_is_correct_may_be_null_for_errors():
    db = SessionLocal()
    task = _row()
    db.add(task)
    db.commit()
    ev = Evaluation(task_id=task.id, model_name="gemini", model_response=None,
                    is_correct=None, error_message="rate limited")
    db.add(ev)
    db.commit()
    assert ev.is_correct is None
    db.delete(ev)
    db.delete(task)
    db.commit()
    db.close()
