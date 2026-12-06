"""Line chart generator."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .. import ground_truth as gt
from .base import INK, PALETTE, SpecRejected, question

CATEGORY = "line"

SIZES = {"easy": 7, "medium": 8, "hard": 10}


def make_spec(rng: random.Random, difficulty: str) -> dict:
    n = SIZES[difficulty]
    for _ in range(300):
        points = rng.sample(range(10, 96), n)  # distinct => unique max/min
        drops = [points[i] - points[i + 1] for i in range(n - 1)]
        biggest = max(drops)
        # Unambiguous: at least one drop, exactly one biggest drop, a real trend.
        if biggest > 0 and drops.count(biggest) == 1 and points[-1] != points[0]:
            return {
                "type": "line",
                "points": points,
                "labels": [str(i + 1) for i in range(n)],
            }
    raise SpecRejected(f"{CATEGORY}: no unambiguous spec after 300 tries")


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    labels = [int(x) for x in spec["labels"]]
    points = spec["points"]

    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    ax.plot(labels, points, marker="o", color=PALETTE[0], linewidth=2.2,
            markersize=7, markerfacecolor=PALETTE[1], markeredgecolor=INK)
    for x, y in zip(labels, points):
        ax.annotate(str(y), (x, y), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=9, color=INK)
    ax.set_xticks(labels)
    ax.set_ylim(min(points) - 12, max(points) + 16)
    ax.set_xlabel("Point", color=INK)
    ax.set_ylabel("Value", color=INK)
    ax.set_title("Weekly Trend", fontsize=13, color=INK, fontweight="bold")
    ax.grid(linestyle=":", alpha=0.5)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    points = spec["points"]
    n = len(points)

    if difficulty == "easy":
        point = rng.randint(1, n)
        return [
            question(f"What is the value at point {point}?", "number",
                     gt.line_value(spec, point)),
            question("What is the value of the highest point?", "number",
                     gt.line_highest_value(spec)),
        ]

    if difficulty == "medium":
        first, last = points[0], points[-1]
        rising = gt.line_trend(spec) == "rising"
        point = rng.randint(1, n)
        return [
            question(f"The line starts at {first} and ends at {last}. "
                     "Is the overall trend rising? (answer true or false)",
                     "bool", "true" if rising else "false"),
            question(f"What is the value at point {point}?", "number",
                     gt.line_value(spec, point)),
            question("What is the lowest value on the line?", "number", min(points)),
        ]

    # hard
    point = rng.randint(1, n)
    steps = [f"{i} to {i + 1}" for i in range(1, n)]
    return [
        question("What is the size of the biggest drop between two consecutive points?",
                 "number", gt.line_biggest_drop(spec)),
        rng.choice([
            question("Between which two consecutive points does the biggest drop occur? "
                     "(answer like '3 to 4')",
                     "mc", gt.line_biggest_drop_step(spec), steps),
            question(f"What is the value at point {point}?", "number",
                     gt.line_value(spec, point)),
            question("What is the highest value on the line?", "number",
                     gt.line_highest_value(spec)),
        ]),
    ]
