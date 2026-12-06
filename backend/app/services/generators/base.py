"""Shared contract for all generators.

Every generator module exposes exactly three functions:

    make_spec(rng, difficulty) -> dict      # deterministic for a given rng seed
    render(spec, path) -> None             # draws the image from the spec
    questions(spec, difficulty, rng) -> list[dict]

plus a `CATEGORY` string. Specs with ambiguous answers (tied maxima or
minima, overlapping objects, ...) must raise SpecRejected so the caller can
retry with another seed (blueprint section 1 and 13).
"""

from __future__ import annotations

import math

DIFFICULTIES = ("easy", "medium", "hard")

# Dark-navy friendly palette (matches the frontend accents).
PALETTE = [
    "#3b82f6",  # blue
    "#8b5cf6",  # purple
    "#22d3ee",  # cyan
    "#f472b6",  # pink
    "#34d399",  # green
    "#fbbf24",  # amber
    "#f87171",  # red
    "#a3e635",  # lime
]

INK = "#1f2937"
PAPER = "#ffffff"


class SpecRejected(Exception):
    """The spec cannot produce an unambiguous answer - retry with a new seed."""


def question(text: str, fmt: str, answer, options=None, tolerance: float = 0.0) -> dict:
    """Build one question dict in the shared shape."""
    return {
        "question": text,
        "format": fmt,  # direct | number | mc | bool
        "options": list(options) if options else None,
        "ground_truth": str(answer),
        "tolerance": float(tolerance),
    }


def grid_positions(n: int, rng, jitter: float = 0.18):
    """n jittered grid cells in the unit square - no overlaps by construction."""
    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    out = []
    for r, c in cells[:n]:
        x = (c + 0.5) / cols + rng.uniform(-jitter, jitter) / cols
        y = (r + 0.5) / rows + rng.uniform(-jitter, jitter) / rows
        out.append((round(x, 4), round(y, 4)))
    return out
