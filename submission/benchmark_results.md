# Benchmark results - VisioBench AI

- Date: 2026-12-12 17:49
- Model: **gemini** (`gemini-3.8-flash`) - REAL API calls, not mocked
- Difficulty: medium, size: last 14 stored rows (rebuilt from DB, no API calls)
- Generated: 14 | Evaluated: 14 | Errors (API failures): 0
- **Overall accuracy: 1.0** (14 correct / 14)

## Per category

| Category | Correct | Evaluated | Accuracy |
|---|---|---|---|
| bar | 2 | 2 | 100.0% |
| pie | 2 | 2 | 100.0% |
| line | 2 | 2 | 100.0% |
| geometry | 2 | 2 | 100.0% |
| counting | 2 | 2 | 100.0% |
| spatial | 2 | 2 | 100.0% |
| table | 2 | 2 | 100.0% |

## Notes

- Ground truth comes from the spec-derived Python engine, never from Gemini.
- Evaluator rules: blueprint section 6 (trim/exact/tolerance/letter-or-text/bool/conflict).
- Errors are Google API failures (quota/overload) and are excluded from accuracy.
