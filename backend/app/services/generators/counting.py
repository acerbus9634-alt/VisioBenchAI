"""Counting generator: scattered coloured shapes."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .. import ground_truth as gt
from .base import INK, SpecRejected, grid_positions, question

CATEGORY = "counting"

SHAPES = ["circle", "square", "triangle", "star"]
PLURALS = {"circle": "circles", "square": "squares", "triangle": "triangles", "star": "stars"}
COLORS = ["red", "blue", "green", "yellow"]
MARKERS = {"circle": "o", "square": "s", "triangle": "^", "star": "*"}
SIZES = {"easy": 8, "medium": 12, "hard": 16}


def make_spec(rng: random.Random, difficulty: str) -> dict:
    n = SIZES[difficulty]
    cells = grid_positions(n, rng, jitter=0.2)
    items = []
    for x, y in cells:
        items.append({
            "shape": rng.choice(SHAPES),
            "color": rng.choice(COLORS),
            "x": x,
            "y": y,
        })
    # Need at least two colours present so colour comparisons are meaningful.
    if len({i["color"] for i in items}) < 2:
        items[-1]["color"] = "blue" if items[0]["color"] != "blue" else "red"
    return {"type": "counting", "items": items}


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    items = spec["items"]

    fig, ax = plt.subplots(figsize=(6, 6), dpi=100)
    ax.set_aspect("equal")
    ax.axis("off")
    for item in items:
        ax.scatter([item["x"]], [item["y"]], s=650, marker=MARKERS[item["shape"]],
                   c=item["color"], edgecolors=INK, linewidths=1.2, zorder=3)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_title("How many shapes?", fontsize=13, color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    items = spec["items"]

    # Combos that actually exist in the image, so easy answers are never 0.
    present_combos = sorted({(i["color"], i["shape"]) for i in items})
    present_colors = sorted({i["color"] for i in items})

    if difficulty == "easy":
        color, shape = rng.choice(present_combos)
        return [
            question(f"How many {color} {PLURALS[shape]} are there?", "number",
                     gt.count_items(spec, color, shape)),
            question(f"How many {rng.choice(present_colors)} shapes are there?", "number",
                     gt.count_items(spec, color=rng.choice(present_colors))),
        ]

    if difficulty == "medium":
        combo_a = rng.choice(present_combos)
        combo_b = rng.choice(present_combos)
        return [
            question(f"How many more {combo_a[0]} {PLURALS[combo_a[1]]} are there "
                     f"than {combo_b[0]} {PLURALS[combo_b[1]]}?", "number",
                     gt.count_difference(spec, combo_a, combo_b)),
            question("How many shapes are there in total?", "number",
                     gt.count_items(spec)),
        ]

    # hard
    not_triangles = gt.count_not_triangles(spec)
    return [
        question("How many shapes are not triangles?", "number", not_triangles),
        question("How many different colours are used?", "number",
                 gt.count_colors_used(spec)),
        question("How many triangles are there?", "number",
                 gt.count_items(spec, shape="triangle")),
    ]
