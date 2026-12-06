# harbor_adapter

Exports finished VisioBench tasks into the Harbor task format so they can be
run as containerised benchmarks.

## Status

**Harbor export implemented, structure unit-tested, not yet validated against
a live Harbor install.** Before submission, re-check every `task.toml` field
against the official v0.25.x documentation and run one package end-to-end:

```bash
harbor run --path harbor_adapter/out/bar_0001   # command per current docs
```

Fields currently used (from the public docs, `schema_version = "1.4"`):
`[task]`, `[metadata]`, `[verifier]`, `[agent]`, `[solution]`, `[environment]`,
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
