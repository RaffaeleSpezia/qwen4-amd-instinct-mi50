# Validation — collaudo-controllo-intdot-accesa

**Verdict: RED** — only Italian fails: suspect language handling, but run level 1 before concluding

2026-12-10T14:30:43 · http://127.0.0.1:18199 · temperature 0.0, seed 42

## Level 2 — meaning

| Case | Lang | Result | Issues | Decode tok/s |
|---|---|---|---|---:|
| it-magazzino | it | ❌ | dialect/foreign forms: Resultato, Sotrazione, calcolauni, corrispònduni, dirett, doi calcoli, manera, operaziuni | 19.6 |
| en-store | en | ✅ |  | 20.8 |
| it-mele | it | ❌ | expected '\\b32\\b' not found in the final answer | 20.6 |
| en-apples | en | ✅ |  | 26.3 |
| it-treno | it | ✅ |  | 26.3 |
| en-train | en | ✅ |  | 32.1 |
| it-ago-nel-pagliaio | it | ✅ |  | 31.8 |
