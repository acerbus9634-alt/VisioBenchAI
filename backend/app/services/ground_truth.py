"""Ground-truth answer functions.

Every function takes a spec (a plain dict produced by a generator) and
returns the answer as a string. Pure functions only: no randomness, no I/O,
no model calls. The image is drawn from the spec, the answer is computed
from the same spec - Gemini never touches the answer (blueprint section 1).
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

GEOMETRY_SIDES = {
    "triangle": 3,
    "square": 4,
    "rectangle": 4,
    "pentagon": 5,
    "hexagon": 6,
    "heptagon": 7,
    "octagon": 8,
}


def num(value, decimals: int = 0) -> str:
    """Format a number the way it is stored as ground truth."""
    v = round(float(value), decimals)
    if decimals == 0:
        return str(int(v))
    text = f"{v:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def unique_max_index(values) -> int:
    """Index of the maximum. Specs guarantee a unique max (no ties)."""
    best = 0
    for i, v in enumerate(values):
        if v > values[best]:
            best = i
    return best


def unique_min_index(values) -> int:
    best = 0
    for i, v in enumerate(values):
        if v < values[best]:
            best = i
    return best


# ---------------------------------------------------------------------------
# bar
# ---------------------------------------------------------------------------

def bar_highest(spec) -> str:
    return spec["categories"][unique_max_index(spec["values"])]


def bar_lowest(spec) -> str:
    return spec["categories"][unique_min_index(spec["values"])]


def bar_value(spec, category: str) -> int:
    return spec["values"][spec["categories"].index(category)]


def bar_difference(spec, a: str, b: str) -> int:
    return abs(bar_value(spec, a) - bar_value(spec, b))


def bar_total(spec) -> int:
    return sum(spec["values"])


def bar_percent_of_total(spec) -> str:
    total = sum(spec["values"])
    pct = max(spec["values"]) / total * 100
    return num(pct, 1)


# ---------------------------------------------------------------------------
# pie
# ---------------------------------------------------------------------------

def pie_largest(spec) -> str:
    return spec["labels"][unique_max_index(spec["values"])]


def pie_smallest(spec) -> str:
    return spec["labels"][unique_min_index(spec["values"])]


def pie_value(spec, label: str) -> int:
    return spec["values"][spec["labels"].index(label)]


def pie_difference(spec, a: str, b: str) -> int:
    return abs(pie_value(spec, a) - pie_value(spec, b))


def pie_combined_larger(spec, a: str, b: str, c: str) -> str:
    """Are b and c together larger than a?"""
    return "true" if pie_value(spec, b) + pie_value(spec, c) > pie_value(spec, a) else "false"


def pie_percent(spec, label: str) -> str:
    total = sum(spec["values"])
    return num(pie_value(spec, label) / total * 100, 1)


# ---------------------------------------------------------------------------
# line
# ---------------------------------------------------------------------------

def line_value(spec, point: int) -> int:
    """point is 1-based (the label shown on the chart)."""
    return spec["points"][point - 1]


def line_trend(spec) -> str:
    return "rising" if spec["points"][-1] > spec["points"][0] else "falling"


def line_highest_value(spec) -> int:
    return spec["points"][unique_max_index(spec["points"])]


def line_drop_sizes(spec) -> list[int]:
    pts = spec["points"]
    return [pts[i] - pts[i + 1] for i in range(len(pts) - 1)]


def line_biggest_drop(spec) -> int:
    return max(line_drop_sizes(spec))


def line_biggest_drop_step(spec) -> str:
    """'3 to 4' meaning the drop between point 3 and point 4 (1-based labels)."""
    drops = line_drop_sizes(spec)
    i = unique_max_index(drops) + 1
    return f"{i} to {i + 1}"


# ---------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------

def geometry_sides(spec, shape: str) -> int:
    return GEOMETRY_SIDES[shape]


def geometry_most_sides(spec) -> str:
    sides = [GEOMETRY_SIDES[s] for s in spec["shapes"]]
    return spec["shapes"][unique_max_index(sides)]


def geometry_fewest_sides(spec) -> str:
    sides = [GEOMETRY_SIDES[s] for s in spec["shapes"]]
    return spec["shapes"][unique_min_index(sides)]


def geometry_total_sides(spec) -> int:
    return sum(GEOMETRY_SIDES[s] for s in spec["shapes"])


def geometry_count_more_than(spec, minimum: int) -> int:
    return sum(1 for s in spec["shapes"] if GEOMETRY_SIDES[s] > minimum)


# ---------------------------------------------------------------------------
# counting
# ---------------------------------------------------------------------------

def count_items(spec, color: str | None = None, shape: str | None = None) -> int:
    n = 0
    for item in spec["items"]:
        if color is not None and item["color"] != color:
            continue
        if shape is not None and item["shape"] != shape:
            continue
        n += 1
    return n


def count_difference(spec, key_a, key_b) -> int:
    """key_* is a (color, shape) pair; either part may be None = any."""
    ca, sa = key_a
    cb, sb = key_b
    return count_items(spec, ca, sa) - count_items(spec, cb, sb)


def count_not_triangles(spec) -> int:
    return count_items(spec) - count_items(spec, shape="triangle")


def count_colors_used(spec) -> int:
    return len({item["color"] for item in spec["items"]})


# ---------------------------------------------------------------------------
# spatial
# ---------------------------------------------------------------------------

def _point(spec, name: str) -> dict:
    return next(o for o in spec["objects"] if o["name"] == name)


def spatial_leftmost(spec) -> str:
    return min(spec["objects"], key=lambda o: o["x"])["name"]


def spatial_rightmost(spec) -> str:
    return max(spec["objects"], key=lambda o: o["x"])["name"]


def spatial_above(spec, a: str, b: str) -> str:
    return "true" if _point(spec, a)["y"] > _point(spec, b)["y"] else "false"


def spatial_distance(spec, name: str) -> float:
    p = _point(spec, name)
    return ((p["x"] - 0.5) ** 2 + (p["y"] - 0.5) ** 2) ** 0.5


def spatial_closest_to_center(spec) -> str:
    return min(spec["objects"], key=lambda o: spatial_distance(spec, o["name"]))["name"]


def spatial_closer(spec, a: str, b: str) -> str:
    return "true" if spatial_distance(spec, a) < spatial_distance(spec, b) else "false"


# ---------------------------------------------------------------------------
# table
# ---------------------------------------------------------------------------

def table_cell(spec, row: int, col: int) -> int:
    """row and col are 1-based."""
    return spec["values"][row - 1][col - 1]


def table_row_total(spec, row: int) -> int:
    return sum(spec["values"][row - 1])


def table_row_totals(spec) -> list[int]:
    return [sum(r) for r in spec["values"]]


def table_row_with_largest_total(spec) -> str:
    totals = table_row_totals(spec)
    return spec["rows"][unique_max_index(totals)]


def table_column_averages(spec) -> list[float]:
    nrows = len(spec["rows"])
    ncols = len(spec["columns"])
    return [sum(spec["values"][r][c] for r in range(nrows)) / nrows for c in range(ncols)]


def table_column_average(spec, col: int) -> str:
    averages = table_column_averages(spec)
    return num(averages[col - 1], 1)


def table_column_with_largest_average(spec) -> str:
    return spec["columns"][unique_max_index(table_column_averages(spec))]
