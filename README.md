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

- Phases 1-10 implemented and dry-run verified in this repository
  (154 pytest tests green).
- **Real Gemini benchmark (2026-12-12): 14/14 correct, 100% accuracy** on
  medium difficulty across all 7 categories, 0 API errors - real
  `gemini-3.8-flash` calls, not mocked. Numbers in
  `submission/benchmark_results.md`.
- **Harbor export validated (2026-12-07, re-verified 2026-12-16).**
  `harbor lint` reports zero findings against Harbor 0.28.0, and exported
  tasks (`number` and `mc` formats) ran end-to-end with the oracle agent:
  **4/4 runs, reward 1.000 each, 0 exceptions**
  (`jobs/2026-12-07__*`, `jobs/2026-12-16__*`).
- **Live Gemini call recorded (2026-12-16):** correct answer in 22s,
  engine-verified - see `submission/VALIDATION_LOG.md` for the commands and
  results of every check.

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

## Deploy (Render)

`render.yaml` pins the build/start commands (the app lives in `backend/`, so
the root `main.py` shim makes Render's default `uvicorn main:app` work):

- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health: `/api/health`
- Set `GEMINI_API_KEY` in the Render dashboard (never committed); `GEMINI_MODEL`
  defaults to `gemini-3.8-flash`.

`start_dev.cmd` is a double-click launcher that bypasses the PowerShell
execution policy and frees a busy port 8000.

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
│   ├── tests/              pytest suite (154 tests)
│   ├── dryrun_phase2.py    generators end-to-end check
│   ├── dryrun_phase3.py    API flow end-to-end check
│   ├── dryrun_phase7.py    31 HTTP smoke checks (server must be running)
│   └── run_real_benchmark.py   real Gemini benchmark -> submission/
├── frontend/               index.html, style.css, app.js (plain, no build step)
├── harbor_adapter/         export.py + README.md (validated, see its README)
├── generated_tasks/        images (git-ignored, reproducible from seeds)
├── submission/             SUBMISSION_CHECKLIST.md, VALIDATION_LOG.md,
│                           benchmark_results.md
├── main.py                 Render entrypoint shim (uvicorn main:app)
├── render.yaml             Render blueprint (build/start/health/env)
├── start_dev.ps1           dev launcher (frees busy port)
├── start_dev.cmd           double-click launcher (bypasses PS policy)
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

## Verification record

Everything below actually ran; commands and raw outputs live in the repo:

- **Tests:** 154/154 pytest green (`backend/tests`).
- **Dry runs:** phase 2 (21 generator combos), phase 3 (API flow), phase 7
  (31 live HTTP checks incl. Harbor package export) - all pass.
- **Real benchmark:** `submission/benchmark_results.md` - 14/14 correct,
  100% on medium, 0 errors, per-category table included. Rebuild any time with
  `python backend/run_real_benchmark.py --from-db` (no quota used).
- **Harbor:** `harbor lint` clean + oracle runs at reward 1.000 (Dec 7 and
  Dec 16) - evidence in `jobs/2026-12-07__*`, `jobs/2026-12-16__*`.
- **Live Gemini call:** `submission/VALIDATION_LOG.md` - real answer,
  engine-verified, with latency and exact commands.
- **Mocked vs real:** `mock` replies are always prefixed `[MOCKED RESPONSE]`;
  only `gemini` results are presented as model results, and every table names
  the model it used.
