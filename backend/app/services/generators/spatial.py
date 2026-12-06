"""Spatial reasoning generator: named objects at known positions."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .. import ground_truth as gt
from .base import INK, PALETTE, SpecRejected, question

CATEGORY = "spatial"

NAMES = ["star", "circle", "square", "triangle", "diamond"]
MARKERS = {"star": "*", "circle": "o", "square": "s", "triangle": "^", "diamond": "D"}
SIZES = {"easy": 3, "medium": 4, "hard": 5}


def _too_close(objects, min_dist: float) -> bool:
    for i in range(len(objects)):
        for j in range(i + 1, len(objects)):
            dx = objects[i]["x"] - objects[j]["x"]
            dy = objects[i]["y"] - objects[j]["y"]
            if (dx * dx + dy * dy) ** 0.5 < min_dist:
                return True
    return False


def make_spec(rng: random.Random, difficulty: str) -> dict:
    n = SIZES[difficulty]
    for _ in range(600):
        names = rng.sample(NAMES, n)
        objects = [
            {"name": nm,
             "x": round(rng.uniform(0.12, 0.88), 4),
             "y": round(rng.uniform(0.12, 0.88), 4)}
            for nm in names
        ]
        xs = [o["x"] for o in objects]
        ys = [o["y"] for o in objects]
        dists = [gt.spatial_distance({"objects": objects}, o["name"]) for o in objects]
        if (
            len(set(xs)) == n                      # unique leftmost/rightmost
            and len(set(ys)) == n                  # unique above/below
            and len({round(d, 6) for d in dists}) == n  # unique closest-to-centre
            and not _too_close(objects, 0.22)      # no overlapping labels
        ):
            return {"type": "spatial", "objects": objects}
    raise SpecRejected(f"{CATEGORY}: no unambiguous spec after 600 tries")


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    objects = spec["objects"]

    fig, ax = plt.subplots(figsize=(6, 6), dpi=100)
    ax.set_aspect("equal")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.axvline(0.5, color=INK, alpha=0.25, linewidth=1)
    ax.axhline(0.5, color=INK, alpha=0.25, linewidth=1)
    ax.plot([0.5], [0.5], marker="+", color=INK, markersize=12, zorder=4)

    for i, obj in enumerate(objects):
        color = PALETTE[i % len(PALETTE)]
        ax.scatter([obj["x"]], [obj["y"]], s=700, marker=MARKERS[obj["name"]],
                   c=color, edgecolors=INK, linewidths=1.4, zorder=3)
        ax.annotate(obj["name"], (obj["x"], obj["y"]), textcoords="offset points",
                    xytext=(0, -26), ha="center", fontsize=11, color=INK)

    ax.set_title("Object Placement (centre marked +)", fontsize=13,
                 color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    objects = spec["objects"]
    names = [o["name"] for o in objects]

    if difficulty == "easy":
        return [
            question("Which object is leftmost?", "direct", gt.spatial_leftmost(spec)),
            question("Which object is rightmost?", "direct", gt.spatial_rightmost(spec)),
        ]

    if difficulty == "medium":
        a, b = rng.sample(names, 2)
        return [
            question(f"Is the {a} above the {b}?", "bool",
                     gt.spatial_above(spec, a, b)),
            question("Which object is rightmost?", "mc", gt.spatial_rightmost(spec), names),
        ]

    # hard
    a, b = rng.sample(names, 2)
    return [
        question("Which object is closest to the centre?", "direct",
                 gt.spatial_closest_to_center(spec)),
        question(f"Is the {a} closer to the centre than the {b}?", "bool",
                 gt.spatial_closer(spec, a, b)),
    ]
