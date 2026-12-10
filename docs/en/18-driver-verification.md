# Step 18 — It was the driver: Mesa RADV 24.2.8, fixed in 25.2.8 and later

*Added 10 December 2026.*

> **Short version.** The IQ4_XS miscomputation on the integer-dot path
> ([Step 10](10-the-numerical-cause.md)) is a bug of **Mesa RADV 24.2.8** on
> gfx906. With **Mesa 25.2.8** and **26.3.1** the same llama.cpp build gives
> correct answers with integer dot **on**. If you can, **use Mesa ≥ 25.2.8**.
> Keep `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` only if you are stuck on Mesa
> 24.x.

## Why this check was made

The finding was reported upstream as
[ggml-org/llama.cpp#34142](https://github.com/ggml-org/llama.cpp/issues/34142).
Another user reproduced it on a Radeon Pro VII, which is also Vega 20 / gfx906.
The Vulkan maintainer could not reproduce it on the same card with
`Mesa 27.0.0-devel`, using Unsloth's `UD-IQ4_XS` of the base model. That left
two possible explanations:

1. something specific to the abliterated file used here (SC117, `UD-Q4_K_M`);
2. a driver bug that had already been fixed.

## Method

To keep production untouched, everything ran in **Collaudo**, a Docker test
bench on the same server. Collaudo rebuilds **the production llama.cpp build
byte-for-byte from source**, on top of a chosen Mesa:

- llama.cpp `74e7f44`, with the IQ4 shader fix from
  [Step 4](04-building-llama-cpp.md) and `mapped-kv.patch`;
- Vulkan SDK 1.4.363.0 (`glslc`).

Only the Mesa userspace driver changes between variants. Kernel, `amdgpu` and
the card are shared with the host.

| Variant | Mesa RADV | Origin |
|---|---|---|
| `controllo` | **24.2.8** (`1ubuntu1~24.10.1`) | Ubuntu 24.10: identical to production |
| `ubuntu2404` | **25.2.8** (`0ubuntu0.24.04.5`) | Ubuntu 24.04 updates |
| `stabile` | **26.3.1** (`kisak3`) | PPA kisak-mesa |

**Models:**
- this repository's file: `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF`,
  `UD-Q4_K_M`;
- Unsloth's original `UD-IQ4_XS`. Its shard 1 has SHA-256
  `9ac1d6d207656af457571f7acd06896f0af1a71c40cd14ea1c99d2c1d2bd1832`. Its
  shard 2 is byte-identical to SC117's (`419b9385…`).

**Requests** were sent with `temperature 0` and `seed 42`. Each model was run
twice, once with integer dot **off** and once **on**. Server settings:

- runtime: `GGML_VK_MAPPED_KV=1`, `GGML_VK_ALLOW_SYSMEM_FALLBACK=1`,
  `--device Vulkan0`;
- cache and batching: `-ot per_layer_token_embd=CPU`, `--flash-attn on`,
  `--ubatch-size 32`;
- context and reasoning: `--ctx-size 16384` (reduced for speed) and
  `--reasoning off`.

The two prompts were:

- **warehouse** (Italian; the test from [VADEMECUM](../../VADEMECUM.md) §4.4):
  correct answer **278**;
- **store** (English; the reproduction posted in the issue): correct answer
  **243**.

**Calibration.** The `controllo` variant reproduces the production host
exactly: the same answers, including the same dialect drift. That is what makes
the other two variants comparable.

## Results

| Mesa | Model | Integer dot **off** | Integer dot **on** |
|---|---|---|---|
| 24.2.8 (host, production build) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ⚠️ 278 · 243, but the Italian **drifts into dialect** («operaziuni», «usciuti», «corrispònduni») |
| 24.2.8 (host, production build) | Unsloth UD-IQ4_XS | ✅ 278 · ✅ 243 | ❌ **broken**: loops on *"The user's request is a complex task…"*; echoes the English question without answering |
| 24.2.8 (Collaudo `controllo`) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ⚠️ same dialect drift as the host |
| 24.2.8 (Collaudo `controllo`) | Unsloth UD-IQ4_XS | ✅ 278 · ✅ 243 | ❌ same loop and echo as the host |
| **25.2.8** (Collaudo `ubuntu2404`) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243, clean Italian |
| **25.2.8** (Collaudo `ubuntu2404`) | Unsloth UD-IQ4_XS | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243 |
| **26.3.1** (Collaudo `stabile`) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243, clean Italian |
| **26.3.1** (Collaudo `stabile`) | Unsloth UD-IQ4_XS | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243 |
| **26.3.1** (private driver on the **host**, production binary) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243, clean Italian, decode 40.5 tok/s |

Dialect markers in the integer-dot-on answers: 5 with Mesa 24.2.8, **0** with
25.2.8 and 26.3.1.

### What this rules out

- **Not the abliterated file.** Unsloth's original IQ4_XS fails *harder* than
  SC117's on Mesa 24.2.8.
- **Not llama.cpp.** The same source and the same patches are correct on Mesa
  ≥ 25.2.8. The targeted change proposed in the issue (dropping the int-dot
  `MUL_MAT_ID` IQ4_XS pipelines) is not needed with a current driver.
- **The maintainer was right.** This was a driver bug, already fixed.

We could not confirm the report of the bug persisting on Mesa 25.3.6. Here
25.2.8 is already correct. Before trusting a driver version, check which Vulkan
ICD is actually loaded. Since Mesa 25 the RADV manifest is called
`radeon_icd.json` instead of `radeon_icd.x86_64.json`. A
`VK_ICD_FILENAMES=…/radeon_icd.x86_64.json` left over from an older setup
either fails ("no devices") or points at a different driver than you think.

### Speed

All numbers below are in tokens per second, at context 16k.

| Mesa | Integer dot | Prefill, warehouse | Decode, warehouse |
|---|---|---:|---:|
| 24.2.8 | off (production) | 29.1 | 40.1 |
| 26.3.1 | off | 24.7 | 39.7 |
| 26.3.1 | **on** | **40.9** | 39.4 |

With a fixed driver, integer dot can be turned back on. It speeds up prompt
processing on these short prompts, while decode is unchanged. Prefill on long
prompts was not measured here.

## Limits of this check

- It uses two short prompts, at context 16k. It is not the FP64 projection
  trace of [Step 10](10-the-numerical-cause.md). Repeating that trace on Mesa
  ≥ 25.2.8 is the definitive check, and it has not been done yet.
- The Mesa range in which the fix landed is between 24.2.8 and 25.2.8. The
  exact commit was not bisected.
- Mesa 27.0-devel (the maintainer's version) was not tested here: the oibaf
  PPA currently publishes no packages.

## Evidence

[`evidence/driver-2026-12-10/`](../../evidence/driver-2026-12-10/): the full
output of every run, with the driver versions and build hashes printed by the
container.

## Addendum — Mesa 26.3.2 and the full production configuration

The same day, the latest stable Mesa, **26.3.2** (released 9 December 2026),
was built in Collaudo from the official tarball. Its GPG signature (Dylan
Baker) was verified. Only RADV was built, without LLVM, on top of libdrm
2.4.134, which was also built from its signed tarball (Simon Ser): Mesa
26.3.2 needs libdrm ≥ 2.4.133.

**Short tests** (both models, integer dot off and on): all correct, no
dialect.

**Full production configuration** of qwen4, i.e. the exact command line the
production provider generates:
- 1,048,576-token context, KV mapped into system RAM, reasoning high;
- GTT shows 25.6 GiB = 20,480 + 5,120 MiB of mapped KV.

| Check | int-dot off | int-dot on |
|---|---|---|
| warehouse | ✅ 278 | ✅ 278 |
| 29,147-token needle-in-a-haystack prompt | ✅ found | ✅ found |
| prefill on the long prompt | 198 tok/s | 187 tok/s |
| decode on the long prompt | 30.4 tok/s | 30.5 tok/s |
| decode on the short prompt | 37.5 tok/s | 37.2 tok/s |

On long prompts integer dot brings no speed gain.

**Other Vulkan models on the same server.** These were run on the host with
the production binaries. The only change was the private Mesa 26.3.2
selected via `VK_ICD_FILENAMES`. `llama-bench` numbers, pp512 / tg128 in
tok/s:

| Model | Mesa 24.2.8 | Mesa 26.3.2 |
|---|---|---|
| gemma-4-31B Q5_K_M | 133 / 19.5 | 142 / **21.5** |
| Inkling-2-Mini IQ4_NL | 404 / 18.9 | 441 / **16.9** |

Answers were correct with both drivers. Decode on Inkling is about 10 %
slower with the newer driver.

Raw outputs: `prova-mesa2632-*.out`, `prova-host-vulkan-26.3.2.out`,
`bench-host-vulkan-26.3.2.out`.
