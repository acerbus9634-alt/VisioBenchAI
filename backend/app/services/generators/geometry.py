"""Geometry generator: rows of polygons, questions about their sides."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

from .. import ground_truth as gt
from .base import INK, PALETTE, SpecRejected, question

CATEGORY = "geometry"

SHAPES = ["triangle", "square", "pentagon", "hexagon", "heptagon", "octagon"]
SIZES = {"easy": 3, "medium": 4, "hard": 6}


def make_spec(rng: random.Random, difficulty: str) -> dict:
    n = SIZES[difficulty]
    # Each name appears at most once and every polygon has a different
    # number of sides, so "most sides" and "fewest sides" are unique.
    shapes = rng.sample(SHAPES, n)
    return {"type": "geometry", "shapes": shapes}


def _polygon_vertices(sides: int, cx: float, cy: float, radius: float):
    angles = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, sides + 1)[:-1]
    xs = cx + radius * np.cos(angles)
    ys = cy + radius * np.sin(angles)
    return np.column_stack([xs, ys])


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shapes = spec["shapes"]

    cols = min(len(shapes), 3)
    rows = -(-len(shapes) // cols)  # ceil division
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    ax.set_aspect("equal")
    ax.axis("off")

    for i, name in enumerate(shapes):
        r, c = divmod(i, cols)
        cx = c + 0.5
        cy = (rows - 1 - r) + 0.5
        sides = gt.GEOMETRY_SIDES[name]
        verts = _polygon_vertices(sides, cx, cy, 0.36)
        ax.add_patch(Polygon(verts, closed=True, facecolor=PALETTE[i % len(PALETTE)],
                             edgecolor=INK, linewidth=1.5))
        ax.text(cx, cy - 0.46, name, ha="center", va="center", fontsize=10, color=INK)

    ax.set_xlim(0, cols)
    ax.set_ylim(0, rows)
    ax.set_title("Shapes", fontsize=13, color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    shapes = spec["shapes"]

    if difficulty == "easy":
        name = rng.choice(shapes)
        return [
            question(f"How many sides does a {name} have?", "number",
                     gt.geometry_sides(spec, name)),
            question(f"Which shape has {gt.geometry_sides(spec, shapes[0])} sides?",
                     "direct", shapes[0]),
        ]

    if difficulty == "medium":
        most = gt.geometry_most_sides(spec)
        fewest = gt.geometry_fewest_sides(spec)
        name = rng.choice(shapes)
        return [
            question("Which shape has the most sides?", "mc", most, shapes),
            rng.choice([
                question("Which shape has the fewest sides?", "direct", fewest),
                question(f"How many sides does a {name} have?", "number",
                         gt.geometry_sides(spec, name)),
                question(f"Which shape has {gt.geometry_sides(spec, name)} sides?",
                         "direct", name),
            ]),
        ]

    # hard
    threshold = rng.choice([3, 4, 5])
    return [
        question("What is the total number of sides of all the shapes?", "number",
                 gt.geometry_total_sides(spec)),
        question(f"How many shapes have more than {threshold} sides?", "number",
                 gt.geometry_count_more_than(spec, threshold)),
        question("Which shape has the most sides?", "direct", gt.geometry_most_sides(spec)),
    ]
