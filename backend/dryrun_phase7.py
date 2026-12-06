"""Phase 7 dry run: the whole flow over real HTTP against the running server."""

import sys

import httpx

BASE = "http://127.0.0.1:8000"
FORBIDDEN = {"ground_truth", "spec_json"}
failures = []


def check(label, condition, extra=""):
    print(f"[{'OK ' if condition else 'FAIL'}] {label} {extra}")
    if not condition:
        failures.append(label)


c = httpx.Client(base_url=BASE, timeout=60)

# 1. static frontend
for path in ("/", "/app.js", "/style.css"):
    r = c.get(path)
    check(f"GET {path}", r.status_code == 200 and len(r.content) > 100,
          f"{r.status_code} {len(r.content)} bytes")

html = c.get("/").text
for section in ("dashboard", "generate", "tasks", "evaluate", "benchmark",
                 "analytics", "history", "info"):
    check(f"8 sections: #{section}", f'id="{section}"' in html)

# 2. health
r = c.get("/api/health")
body = r.json()
check("health ok", r.status_code == 200 and body["status"] == "ok", str(body)[:120])
check("seven categories", len(body["categories"]) == 7, str(body["categories"]))

# 3. generate
r = c.post("/api/tasks/generate", json={"count": 7, "difficulty": "medium"})
tasks = r.json()
check("generate 7", r.status_code == 201 and len(tasks) == 7, f"{r.status_code}")
check("generate leaks nothing", not (FORBIDDEN & set(tasks[0].keys())))
check("generate cap 21 -> 422", c.post("/api/tasks/generate", json={"count": 21}).status_code == 422)
check("generate count 0 -> 422", c.post("/api/tasks/generate", json={"count": 0}).status_code == 422)

# 4. list / detail / image / replay
t = c.get("/api/tasks").json()
check("list leaks nothing", not (FORBIDDEN & set(t[0].keys())), f"{len(t)} tasks")
first = t[0]["id"]
check("detail leaks nothing", not (FORBIDDEN & set(c.get(f"/api/tasks/{first}").json().keys())))
img = c.get(f"/api/tasks/{first}/image")
check("image is a png", img.status_code == 200 and img.content[:8] == b"\x89PNG\r\n\x1a\n")
rep = c.get(f"/api/tasks/{first}/replay").json()
check("replay reproduces spec+image", rep["spec_match"] and rep["image_match"], str(rep))

# 5. manual evaluation reveals the truth only here
ev = c.post("/api/evaluations", json={
    "task_id": first, "model_name": "manual", "model_response": "not the answer"})
ev_body = ev.json()
check("manual evaluation recorded", ev.status_code == 200)
check("wrong answer marked incorrect", ev_body["is_correct"] is False)
check("evaluation reveals ground truth", bool(ev_body.get("ground_truth")),
      f"truth={ev_body.get('ground_truth')!r}")

ev2 = c.post("/api/evaluations", json={
    "task_id": first, "model_name": "manual", "model_response": ev_body["ground_truth"]})
check("ground truth grades correct", ev2.json()["is_correct"] is True)

# 6. gemini without key -> 400, nothing recorded
before = len(c.get("/api/evaluations", params={"limit": 200}).json())
r = c.post("/api/evaluations", json={"task_id": first, "model_name": "gemini"})
check("gemini without key -> 400", r.status_code == 400, str(r.json())[:90])
check("gemini failure recorded nothing",
      len(c.get("/api/evaluations", params={"limit": 200}).json()) == before)

# 7. mock evaluation is labelled
r = c.post("/api/evaluations", json={"task_id": first, "model_name": "mock"})
check("mock labelled", r.status_code == 200 and r.json()["model_response"].startswith("[MOCKED"))

# 8. benchmark run
r = c.post("/api/benchmark/run", json={"per_category": 2, "difficulty": "easy",
                                        "model_name": "mock"})
bm = r.json()
check("benchmark ran", r.status_code == 200 and bm["evaluated"] == 14,
      f"status={r.status_code} evaluated={bm.get('evaluated')}")
check("benchmark accuracy present", bm.get("accuracy") is not None, str(bm.get("accuracy")))

# 9. analytics match raw rows
an = c.get("/api/analytics").json()
raw = len(c.get("/api/evaluations", params={"limit": 200}).json())
check("analytics total == raw rows", an["evaluations"]["total"] == raw,
      f"{an['evaluations']['total']} vs {raw}")
check("analytics partitions sum", an["evaluations"]["correct"] + an["evaluations"]["incorrect"]
      + an["evaluations"]["errors"] == an["evaluations"]["total"])

# 10. Harbor export of a real task
sys.path.insert(0, ".")
from harbor_adapter.export import export_from_db  # noqa: E402

folder = export_from_db(first)
needed = ["task.toml", "instruction.md", "environment/Dockerfile",
          "environment/image.png", "tests/test.sh", "solution/solve.sh"]
check("harbor package complete", all((folder / n).exists() for n in needed), str(folder))

print()
print("FAILURES:", failures if failures else "none")
sys.exit(1 if failures else 0)
