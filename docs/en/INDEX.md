# Qwen4 on the MI50 — step-by-step documentation

A step-by-step reconstruction of the work done on the server, from the first slow
runs to the production configuration. Each page describes what was done, which
tests were run, what results they gave and which verifications support them —
including the failed attempts, which are the majority.

## The whole route in one line

**0.66 tok/s on ROCm → 3.36 on Vulkan → 37.59 with the KV cache mapped into RAM →
wrong answer in Friulian → two IQ4_XS multiplications wrong by 68% → one
environment variable → correct 278 at 36.65 tok/s.**

## Preparation

| | Step | In short |
|---|---|---|
| 0 | [Hardware, system and constraints](00-hardware-and-system.md) | MI50 32 GiB gfx906, Xeons **without AVX2**, RADV 24.2. Two Vulkan patches already needed before starting. The evaluation rules. |
| 1 | [The baseline](01-baseline.md) | Pippo38: 23.52 tok/s on coding. The bar to beat: 10 minimum, 20 desired. |
| 2 | [Model and integrity](02-model-and-integrity.md) | SC117 `e37cb4d`, Q4 and Q5 verified by SHA-256. The architecture read from the GGUF. Six identity checks. |
| 3 | [Memory budget](03-memory-budget.md) | ~49 GiB required on a 32 GiB card. Why the KV cache is the right thing to move. |
| 4 | [Building llama.cpp](04-building-llama-cpp.md) | Three builds from commit `74e7f44`. The failure caused by a missing `rg`. The gfx906 shader edit. |

## Performance: from slow to optimal

| | Step | In short |
|---|---|---|
| 5 | [ROCm screening](05-rocm-screening.md) | Sixteen profiles, one finished: **0.66 tok/s**. This is where it "ran badly". |
| 6 | [Vulkan, first attempt](06-vulkan-first-attempt.md) | **3.36 tok/s**. VRAM 98% saturated, PCIe bus 0.4% used. The GPU was waiting. |
| 7 | [**KV cache mapped into RAM**](07-mapped-kv-optimization.md) | **37.59 tok/s: 11.2×**, byte-identical answer. The patch, the mechanism, the diagnostics. |

## The Italian problem: from symptom to cause

| | Step | In short |
|---|---|---|
| 8 | [The Italian regression](08-the-italian-regression.md) | «Magnazîn al ricev», **243 instead of 278**. The internal reasoning reveals it: the model believes the input is Friulian and reads «ne» as a negation. |
| 9 | [Ruling out easy causes](09-ruling-out-easy-causes.md) | Files, tokenizer, prompt, temperature, microbatch, MTP: six suspects eliminated. Temperature zero makes it **worse**. |
| 10 | [**The numerical cause**](10-the-numerical-cause.md) | Token-fixed tracing, FP64 reference, `MUL_MAT_ID` isolation: IQ4_XS `gate` and `up` wrong by **67.72%** and **71.67%**, losing half their magnitude. |
| 11 | [The fix and its verification](11-the-fix-and-its-verification.md) | `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`: errors down to 0.00001%, **278** correct, in isolation and on the gateway. What it did **not** fix. |

## Validation after the fix

| | Step | In short |
|---|---|---|
| 12 | [Validating Italian](12-validating-italian.md) | Five tasks, pre-registered protocol and blind evaluation: **15 criteria of 17**, language intrusions in 4 answers of 5. `xhigh` does not cure it. |
| 13 | [The KV cache at 32k, 64k, 128k](13-long-kv-cache.md) | Cold read from 3.5 to 23.75 minutes; decode from 30.1 to 23.3 tok/s; **exact** prefix reuse (88 new tokens). |
| 14 | [The output head and the ROCm cross-check](14-final-head-and-rocm-crosscheck.md) | «entro» at **98.73%** probability, arithmetic correct to 10⁻⁶: the residue **is no longer Vulkan**. ROCm dies in rocBLAS. |

## Conclusions

| | Step | In short |
|---|---|---|
| 15 | [**The final configuration**](15-final-configuration.md) | Full command, environment, catalog, hashes, all performance figures, how to repeat a test. |
| 16 | [Open questions and external corroboration](16-open-questions.md) | The language intrusions are documented on RTX 5080, BF16, FP8 and greedy decoding: **not an MI50 issue**. Seven checks still to do. |
| 17 | [Method and lessons](17-method-and-lessons.md) | The seven rules that worked, the five traps, and why a "linguistic" defect should first be treated as a numerical bug. |
| 18 | [It was the driver](18-driver-verification.md) | Mesa RADV 24.2.8 miscomputes IQ4_XS on the integer-dot path; 25.2.8, 26.3.1 and 26.3.2 are correct with the same build. Use Mesa ≥ 25.2.8. |

**Teaching version of the whole story:** [Lesson](LESSON.md) · **Reusable checks:** [validation suite](../../scripts/validation/README.md)

*Separate from the Qwen4 story:* [Appendix — MI50 and the Mesa driver, for other models](APPENDIX-MI50-OTHER-MODELS.md)

## The two original papers

Written on the server during the work. Italian originals with English translations:

- [**A numerical error in Qwen4's expert projections on an AMD Instinct
  MI50**](../papers/paper-1-numerical-error-en.md) — the root-cause study.
  ([Italian original](../papers/paper-1-errore-numerico-it.md) ·
  [PDF](../papers/paper-1-errore-numerico-it.pdf))
- [**Italian, reasoning and Qwen4's KV cache on the MI50 after the Vulkan
  fix**](../papers/paper-2-italian-kv-cache-en.md) — the applied validation study.
  ([Italian original](../papers/paper-2-italiano-cache-kv-it.md) ·
  [PDF](../papers/paper-2-italiano-cache-kv-it.pdf))

## If you only want to install it

[**The vademecum**](../../VADEMECUM.md) — the essential procedure, without the
story.
