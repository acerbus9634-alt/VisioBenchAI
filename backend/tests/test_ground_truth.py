"""Ground truth: hand-built specs with known answers."""

from app.services import ground_truth as gt


# --- helpers ---------------------------------------------------------------

def test_num_formats_integers_and_decimals():
    assert gt.num(40.0, 1) == "40"
    assert gt.num(35.67, 1) == "35.7"
    assert gt.num(7) == "7"


# --- bar -------------------------------------------------------------------

BAR = {"type": "bar", "categories": ["Apples", "Pears", "Plums"], "values": [40, 10, 50]}


def test_bar_answers():
    assert gt.bar_highest(BAR) == "Plums"
    assert gt.bar_lowest(BAR) == "Pears"
    assert gt.bar_value(BAR, "Apples") == 40
    assert gt.bar_difference(BAR, "Apples", "Pears") == 30
    assert gt.bar_total(BAR) == 100
    assert gt.bar_percent_of_total(BAR) == "50"


# --- pie -------------------------------------------------------------------

PIE = {"type": "pie", "labels": ["Rock", "Pop", "Jazz"], "values": [50, 40, 10]}


def test_pie_answers():
    assert gt.pie_largest(PIE) == "Rock"
    assert gt.pie_smallest(PIE) == "Jazz"
    assert gt.pie_difference(PIE, "Rock", "Pop") == 10
    assert gt.pie_combined_larger(PIE, "Rock", "Pop", "Jazz") == "false"  # 40+10 vs 50
    assert gt.pie_combined_larger(PIE, "Pop", "Rock", "Jazz") == "true"   # 50+10 vs 40
    assert gt.pie_percent(PIE, "Rock") == "50"


# --- line ------------------------------------------------------------------

LINE = {"type": "line", "points": [10, 30, 5], "labels": ["1", "2", "3"]}


def test_line_answers():
    assert gt.line_value(LINE, 2) == 30
    assert gt.line_trend(LINE) == "falling"     # 10 -> 5
    assert gt.line_highest_value(LINE) == 30
    assert gt.line_drop_sizes(LINE) == [-20, 25]
    assert gt.line_biggest_drop(LINE) == 25
    assert gt.line_biggest_drop_step(LINE) == "2 to 3"


# --- geometry --------------------------------------------------------------

GEO = {"type": "geometry", "shapes": ["triangle", "hexagon", "square"]}


def test_geometry_answers():
    assert gt.geometry_sides(GEO, "hexagon") == 6
    assert gt.geometry_most_sides(GEO) == "hexagon"
    assert gt.geometry_fewest_sides(GEO) == "triangle"
    assert gt.geometry_total_sides(GEO) == 13
    assert gt.geometry_count_more_than(GEO, 3) == 2  # hexagon (6) and square (4)


# --- counting --------------------------------------------------------------

COUNT = {"type": "counting", "items": [
    {"shape": "circle", "color": "red", "x": 0.2, "y": 0.2},
    {"shape": "circle", "color": "red", "x": 0.4, "y": 0.4},
    {"shape": "square", "color": "blue", "x": 0.6, "y": 0.6},
    {"shape": "triangle", "color": "red", "x": 0.8, "y": 0.8},
]}


def test_counting_answers():
    assert gt.count_items(COUNT) == 4
    assert gt.count_items(COUNT, color="red") == 3
    assert gt.count_items(COUNT, color="red", shape="circle") == 2
    assert gt.count_difference(COUNT, ("red", "circle"), ("blue", "square")) == 1
    assert gt.count_not_triangles(COUNT) == 3
    assert gt.count_colors_used(COUNT) == 2


# --- spatial ---------------------------------------------------------------

SPATIAL = {"type": "spatial", "objects": [
    {"name": "star", "x": 0.2, "y": 0.8},
    {"name": "square", "x": 0.7, "y": 0.3},
    {"name": "circle", "x": 0.55, "y": 0.55},
]}


def test_spatial_answers():
    assert gt.spatial_leftmost(SPATIAL) == "star"
    assert gt.spatial_rightmost(SPATIAL) == "square"
    assert gt.spatial_above(SPATIAL, "star", "square") == "true"
    assert gt.spatial_above(SPATIAL, "square", "star") == "false"
    assert gt.spatial_closest_to_center(SPATIAL) == "circle"


# --- table -----------------------------------------------------------------

TABLE = {
    "type": "table",
    "rows": ["Ana", "Ben"],
    "columns": ["Jan", "Feb"],
    "values": [[10, 20], [40, 5]],
}


def test_table_answers():
    assert gt.table_cell(TABLE, 1, 2) == 20
    assert gt.table_row_total(TABLE, 1) == 30
    assert gt.table_row_totals(TABLE) == [30, 45]
    assert gt.table_row_with_largest_total(TABLE) == "Ben"
    assert gt.table_column_averages(TABLE) == [25.0, 12.5]
    assert gt.table_column_average(TABLE, 2) == "12.5"
    assert gt.table_column_with_largest_average(TABLE) == "Jan"
