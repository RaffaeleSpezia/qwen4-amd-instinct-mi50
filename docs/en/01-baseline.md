# Step 1 — The baseline

Before measuring Qwen4, a yardstick on the **same** machine with the **same**
tasks was needed. Without it, any Qwen4 number would be meaningless: is 20
tokens/s good or terrible? It depends on what the machine did the day before.

## The reference model

The model already in production on the MI50, internally called **pippo38**:
`Q4_K_M` weights, `Q8_0` KV cache, HIP backend on ROCm 7.2, native context 262,144
tokens.

## The three benchmark tasks

The same ones later used on Qwen4 at every step, defined in `scripts/probe.py`:

1. **`screen`** — the warehouse arithmetic problem (70-token prompt). A quick
   check: its answer can be verified by hand.
2. **`coding`** — implement an LRU cache with its tests (77-token prompt).
   Measures a long generation and lets code quality be judged.
3. **`long-context`** — find a specific note inside roughly 16,000 tokens of text.
   Measures prompt reading and fact retrieval.

## The baseline numbers

Measured 6 December 2026, one run per task:

| Task | Tokens generated | Decode | Prefill | Duration |
|---|---:|---:|---:|---:|
| Coding | 7,516 | **23.52 tok/s** | — | 320.6 s |
| Long context (15,970 tokens) | — | **21.45 tok/s** | 229.1 tok/s | — |

Note retrieval succeeded. Hence the operational threshold: **Qwen4 had to exceed
10 tokens/s to be usable at all, and roughly 20 to beat what was already there.**

[Measurement](../../evidence/perf/20261206-103009-pippo38/result.json) ·
[Quality review](../../evidence/perf/20261206-103009-pippo38/review.json)

## A caveat recorded up front

The same study file records a limitation of the machine's historical CPU numbers
(GLM: 4.6 / 5.4 / 4.5 / 1.1 tokens/s depending on NUMA placement and thread count):

> Different model; CPU figures do not predict Qwen4 MoE speed. The old
> `confronto_runtime.py` imposed output caps; affected quality and completion
> results require re-evaluation.

A methodological point that matters: **a benchmark with an output cap does not
measure a model's quality**, because it truncates its reasoning. That is why every
Qwen4 profile runs with `--predict -1` and `--timeout -1`.

## Sources consulted before starting, and why they were set aside

| Source | Recorded assessment |
|---|---|
| `strata-gfx906` (prebuilt binaries) | AVX2 baseline: **incompatible** with these CPUs. A separately checked AVX build would be required. |
| `llama.cpp-rdna-lab` | RDNA-specific kernels, different hardware, altered cache precision. No MI50 performance claim. |
| `MI50-llama.cpp` fork (Martin1701) | Possible later comparison; published context, precision and clock settings differ from this server. |
| llama.cpp `moe-cache.md` (native MoE expert cache) | Already implemented in the installed source; actual Qwen4 HIP support and throughput still needed local validation. |

[Source list and assessment](../../evidence/perf/study.json)
