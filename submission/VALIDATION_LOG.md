# Validation log - VisioBench AI

Dated record of live checks. Every entry here actually ran; nothing is simulated.

## 2026-12-16 - Gemini actual call + Harbor package check

### 1. Gemini live call (real API)

| Field | Value |
|---|---|
| Date | 2026-12-16 |
| Model | `gemini-3.8-flash` (configured in `.env`, timeout 150s) |
| Key | set (`gemini_key_set: true`) |
| Latency | **22s** |
| Question shown to model | "What is the difference between Kiwis and Limes?" |
| Model response | `1` |
| Engine ground truth | `1` (hidden from the model, computed from the spec) |
| Verdict | **match - call succeeded end to end** |

Earlier that day: `harbor lint` on both exported packages exited 0 with zero
findings, and the local API server passed `/api/health`.

### 2. Harbor package check (harbor 0.28.0, Docker 29.10.1)

```
harbor lint harbor_adapter/out/counting_0471 harbor_adapter/out/geometry_0475
-> exit 0, no findings
```

Oracle run 1 - `counting_0471` (number format):

```
harbor run -p harbor_adapter/out/counting_0471 -a oracle -n 1
-> trials 1/1, exceptions 0, reward 1.000, runtime 53s, exit 0
   job: jobs/2026-12-16__15-52-51
```

Oracle run 2 - `geometry_0475` (mc format):

```
harbor run -p harbor_adapter/out/geometry_0475 -a oracle -n 1
-> trials 1/1, exceptions 0, reward 1.000, exit 0
   job: jobs/2026-12-16__15-54-33 (finished 15:55:22)
```

### Summary

- Gemini actual call: **PASS** (real answer, correct, engine-verified)
- Harbor lint: **PASS** (0 findings, 2 packages)
- Harbor oracle runs: **2/2 PASS, reward 1.000 each** (number + mc formats)
