"""Dry run for Phase 3: question generator + adapters + API.

Uses a throwaway database and image directory so nothing real is touched.
Checks the blueprint section 7 rules:
  * health OK
  * generate -> tasks without ground_truth/spec_json
  * 422 on bad input (count > 20, unknown category)
  * image + replay endpoints
  * manual evaluation reveals ground truth only in the evaluation result
  * missing Gemini key -> 400 with a clear message, nothing recorded
  * mock adapter replies are labelled as mocked
  * analytics and benchmark endpoints respond
"""

import os
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="visio_dryrun3_"))
os.environ["VISIOBENCH_DB"] = str(TMP / "dryrun.db")
os.environ["VISIOBENCH_IMAGES_DIR"] = str(TMP / "images")
os.environ.pop("GEMINI_API_KEY", None)

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

FAILURES = []


def check(condition, message):
    if not condition:
        FAILURES.append(message)
        print(f"  FAIL: {message}")


def main():
    with TestClient(app) as client:
        # --- health -------------------------------------------------------
        health = client.get("/api/health")
        check(health.status_code == 200, f"health -> {health.status_code}")
        body = health.json()
        check(body["status"] == "ok", "health status not ok")
        check(body["gemini_key_set"] is False, "expected no gemini key in dry run")

        # --- generate -----------------------------------------------------
        res = client.post("/api/tasks/generate",
                          json={"count": 7, "difficulty": "medium"})
        check(res.status_code == 201, f"generate -> {res.status_code}: {res.text[:200]}")
        tasks = res.json()
        check(len(tasks) == 7, f"expected 7 tasks, got {len(tasks)}")
        check(sorted({t["category"] for t in tasks}) == sorted(
            ["bar", "pie", "line", "geometry", "counting", "spatial", "table"]),
            f"categories wrong: {sorted({t['category'] for t in tasks})}")

        forbidden = {"ground_truth", "spec_json"}
        leaked = forbidden & set().union(*(t.keys() for t in tasks))
        check(not leaked, f"generate response leaks {leaked}")

        # --- bad input ----------------------------------------------------
        res = client.post("/api/tasks/generate", json={"count": 21})
        check(res.status_code == 422, f"count=21 -> {res.status_code} (want 422)")
        res = client.post("/api/tasks/generate",
                          json={"count": 1, "categories": ["nonsense"]})
        check(res.status_code == 422, f"bad category -> {res.status_code} (want 422)")
        res = client.post("/api/tasks/generate", json={"count": 1, "difficulty": "extreme"})
        check(res.status_code == 422, f"bad difficulty -> {res.status_code} (want 422)")

        # --- list / detail never leak -------------------------------------
        res = client.get("/api/tasks")
        check(res.status_code == 200, f"list tasks -> {res.status_code}")
        rows = res.json()
        check(len(rows) >= 7, "expected the generated tasks to persist")
        check(not (forbidden & set(rows[0].keys())), "list response leaks answers")
        tid = rows[0]["id"]
        res = client.get(f"/api/tasks/{tid}")
        check(res.status_code == 200, f"task detail -> {res.status_code}")
        check(not (forbidden & set(res.json().keys())), "detail response leaks answers")
        check(client.get("/api/tasks/999999").status_code == 404, "missing task want 404")

        # --- image + replay ------------------------------------------------
        res = client.get(f"/api/tasks/{tid}/image")
        check(res.status_code == 200, f"image -> {res.status_code}")
        check(res.headers["content-type"].startswith("image/"),
              f"image content-type {res.headers['content-type']}")
        check(res.content[:8] == b"\x89PNG\r\n\x1a\n", "image is not a PNG")

        res = client.get(f"/api/tasks/{tid}/replay")
        check(res.status_code == 200, f"replay -> {res.status_code}")
        replay = res.json()
        check(replay["spec_match"] is True, f"replay spec mismatch: {replay}")
        check(replay["image_match"] is True, f"replay image mismatch: {replay}")

        # --- evaluations: manual ------------------------------------------
        res = client.post("/api/evaluations",
                          json={"task_id": tid, "model_name": "manual"})
        check(res.status_code == 422, f"manual w/o response -> {res.status_code} (want 422)")

        # Ask for the answer through the replay-proof task: fetch ground truth
        # the honest way - via a manual evaluation of a deliberately wrong reply.
        res = client.post("/api/evaluations",
                          json={"task_id": tid, "model_name": "manual",
                                "model_response": "definitely not the answer"})
        check(res.status_code == 200, f"manual eval -> {res.status_code}: {res.text[:200]}")
        ev = res.json()
        check(ev["is_correct"] is False, "wrong manual answer marked correct")
        check(bool(ev["ground_truth"]), "evaluation must reveal ground truth")

        # Now answer correctly using the revealed truth.
        fmt = ev["question_format"]
        correct_reply = ev["ground_truth"]
        res = client.post("/api/evaluations",
                          json={"task_id": tid, "model_name": "manual",
                                "model_response": correct_reply})
        ev2 = res.json()
        check(ev2["is_correct"] is True,
              f"exact truth reply not accepted: fmt={fmt} gt={correct_reply!r} "
              f"reply={ev2['model_response']!r}")

        # --- evaluations: unknown model / missing key ----------------------
        res = client.post("/api/evaluations",
                          json={"task_id": tid, "model_name": "gpt-9000",
                                "model_response": "x"})
        check(res.status_code == 422, f"unknown model -> {res.status_code} (want 422)")

        res = client.post("/api/evaluations",
                          json={"task_id": tid, "model_name": "gemini"})
        check(res.status_code == 400, f"gemini w/o key -> {res.status_code} (want 400)")
        check("GEMINI_API_KEY" in res.json()["detail"], "400 must name the missing key")

        # --- evaluations: mock (labelled) -----------------------------------
        res = client.post("/api/evaluations", json={"task_id": tid, "model_name": "mock"})
        check(res.status_code == 200, f"mock eval -> {res.status_code}: {res.text[:200]}")
        mock_ev = res.json()
        check(mock_ev["model_response"].startswith("[MOCKED"),
              f"mock reply not labelled: {mock_ev['model_response']!r}")
        check(mock_ev["is_correct"] is False or mock_ev["is_correct"] is True,
              "mock eval has no verdict")

        # --- history ---------------------------------------------------------
        res = client.get("/api/evaluations")
        check(res.status_code == 200 and len(res.json()) >= 3,
              f"history -> {res.status_code}, n={len(res.json())}")

        # --- benchmark run with mock -----------------------------------------
        res = client.post("/api/benchmark/run",
                          json={"per_category": 2, "difficulty": "easy",
                                "model_name": "mock"})
        check(res.status_code == 200, f"benchmark -> {res.status_code}: {res.text[:300]}")
        summary = res.json()
        check(summary["generated"] == 14, f"benchmark generated {summary['generated']}")
        check(summary["evaluated"] == 14, f"benchmark evaluated {summary['evaluated']}")

        res = client.post("/api/benchmark/run",
                          json={"per_category": 1, "model_name": "manual"})
        check(res.status_code == 422, f"manual benchmark -> {res.status_code} (want 422)")
        res = client.post("/api/benchmark/run",
                          json={"per_category": 1, "model_name": "gemini"})
        check(res.status_code == 400, f"keyless benchmark -> {res.status_code} (want 400)")

        # --- analytics ---------------------------------------------------------
        res = client.get("/api/analytics")
        check(res.status_code == 200, f"analytics -> {res.status_code}")
        an = res.json()
        check(an["tasks"]["total"] >= 21, f"analytics tasks {an['tasks']['total']}")
        check(an["evaluations"]["total"] >= 4, f"analytics evals {an['evaluations']['total']}")
        check(an["evaluations"]["accuracy"] is not None, "analytics accuracy missing")
        raw_rows = an["evaluations"]["correct"] + an["evaluations"]["incorrect"]
        check(raw_rows + an["evaluations"]["errors"] == an["evaluations"]["total"],
              "analytics counts do not match raw rows")

    if FAILURES:
        print(f"[phase 3] FAILED - {len(FAILURES)} problem(s)")
        return 1
    print("[phase 3] OK - API flow passed end to end")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
