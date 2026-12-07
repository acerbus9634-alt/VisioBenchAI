# harbor_adapter

Exports finished VisioBench tasks into the Harbor task format so they can be
run as containerised benchmarks.

## Status

**Harbor export validated against a live Harbor install (harbor 0.28.0,
2026-12-07).** `harbor lint` reports zero findings, and two packages ran
end-to-end with the oracle agent - mean reward 1.000, 0 exceptions:

```bash
harbor lint harbor_adapter/out/counting_0471                       # clean
harbor run --path harbor_adapter/out/counting_0471 -a oracle -n 1  # reward 1.0
harbor run --path harbor_adapter/out/geometry_0475  -a oracle -n 1  # reward 1.0
```

Fields used (from the official docs, `schema_version = "1.4"`):
`[task]`, `[metadata]`, `[verifier]` (with `environment_mode = "separate"`),
`[agent]`, `[environment]`, top-level `artifacts = ["/app/answer.txt"]`,
plus the `tests/test.sh` -> `/logs/verifier/reward.txt` reward contract.

## Layout produced

```
out/<category>_<id>/
├── task.toml              # config + metadata (no answer in the instruction)
├── instruction.md         # "write your answer to /app/answer.txt"
├── environment/
│   ├── Dockerfile         # python:3.12-slim, image at /app/image.png
│   └── image.png
├── tests/test.sh          # grades /app/answer.txt, writes reward.txt (0 or 1)
└── solution/solve.sh      # oracle answer from the Python engine
```

The expected answer inside `tests/test.sh` comes from the same Python engine
that produced the image and the database row - never from a model.

## Usage

```powershell
# from the project root, after generating tasks through the API
..\..\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, '.'); from harbor_adapter.export import export_from_db; print(export_from_db(1))"
```

or from Python:

```python
from harbor_adapter.export import export_task
export_task(task_dict, "harbor_adapter/out")
```
