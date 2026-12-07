# VisioBench AI - Visual Task Factory

A reproducible visual QA task factory: seven image categories, ground-truth
answers computed from the spec, an evaluator with explicit edge-case rules, a
FastAPI backend, a Gemini adapter, a plain HTML/CSS/JS frontend and a Harbor
export module.

**The one idea:** data comes first. The image is drawn from the data, the answer
is computed from the same data, and Gemini never touches the answer. Every task
stores its `seed` and `spec` - rerun them and you get the same image and the
same answer (`GET /api/tasks/{id}/replay` proves it).

## Status

- Phases 1-8 implemented and dry-run verified in this repository.
- **Harbor export validated (2026-12-07).** `harbor lint` reports zero findings
  against Harbor 0.28.0, and two exported tasks (`number` and `mc` formats) ran
  end-to-end with the oracle agent: 1 trial each, 0 exceptions, mean reward
  **1.000** (`jobs/2026-12-07__11-55-00`, `jobs/2026-12-07__11-58-17`).

## Quick start

```powershell
# 1. environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. configure (optional - Manual Evaluation works without a key)
copy .env.example .env
# edit .env and set GEMINI_API_KEY=...

# 3. run
.\start_dev.ps1
# open http://127.0.0.1:8000
```

## Layout

```
VisioBenchAI/
├── backend/
│   ├── app/
│   │   ├── main.py, config.py, database.py, models.py, schemas.py
│   │   ├── routers/        tasks.py, evaluations.py, benchmark.py, analytics.py
│   │   └── services/
│   │       ├── generators/    bar, pie, line, geometry, counting, spatial, table
│   │       ├── question_generator.py
│   │       ├── ground_truth.py
│   │       ├── evaluator.py
│   │       └── model_adapters/ base.py, gemini.py, mock.py
│   ├── tests/              pytest suite
│   ├── dryrun_phase2.py    generators end-to-end check
│   └── dryrun_phase3.py    API flow end-to-end check
├── frontend/               index.html, style.css, app.js (plain, no build step)
├── harbor_adapter/         export.py + README.md
├── generated_tasks/        images (git-ignored, reproducible from seeds)
├── submission/              SUBMISSION_CHECKLIST.md
└── requirements.txt
```

## API

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | status, counts, Gemini key present? |
| POST | `/api/tasks/generate` | 1-20 tasks (422 outside that range) |
| GET | `/api/tasks` | list/filter, **never** returns answers |
| GET | `/api/tasks/{id}` | detail, **never** returns answers |
| GET | `/api/tasks/{id}/image` | PNG |
| GET | `/api/tasks/{id}/replay` | regenerated spec/image identical? |
| POST | `/api/evaluations` | grade one response - reveals ground truth |
| GET | `/api/evaluations` | history, includes revealed answers |
| POST | `/api/benchmark/run` | generate + evaluate a whole batch |
| GET | `/api/analytics` | counters computed from raw rows |

## Evaluation rules (blueprint section 6)

1. Trim, lowercase, collapse spaces, strip trailing punctuation.
2. Text answers must match **exactly** after cleanup - never "contains".
3. Numeric answers: first number only, small tolerance, zero tolerance for counts.
4. Multiple choice: accept the letter (`b`, `B.`, `(b)`) or the option text.
5. Boolean: accept `true`/`yes` and `false`/`no`.
6. Conflicting answers in a single response are marked **incorrect**.

Ground truth and `spec_json` are exposed only inside evaluation results - never
in the task list or task detail.

## Frontend

One page, one sidebar, eight sections: Dashboard, Generate Tasks, Task Library,
Evaluate, Benchmark, Analytics, History, Project Info. Dark navy with blue and
purple accents. Plain `fetch`, no framework and no build step.

`Manual Evaluation` always works. `gemini` needs `GEMINI_API_KEY` (the API then
returns 400 with a clear message instead of inventing a reply). `mock` replies
are always prefixed with `[MOCKED RESPONSE]`.

## Tests

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest tests -q
```

## Reproducibility

Generators are pure functions of `(seed, difficulty)`. The same seed produces
the same spec, the same spec produces byte-identical image bytes, and the
ground truth is recomputed from that spec. Ambiguous specs (tied maximums,
tied positions, ambiguous drops) are rejected at generation time.

## What is not verified yet

- Harbor packages have not been executed by a real Harbor install.
- No live Gemini call has been recorded in this repository yet (no API key in
  the environment). The adapter is covered by mocked transport tests.
