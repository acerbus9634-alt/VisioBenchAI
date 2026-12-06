"""Generators: same seed -> same spec, same spec -> same image bytes,
and every ground-truth answer must pass its own evaluator."""

import random

import pytest

from app.services.evaluator import evaluate
from app.services.generators import CATEGORIES, get_generator
from app.services.generators.base import SpecRejected

DIFFICULTIES = ("easy", "medium", "hard")


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_same_seed_gives_identical_spec(category, difficulty):
    gen = get_generator(category)
    spec_a = gen.make_spec(random.Random(4242), difficulty)
    spec_b = gen.make_spec(random.Random(4242), difficulty)
    assert spec_a == spec_b


@pytest.mark.parametrize("category", CATEGORIES)
def test_same_spec_gives_identical_image_bytes(category, tmp_path):
    gen = get_generator(category)
    spec = gen.make_spec(random.Random(7), "medium")
    img1 = tmp_path / "a.png"
    img2 = tmp_path / "b.png"
    gen.render(spec, img1)
    gen.render(spec, img2)
    assert img1.exists() and img1.stat().st_size > 0
    assert img1.read_bytes() == img2.read_bytes()


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_questions_are_well_formed_and_self_consistent(category, difficulty):
    gen = get_generator(category)
    spec = gen.make_spec(random.Random(99), difficulty)
    questions = gen.questions(spec, difficulty, random.Random(5))
    assert questions, "no questions produced"

    for q in questions:
        where = f"{category}/{difficulty}: {q['question'][:50]}"
        assert q["format"] in {"direct", "number", "mc", "bool"}, where
        assert q["ground_truth"] not in (None, ""), where
        if q["format"] == "mc":
            assert q["options"] and len(q["options"]) >= 3, where
            assert q["ground_truth"] in q["options"], where
        # The true answer must satisfy the evaluator that will grade it.
        assert evaluate(q["format"], q["ground_truth"], q["ground_truth"],
                        q["options"], q["tolerance"]), where


@pytest.mark.parametrize("category", CATEGORIES)
def test_questions_vary_for_the_same_spec(category):
    gen = get_generator(category)
    spec = gen.make_spec(random.Random(3), "medium")
    variants = {
        tuple(q["question"] for q in gen.questions(spec, "medium", random.Random(s)))
        for s in range(12)
    }
    assert len(variants) > 1, "questions never vary for a given spec"


def test_bar_values_never_tie():
    gen = get_generator("bar")
    for seed in range(30):
        spec = gen.make_spec(random.Random(seed), "hard")
        assert len(set(spec["values"])) == len(spec["values"])


def test_pie_values_never_tie():
    gen = get_generator("pie")
    for seed in range(30):
        spec = gen.make_spec(random.Random(seed), "hard")
        assert len(set(spec["values"])) == len(spec["values"])


def test_line_biggest_drop_is_unique():
    gen = get_generator("line")
    for seed in range(30):
        spec = gen.make_spec(random.Random(seed), "hard")
        pts = spec["points"]
        drops = [pts[i] - pts[i + 1] for i in range(len(pts) - 1)]
        assert max(drops) > 0, "line has no drop at all"
        assert drops.count(max(drops)) == 1, "ambiguous biggest drop"
        assert pts[-1] != pts[0], "ambiguous trend"


def test_spatial_positions_are_unambiguous():
    gen = get_generator("spatial")
    for seed in range(30):
        spec = gen.make_spec(random.Random(seed), "hard")
        objs = spec["objects"]
        xs = [o["x"] for o in objs]
        ys = [o["y"] for o in objs]
        dists = [round(((o["x"] - 0.5) ** 2 + (o["y"] - 0.5) ** 2) ** 0.5, 6)
                 for o in objs]
        assert len(set(xs)) == len(objs), "tied leftmost/rightmost"
        assert len(set(ys)) == len(objs), "tied above/below"
        assert len(set(dists)) == len(objs), "tied closest-to-centre"


def test_table_totals_and_averages_never_tie():
    gen = get_generator("table")
    for seed in range(30):
        spec = gen.make_spec(random.Random(seed), "hard")
        totals = [sum(r) for r in spec["values"]]
        assert len(set(totals)) == len(totals), "tied row totals"
        n_rows = len(spec["rows"])
        avgs = [sum(spec["values"][r][c] for r in range(n_rows)) / n_rows
                for c in range(len(spec["columns"]))]
        assert len({round(a, 6) for a in avgs}) == len(avgs), "tied column averages"


def test_geometry_shapes_have_distinct_side_counts():
    gen = get_generator("geometry")
    for seed in range(30):
        spec = gen.make_spec(random.Random(seed), "hard")
        from app.services.ground_truth import GEOMETRY_SIDES
        sides = [GEOMETRY_SIDES[s] for s in spec["shapes"]]
        assert len(set(sides)) == len(sides), "ambiguous most/fewest sides"
