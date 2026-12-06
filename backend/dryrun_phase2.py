"""Dry run for Phase 2: generators + ground truth + evaluator.

For every category and difficulty:
  * same seed  -> identical spec
  * same spec  -> identical image bytes
  * questions() -> well formed
  * the ground truth answer always passes the evaluator (self-consistency)
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import random

from app.services.evaluator import evaluate
from app.services.generators import CATEGORIES, get_generator

FAILURES = []


def check(condition, message):
    if not condition:
        FAILURES.append(message)
        print(f"  FAIL: {message}")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="visio_dryrun2_"))
    print(f"[phase 2] images -> {tmp}")

    for category in CATEGORIES:
        gen = get_generator(category)
        for difficulty in ("easy", "medium", "hard"):
            seed = 12345
            spec_a = gen.make_spec(random.Random(seed), difficulty)
            spec_b = gen.make_spec(random.Random(seed), difficulty)
            check(spec_a == spec_b, f"{category}/{difficulty}: spec not deterministic")

            img1 = tmp / f"{category}_{difficulty}_1.png"
            img2 = tmp / f"{category}_{difficulty}_2.png"
            gen.render(spec_a, img1)
            gen.render(spec_b, img2)
            check(img1.exists() and img1.stat().st_size > 0,
                  f"{category}/{difficulty}: image missing/empty")
            check(img1.read_bytes() == img2.read_bytes(),
                  f"{category}/{difficulty}: image bytes differ for same spec")

            qs = gen.questions(spec_a, difficulty, random.Random(seed + 1))
            check(len(qs) > 0, f"{category}/{difficulty}: no questions")
            for q in qs:
                label = f"{category}/{difficulty}: '{q['question'][:45]}'"
                check(q["format"] in {"direct", "number", "mc", "bool"},
                      f"{label}: bad format {q['format']}")
                check(q["ground_truth"] not in (None, ""), f"{label}: empty ground truth")
                if q["format"] == "mc":
                    check(q["options"] and len(q["options"]) >= 3,
                          f"{label}: mc needs >=3 options")
                    check(q["ground_truth"] in q["options"],
                          f"{label}: ground truth not in options")
                # Self-consistency: the true answer must satisfy the evaluator.
                ok = evaluate(q["format"], q["ground_truth"], q["ground_truth"],
                              q["options"], q["tolerance"])
                check(ok, f"{label}: ground truth fails own evaluator "
                          f"(format={q['format']}, gt={q['ground_truth']!r})")

            # Ambiguity spot-checks: unique max/min in every bar/pie/line/table spec.
            if category == "bar":
                check(len(set(spec_a["values"])) == len(spec_a["values"]),
                      "bar: tied values")
            if category == "pie":
                check(len(set(spec_a["values"])) == len(spec_a["values"]),
                      "pie: tied values")
            if category == "line":
                drops = [p - spec_a["points"][i + 1] for i, p in enumerate(spec_a["points"][:-1])]
                check(max(drops) > 0 and drops.count(max(drops)) == 1,
                      "line: ambiguous biggest drop")
            if category == "table":
                totals = [sum(r) for r in spec_a["values"]]
                check(len(set(totals)) == len(totals), "table: tied row totals")

        # Repeated questions should not all be identical (variety check).
        spec = gen.make_spec(random.Random(7), "medium")
        variants = {
            tuple(q["question"] for q in gen.questions(spec, "medium", random.Random(s)))
            for s in range(12)
        }
        check(len(variants) > 1, f"{category}: questions never vary")

    n = len(CATEGORIES) * 3
    if FAILURES:
        print(f"[phase 2] FAILED - {len(FAILURES)} problem(s) across {n} combos")
        return 1
    print(f"[phase 2] OK - all {n} category/difficulty combos passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
