"""Test bootstrap.

Points the app at a throwaway database and image directory, and forces an
empty Gemini key so tests can never accidentally make (or pay for) a live
call. Must be imported before anything from `app`.
"""

import os
import sys
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="visio_test_"))
os.environ["VISIOBENCH_DB"] = str(_TMP / "test.db")
os.environ["VISIOBENCH_IMAGES_DIR"] = str(_TMP / "images")
os.environ["GEMINI_API_KEY"] = ""  # wins over any .env (load_dotenv won't override)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root (harbor_adapter)

import pytest  # noqa: E402


@pytest.fixture()
def client():
    """Fresh-database API client for one test."""
    from fastapi.testclient import TestClient

    from app.database import Base, engine
    from app.main import app

    Base.metadata.drop_all(bind=engine)  # test DB only, never production data
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session():
    from app.database import SessionLocal

    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture()
def make_task(client):
    """Generate one task through the API and return its payload."""
    def _make(count: int = 1, difficulty: str = "easy", categories=None) -> list[dict]:
        body = {"count": count, "difficulty": difficulty}
        if categories:
            body["categories"] = categories
        res = client.post("/api/tasks/generate", json=body)
        assert res.status_code == 201, res.text
        return res.json()

    return _make
