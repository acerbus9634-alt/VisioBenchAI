"""Turn (category, difficulty, seed) into a full task: image + question + answer.

Reproducibility lives here: the same seed always produces the same spec, the
same image bytes and the same ground truth (blueprint section 1).
"""

from __future__ import annotations

import json
import random
import tempfile
from pathlib import Path

from .. import config
from .generators import get_generator
from .generators.base import SpecRejected

MAX_ATTEMPTS = 50
ANSWER_INSTRUCTION = "Reply with only the answer. No explanation."


def build_prompt(question: str, question_format: str, options=None) -> str:
    """The exact text a model receives (options appended for multiple choice)."""
    text = question
    if question_format == "mc" and options:
        letters = "abcdefghijklmnopqrstuvwxyz"
        lines = [f"{letters[i]}) {opt}" for i, opt in enumerate(options)]
        text = text.rstrip() + "\n" + "\n".join(lines)
    return f"{text}\n\n{ANSWER_INSTRUCTION}"


def resolve_image(image_path: str) -> Path:
    """Stored paths are relative to the project root; normalise to absolute."""
    path = Path(image_path)
    if not path.is_absolute():
        path = config.ROOT / path
    return path


def generate_task(category: str, difficulty: str, images_dir=None,
                  seed: int | None = None) -> dict:
    """Return a dict shaped like the tasks table (without id/created_at)."""
    gen = get_generator(category)
    images_dir = Path(images_dir) if images_dir else config.IMAGES_DIR
    images_dir.mkdir(parents=True, exist_ok=True)

    seed = int(seed) if seed is not None else random.randrange(1, 2_147_483_000)

    spec = None
    used_seed = seed
    for attempt in range(MAX_ATTEMPTS):
        used_seed = seed + attempt
        try:
            spec = gen.make_spec(random.Random(used_seed), difficulty)
            break
        except SpecRejected:
            continue
    if spec is None:
        raise SpecRejected(f"{category}/{difficulty}: no unambiguous spec in "
                           f"{MAX_ATTEMPTS} attempts (seed {seed})")

    image_path = images_dir / f"{category}_{difficulty}_{used_seed}.png"
    gen.render(spec, image_path)

    # Question choice gets its own rng so it is also seed-reproducible.
    q_rng = random.Random(used_seed + 1_000_003)
    candidates = gen.questions(spec, difficulty, q_rng)
    q = q_rng.choice(candidates)

    try:
        stored_path = str(image_path.resolve().relative_to(config.ROOT))
    except ValueError:
        stored_path = str(image_path.resolve())

    return {
        "category": category,
        "difficulty": difficulty,
        "question_format": q["format"],
        "image_path": stored_path,
        "question": q["question"],
        "options_json": json.dumps(q["options"]) if q["options"] else None,
        "tolerance": float(q["tolerance"]),
        "ground_truth": q["ground_truth"],
        "spec_json": json.dumps(spec),
        "seed": used_seed,
    }


def reproduce(category: str, difficulty: str, seed: int,
              stored_spec_json: str, stored_image_path: str) -> dict:
    """Rerun the seed and compare with what is stored - the proof of
    reproducibility."""
    gen = get_generator(category)
    spec = gen.make_spec(random.Random(seed), difficulty)
    spec_match = json.loads(stored_spec_json) == spec

    stored_image = resolve_image(stored_image_path)
    image_match = False
    if stored_image.exists():
        with tempfile.TemporaryDirectory() as tmp:
            replay_path = Path(tmp) / "replay.png"
            gen.render(spec, replay_path)
            image_match = replay_path.read_bytes() == stored_image.read_bytes()

    return {
        "seed": seed,
        "category": category,
        "difficulty": difficulty,
        "spec_match": spec_match,
        "image_match": image_match,
    }
