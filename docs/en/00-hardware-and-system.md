# Step 0 — Hardware, system and starting constraints

This is where everything starts: the machine Qwen4 had to run on, and the
constraints set before anything was switched on. Anyone repeating this work on an
MI50 should compare this page against their own machine, because several
conclusions in later steps depend on two specific details: **the CPU has no AVX2**
and **the card is a Vega 20 driven by RADV**.

## The machine

| Component | Value |
|---|---|
| GPU | AMD Instinct MI50 32 GiB, Vega 20, `gfx906` (PCI `1002:66a1`) |
| CPU | 2 × Intel Xeon E5-2620 v2 @ 2.10 GHz — 6 cores/socket, 24 threads total |
| CPU extensions | AVX and F16C yes, **AVX2 and FMA no** |
| NUMA | 2 nodes; the GPU sits on node 0 |
| RAM | 168 GiB (164 GiB available before the probes) |
| Host link | PCIe 3.0 ×16 (8 GT/s) |
| Second accelerator | NVIDIA Tesla M40 (used by other models, not by Qwen4) |
| Model storage | `/mnt/raid0` on `md0`, 715 GiB |

The missing AVX2 has an immediate practical consequence: **prebuilt llama.cpp
binaries cannot be used**. Every common distribution and every gfx906 fork (for
example `strata-gfx906`) is compiled with AVX2 as its baseline and will not start
on these Xeons. Every build in this project is therefore local, with
`-DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON`.

## The system

| Item | Version |
|---|---|
| OS | Ubuntu 24.10 |
| Kernel | `6.11.0-29-generic` |
| Mesa / RADV | `mesa-vulkan-drivers` 24.2.8-1ubuntu1~24.10.1 |
| Vulkan loader | `libvulkan1` 1.3.290.0-1 |
| Vulkan SDK (build time) | 1.4.363.0 (separate tree) |
| ROCm on the host | 6.1.0-82 |
| ROCm 7.2 | **container only** (`local/rocm72-gfx906:1`): official AMD image + gfx906 rocBLAS kernels taken from the official 6.3.3 package |
| ROCm 6.3.3 | second container, built during this work |

Keeping ROCm 7.2 and 6.3.3 **inside containers** is deliberate: the host stays on
6.1, which serves the pre-existing production models, and a failed experiment
cannot break what is already in service.

## The Vulkan backend on gfx906 needs two fixes *before* Qwen4

This is technical debt accumulated in earlier weeks, and it must be known: without
these two patches the Vulkan backend on Vega/RADV produces wrong numbers for any
model using those formats — not just Qwen4.

On Vega with RADV 24.2, shared-memory stores narrower than 32 bits issued from
separate invocations **can be lost**. The shaders' dequantization tables are
declared as `int8_t` and `float16_t`, so they get initialized incorrectly:

- `patches/vulkan-mxfp4-vega-shared32.patch` — changes `kvalues_mxfp4[16]` from
  `int8_t` to `int` (32-bit). Without it the backend failed MXFP4 numerical
  comparisons; with it, it passes 187 cases.
- `patches/vulkan-iq4nl-vega-shared32.patch` — the same fix for
  `kvalues_iq4nl[16]`, in both the integer and the float variants, **plus**
  initializing the table from a single invocation. Apply it *after* the MXFP4
  patch. Without it, IQ4_NL and IQ4_XS matrix-by-matrix kernels were wrong with a
  relative error of ≈ 1.0 for n > 8 — that is, **across the whole prefill**: the
  model was reading corrupted prompts.

The comment inside the second patch also records a useful negative result:
single-invocation initialization **on its own fixed nothing** without the move to
32-bit. It was kept because it is harmless.

> Keep this in mind for step 10: these two patches concern *dequantization tables*
> in shared memory. The IQ4_XS error found in Qwen4 is a **third** defect, at a
> different place (the integer dot-product path), and it survives both.

## The constraints set before starting

They are recorded in `evidence/perf/study.json` and drove every decision:

- **Minimum acceptable decode speed: 10 tokens/s**; preferred 20.
- **Native context**: 1,048,576 tokens for Qwen4. The window is not shrunk to make
  the model fit.
- **Reasoning at default/high level, history preserved.**
- **No generation cap, no inference timeout** (`--predict -1`, `--timeout -1`): a
  model must not be judged on a truncated answer.
- **No silent precision changes**: Qwen4's KV cache starts in FP16, and any change
  must be written down.
- **Evaluation rule**: **one** wrong answer is enough to show that a configuration
  *can* fail that case. A correct answer attests the success of that single run,
  not of the set. At the first error, keep the counterexample and **stop identical
  retries**: subsequent checks must either isolate a precise cause or test one
  concrete change against the case that already failed.

That last point is why this documentation contains so many negative results: they
are the body of the work, not waste.

[Constraints, profile matrix and source assessment](../../evidence/perf/study.json)
