"""Bar chart generator."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # required inside a web server (blueprint section 12)
import matplotlib.pyplot as plt

from .. import ground_truth as gt
from .base import INK, PALETTE, SpecRejected, question

CATEGORY = "bar"

FRUITS = [
    "Apples", "Pears", "Plums", "Figs", "Limes",
    "Kiwis", "Mangos", "Dates", "Grapes", "Melons",
]
SIZES = {"easy": 4, "medium": 5, "hard": 6}


def make_spec(rng: random.Random, difficulty: str) -> dict:
    n = SIZES[difficulty]
    categories = rng.sample(FRUITS, n)
    # Distinct values => no tied maximum or minimum, ever.
    values = rng.sample(range(5, 96), n)
    return {"type": "bar", "categories": categories, "values": values}


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cats, vals = spec["categories"], spec["values"]
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(cats))]

    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    ax.bar(cats, vals, color=colors, edgecolor=INK, linewidth=0.8)
    for i, v in enumerate(vals):
        ax.text(i, v + 1, str(v), ha="center", va="bottom", fontsize=10, color=INK)
    ax.set_ylim(0, max(vals) + 14)
    ax.set_ylabel("Value", color=INK)
    ax.set_title("Fruit Sales", fontsize=13, color=INK, fontweight="bold")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    cats, vals = spec["categories"], spec["values"]
    highest = cats[gt.unique_max_index(vals)]
    lowest = cats[gt.unique_min_index(vals)]

    if difficulty == "easy":
        return [
            question("Which bar is the tallest?", "mc", highest, cats),
            question("Which bar is the shortest?", "direct", lowest),
        ]

    if difficulty == "medium":
        a, b = rng.sample(cats, 2)
        return [
            question(f"What is the difference between {a} and {b}?", "number",
                     gt.bar_difference(spec, a, b)),
            question(f"How many more does {highest} have than {lowest}?", "number",
                     gt.bar_value(spec, highest) - gt.bar_value(spec, lowest)),
        ]

    # hard
    return [
        question(f"What percentage of the total is the tallest bar ({highest})?",
                 "number", gt.bar_percent_of_total(spec), None, tolerance=0.5),
        question("What is the total value of all bars?", "number", gt.bar_total(spec)),
        question("Which bar is the tallest?", "direct", highest),
    ]
