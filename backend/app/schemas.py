"""Pydantic schemas.

TaskOut deliberately has no `ground_truth` and no `spec_json`: the answer is
revealed only inside an evaluation result (blueprint section 7).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Difficulty = Literal["easy", "medium", "hard"]


class GenerateRequest(BaseModel):
    count: int = Field(default=1, ge=1, le=20)  # 422 when out of range
    categories: list[str] | None = None
    difficulty: Difficulty = "easy"


class TaskOut(BaseModel):
    id: int
    category: str
    difficulty: str
    question_format: str
    question: str
    options: list[str] | None
    image_url: str
    seed: int
    created_at: datetime

    model_config = {"from_attributes": True}


class EvaluationCreate(BaseModel):
    task_id: int
    model_name: str = "manual"
    model_response: str | None = None


class EvaluationOut(BaseModel):
    id: int
    task_id: int
    model_name: str
    model_response: str | None
    is_correct: bool | None
    error_message: str | None
    # Reveal happens here, and only here:
    ground_truth: str
    question: str
    question_format: str
    category: str
    difficulty: str
    created_at: datetime


class BenchmarkRequest(BaseModel):
    per_category: int = Field(default=5, ge=1, le=20)
    categories: list[str] | None = None
    difficulty: Difficulty = "medium"
    model_name: str = "gemini"


class ReplayOut(BaseModel):
    seed: int
    category: str
    difficulty: str
    spec_match: bool
    image_match: bool
