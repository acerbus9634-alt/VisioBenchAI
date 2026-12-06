"""Pie chart generator. Slices are labelled with their raw values so every
question is answerable from the image alone."""

from __future__ import annotations

import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .. import ground_truth as gt
from .base import INK, PALETTE, SpecRejected, question

CATEGORY = "pie"

GENRES = ["Rock", "Pop", "Jazz", "Blues", "Folk", "Metal", "Soul", "Indie"]
SIZES = {"easy": 4, "medium": 5, "hard": 6}


def make_spec(rng: random.Random, difficulty: str) -> dict:
    n = SIZES[difficulty]
    labels = rng.sample(GENRES, n)
    # Distinct values => largest and smallest slices are unique.
    values = rng.sample(range(5, 96), n)
    return {"type": "pie", "labels": labels, "values": values}


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    labels, values = spec["labels"], spec["values"]
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    wedges, _ = ax.pie(
        values,
        labels=labels,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops={"linewidth": 1.5, "edgecolor": INK},
        textprops={"fontsize": 10, "color": INK},
    )
    total = sum(values)
    for wedge, value in zip(wedges, values):
        angle = math.radians((wedge.theta1 + wedge.theta2) / 2)
        x, y = 0.68 * math.cos(angle), 0.68 * math.sin(angle)
        ax.text(x, y, str(value), ha="center", va="center",
                fontsize=11, fontweight="bold", color="white")
    ax.set_title(f"Music Survey (total {total})", fontsize=13,
                 color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    labels = spec["labels"]
    largest = gt.pie_largest(spec)

    if difficulty == "easy":
        smallest = gt.pie_smallest(spec)
        return [
            question("Which slice is the largest?", "direct", largest),
            question("Which slice is the smallest?", "mc", smallest, labels),
        ]

    if difficulty == "medium":
        big, small = sorted(rng.sample(labels, 2), key=lambda lab: -gt.pie_value(spec, lab))
        return [
            question(f"How much bigger is the {big} slice than the {small} slice?",
                     "number", gt.pie_difference(spec, big, small)),
            question(f"What is the value of the {largest} slice?", "number",
                     gt.pie_value(spec, largest)),
        ]

    # hard
    a = largest
    others = [lab for lab in labels if lab != a]
    b, c = rng.sample(others, 2)
    return [
        question(f"Are the {b} and {c} slices together larger than the {a} slice?",
                 "bool", gt.pie_combined_larger(spec, a, b, c)),
        question(f"What percentage of the total is the {a} slice?", "number",
                 gt.pie_percent(spec, a), None, tolerance=0.5),
    ]
