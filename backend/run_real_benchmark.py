"""Run a real Gemini benchmark and save the numbers to submission/benchmark_results.md.

Usage:
    .venv\\Scripts\\python.exe run_real_benchmark.py [per_category]   # real API calls
    .venv\\Scripts\\python.exe run_real_benchmark.py --from-db [n]    # rebuild report only

Defaults to 2 per category (14 tasks) to stay inside the free-tier quota
(20 requests/day on gemini-3.8-flash). Ground truth always comes from the
Python engine; Gemini only answers. `--from-db` rebuilds the markdown from
stored evaluation rows without calling the API (no quota used).
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission" / "benchmark_results.md"

CATEGORIES = ["bar", "pie", "line", "geometry", "counting", "spatial", "table"]


def collect_from_api(per_category: int) -> dict | None:
    print(f"Running REAL Gemini benchmark: {per_category} x {len(CATEGORIES)} "
          f"= {per_category * len(CATEGORIES)} tasks ...")
    r = httpx.post(
        f"{BASE}/api/benchmark/run",
        json={"model_name": "gemini", "difficulty": "medium",
              "per_category": per_category, "categories": CATEGORIES},
        timeout=1800,
    )
    if r.status_code != 200:
        print(f"FAILED HTTP {r.status_code}: {r.text[:500]}")
        return None
    return r.json()


def collect_from_db(limit: int) -> dict:
    """Rebuild the report from stored rows - no API calls, no quota."""
    sys.path.insert(0, str(ROOT / "backend"))
    from app.database import SessionLocal  # noqa: E402
    from app.models import Evaluation, Task  # noqa: E402

    db = SessionLocal()
    try:
        rows = (db.query(Evaluation, Task)
                .join(Task, Evaluation.task_id == Task.id)
                .filter(Evaluation.model_name == "gemini")
                .order_by(Evaluation.id.desc()).limit(limit).all())
    finally:
        db.close()

    results = [
        {"is_correct": ev.is_correct, "category": t.category}
        for ev, t in rows if ev.is_correct is not None
    ]
    correct = sum(1 for r in results if r["is_correct"])
    return {
        "generated": len(results), "evaluated": len(results),
        "correct": correct, "incorrect": len(results) - correct, "errors": 0,
        "accuracy": round(correct / len(results), 4) if results else None,
        "results": list(reversed(results)),
    }


def write_report(data: dict, source: str, per_category: int | None = None) -> None:
    evaluated = data["evaluated"]
    accuracy = data["accuracy"]
    print(f"evaluated={evaluated} correct={data['correct']} "
          f"incorrect={data['incorrect']} errors={data['errors']} "
          f"accuracy={accuracy}")

    per_cat: dict[str, list[bool]] = {}
    for res in data["results"]:
        if res["is_correct"] is None:
            continue
        cat = res.get("category") or "unknown"
        per_cat.setdefault(cat, []).append(bool(res["is_correct"]))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    size = (f"{per_category} per category" if per_category
            else f"last {evaluated} stored rows")
    lines = [
        "# Benchmark results - VisioBench AI",
        "",
        f"- Date: {now}",
        "- Model: **gemini** (`gemini-3.8-flash`) - REAL API calls, not mocked",
        f"- Difficulty: medium, size: {size} ({source})",
        f"- Generated: {data['generated']} | Evaluated: {evaluated} | "
        f"Errors (API failures): {data['errors']}",
        f"- **Overall accuracy: {accuracy if accuracy is not None else 'n/a'}** "
        f"({data['correct']} correct / {evaluated})",
        "",
        "## Per category",
        "",
        "| Category | Correct | Evaluated | Accuracy |",
        "|---|---|---|---|",
    ]
    for cat in CATEGORIES:
        hits = per_cat.get(cat, [])
        if hits:
            lines.append(f"| {cat} | {sum(hits)} | {len(hits)} | "
                         f"{sum(hits) / len(hits):.1%} |")
        else:
            lines.append(f"| {cat} | - | 0 | - |")
    lines += [
        "",
        "## Notes",
        "",
        "- Ground truth comes from the spec-derived Python engine, never from Gemini.",
        "- Evaluator rules: blueprint section 6 (trim/exact/tolerance/letter-or-text/bool/conflict).",
        "- Errors are Google API failures (quota/overload) and are excluded from accuracy.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"saved: {OUT}")


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] == "--from-db":
        limit = int(args[1]) if len(args) > 1 else 20
        data = collect_from_db(limit)
        if not data["evaluated"]:
            print("no stored gemini evaluations found")
            return 1
        write_report(data, source="rebuilt from DB, no API calls")
        return 0

    per_category = int(args[0]) if args else 2
    data = collect_from_api(per_category)
    if data is None:
        return 1
    write_report(data, source="live API run", per_category=per_category)
    return 0


if __name__ == "__main__":
    sys.exit(main())
