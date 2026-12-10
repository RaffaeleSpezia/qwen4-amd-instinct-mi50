# Validation — produzione-qwen4-dopo-astra

**Verdict: RED** — only Italian fails: suspect language handling, but run level 1 before concluding

2026-12-10T14:44:36 · http://127.0.0.1:18081 · temperature 0.0, seed 42

## Level 2 — meaning

| Case | Lang | Result | Issues | Decode tok/s |
|---|---|---|---|---:|
| it-magazzino | it | ❌ | known wrong answer (\b243\b(?![\s\S]*\b278\b)) | 37.0 |
| en-store | en | ✅ |  | 37.8 |
| it-mele | it | ✅ |  | 37.3 |
| en-apples | en | ✅ |  | 37.3 |
| it-treno | it | ✅ |  | 38.3 |
| en-train | en | ✅ |  | 37.3 |
| it-ago-nel-pagliaio | it | ✅ |  | 30.6 |
