"""Database models.

Column list follows blueprint section 7, with one addition: `tolerance` on
tasks. It stores how far a numeric answer may drift (0.0 for counts,
0.5 for percentages and averages).
"""

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from .database import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(32), nullable=False, index=True)
    difficulty = Column(String(16), nullable=False)
    question_format = Column(String(16), nullable=False)  # direct | number | mc | bool
    image_path = Column(String(512), nullable=False)  # relative to project root
    question = Column(Text, nullable=False)
    options_json = Column(Text, nullable=True)  # JSON list of options, or null
    tolerance = Column(Float, nullable=False, default=0.0)
    ground_truth = Column(Text, nullable=False)  # never exposed by list/detail routes
    spec_json = Column(Text, nullable=False)  # never exposed by list/detail routes
    seed = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, nullable=False, index=True)
    model_name = Column(String(64), nullable=False)
    model_response = Column(Text, nullable=True)  # null when the call failed
    is_correct = Column(Boolean, nullable=True)  # null when there was an error
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
