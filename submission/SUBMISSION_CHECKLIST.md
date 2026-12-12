# Submission checklist - VisioBench AI (Innodata AI Hackathon)

Work through this top to bottom on submission day. Never claim something that
has not actually run.

## 1. Code

- [ ] `cd backend` and run `..\.venv\Scripts\python.exe -m pytest tests -q` - all green.
- [ ] Run `..\.venv\Scripts\python.exe dryrun_phase2.py` (21 category/difficulty combos).
- [ ] Run `..\.venv\Scripts\python.exe dryrun_phase3.py` (API flow end to end).
- [ ] Run `..\.venv\Scripts\python.exe dryrun_phase7.py` while `start_dev.ps1` is running.
- [ ] Confirm `.env`, `*.db`, `generated_tasks/*` and `harbor_adapter/out/` are in `.gitignore`
      and absent from `git status`.

## 2. Benchmark run

- [x] Start the app: `.\start_dev.ps1`.
- [x] Run a real benchmark (for example 10 tasks per category) evaluated with Gemini.
      Requires `GEMINI_API_KEY` in `.env`.
      **Done 2026-12-12: 2 x 7 categories = 14 tasks, medium, `gemini-3.8-flash`,
      14/14 correct, 0 errors, 100% accuracy (see `benchmark_results.md`).**
- [x] Save the numbers (accuracy per category/difficulty/model) into this folder as
      `benchmark_results.md`.
- [ ] If the Gemini call cannot be run, run it with `model_name = "mock"` and label the
      numbers **mocked** in every table. Never present mocked numbers as model results.
      (Not needed - the real run succeeded.)

## 3. Screenshots

- [ ] Dashboard with the real numbers.
- [ ] Generate Tasks showing freshly generated images.
- [ ] Evaluate showing a revealed ground truth.
- [ ] Analytics with accuracy bars.

## 4. README

- [ ] Uses the screenshots from step 3.
- [x] States the Harbor status word for word:
      **"Harbor export validated against Harbor 0.28.0 (lint clean, oracle reward 1.000)."**
- [ ] States which results are real and which are mocked.

## 5. Prototype brief

- [ ] Exactly 1024 characters - count it in code:
      `(Get-Content brief.txt -Raw).Length`

## 6. Deck and demo

- [ ] 8-10 slides, exported to PDF, under 5 MB.
- [ ] 3-5 minute demo recorded from `DEMO_SCRIPT.md`.

## 7. GitHub

- [ ] Create the repo, push, and confirm `.env` and the database are not in it.
- [ ] Ask before cloning, committing or pushing anything.

## 8. Harbor

- [x] Re-check every `task.toml` field against the official documentation
      (docs.harborframework.com, `schema_version = "1.4"`).
- [x] Run one exported package (`harbor_adapter/out/<category>_<id>`) through a real
      Harbor install and record the outcome here:

      ```
      date: 2026-12-07
      harbor version: 0.28.0 (pip), Docker 29.10.1
      result: VALIDATED - `harbor lint` zero findings; two tasks run end-to-end
              with the oracle agent, both mean reward 1.000, 0 exceptions:
              counting_0471 (number) -> jobs/2026-12-07__11-55-00
              geometry_0475 (mc)     -> jobs/2026-12-07__11-58-17
      ```

- [ ] Email the organisers the open question and file the reply:

      ```
      date sent:
      reply:
      ```

## 9. Hack2Skill

- [ ] Fill the form **last**, using only links that already exist.
