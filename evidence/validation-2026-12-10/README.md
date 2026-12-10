# Evidence — validation suite calibration and production check, 10 December 2026

See [Step 18, addendum 2](../../docs/en/18-driver-verification.md) and the
[validation suite](../../scripts/validation/README.md). Model: Qwen4-35B-A3B
abliterated `UD-Q4_K_M` on the MI50.

| Path | What |
|---|---|
| `numeric/summary.txt` | `test-backend-ops` (MUL_MAT, MUL_MAT_ID; IQ4_XS, IQ4_NL, Q5_K) on Mesa 24.2.8 (`sistema`) and 26.3.2 (`privato`), integer dot on (`accesa`) and off (`spenta`) |
| `numeric/*.txt` | full outputs (ANSI colours stripped) |
| `suite-live/` | `validate.py` reports in the Collaudo bench, integer dot on: Mesa 24.2.8 → RED, Mesa 26.3.2 → GREEN |
| `production/process-checks.txt` | live process checks after the update: loaded driver and libdrm, environment, GTT/VRAM, context |
| `production/qwen4-production-false-alarm.*` | first production run: RED caused by the suite's own rule (correct 278 with a "243 − 35 = 208" note) |
| `production/qwen4-production-green.*` | second run after fixing the rule: GREEN, 7/7 |
