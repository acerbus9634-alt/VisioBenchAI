"""Table generator: rows of numbers, lookup and aggregation questions."""

from __future__ import annotations

import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .. import ground_truth as gt
from .base import INK, PALETTE, SpecRejected, question

CATEGORY = "table"

ROWS_POOL = ["Ana", "Ben", "Cleo", "Dario", "Elif", "Farid", "Gia", "Hugo"]
COLS_POOL = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
SIZES = {"easy": (3, 3), "medium": (4, 4), "hard": (5, 5)}


def make_spec(rng: random.Random, difficulty: str) -> dict:
    nrows, ncols = SIZES[difficulty]
    rows = rng.sample(ROWS_POOL, nrows)
    columns = rng.sample(COLS_POOL, ncols)
    for _ in range(400):
        flat = rng.sample(range(10, 100), nrows * ncols)  # all cells distinct
        values = [flat[i * ncols:(i + 1) * ncols] for i in range(nrows)]
        row_totals = [sum(r) for r in values]
        col_avgs = [sum(values[r][c] for r in range(nrows)) / nrows for c in range(ncols)]
        # Unique totals and averages => "highest" and "largest" are unambiguous.
        if (len(set(row_totals)) == nrows
                and len({round(a, 6) for a in col_avgs}) == ncols):
            return {"type": "table", "rows": rows, "columns": columns, "values": values}
    raise SpecRejected(f"{CATEGORY}: no unambiguous spec after 400 tries")


def render(spec: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cell_text = [[str(v) for v in row] for row in spec["values"]]

    fig, ax = plt.subplots(figsize=(6, 3.2), dpi=100)
    ax.axis("off")
    table = ax.table(
        cellText=cell_text,
        rowLabels=spec["rows"],
        colLabels=spec["columns"],
        cellLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.0, 1.6)
    n_rows = len(spec["rows"])
    n_cols = len(spec["columns"])
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor(INK)
        cell.set_linewidth(0.8)
        if r == 0:  # header row
            cell.set_facecolor(PALETTE[0])
            cell.set_text_props(color="white", fontweight="bold")
        elif c == -1:  # row label column
            cell.set_facecolor(PALETTE[1])
            cell.set_text_props(color="white")
        else:
            cell.set_facecolor("#f8fafc" if r % 2 else "white")
    ax.set_title("Team Scores", fontsize=13, color=INK, fontweight="bold", pad=14)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def questions(spec: dict, difficulty: str, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    rows, columns = spec["rows"], spec["columns"]

    if difficulty == "easy":
        r = rng.randint(1, len(rows))
        c = rng.randint(1, len(columns))
        return [
            question(f"What is the value in row '{rows[r - 1]}', "
                     f"column '{columns[c - 1]}'?", "number",
                     gt.table_cell(spec, r, c)),
            question(f"What is the total for row '{rows[r - 1]}'?", "number",
                     gt.table_row_total(spec, r)),
        ]

    if difficulty == "medium":
        r = rng.randint(1, len(rows))
        return [
            question("Which row has the highest total?", "direct",
                     gt.table_row_with_largest_total(spec)),
            question(f"What is the total for row '{rows[r - 1]}'?", "number",
                     gt.table_row_total(spec, r)),
        ]

    # hard
    c = rng.randint(1, len(columns))
    return [
        question("Which column has the largest average?", "direct",
                 gt.table_column_with_largest_average(spec)),
        question(f"What is the average of column '{columns[c - 1]}'?", "number",
                 gt.table_column_average(spec, c), None, tolerance=0.5),
        question("Which row has the highest total?", "mc",
                 gt.table_row_with_largest_total(spec), rows),
    ]
