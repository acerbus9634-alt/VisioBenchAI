"""Central configuration.

Values come from environment variables, optionally loaded from a .env file at
the project root. Nothing here reads the Gemini key at import time in a way
that crashes the app - a missing key only disables the Gemini adapter.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# backend/app/config.py -> parents[2] == visio-bench-ai/
ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.8-flash"
# Per-request timeout; 3.8-flash can take ~50s under load, so 60 was too tight.
GEMINI_TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "").strip() or 150)

DB_PATH = Path(os.getenv("VISIOBENCH_DB", str(ROOT / "backend" / "visio_bench.db")))
IMAGES_DIR = Path(os.getenv("VISIOBENCH_IMAGES_DIR", str(ROOT / "generated_tasks")))

FRONTEND_DIR = ROOT / "frontend"

# Hard cap for POST /api/tasks/generate (blueprint section 7).
MAX_GENERATE_COUNT = 20

DIFFICULTIES = ("easy", "medium", "hard")
