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

Raw outputs: `prova-mesa2632-*.out`.

## Addendum 2 — the validation suite, calibrated, and the production check

The method of this repository became a [validation suite](../../scripts/validation/README.md).
Before trusting it, both of its levels were calibrated on the known fault.

**Level 1, numeric.** llama.cpp's `test-backend-ops` was built from the
production sources (`74e7f44` with the same patches). It compares `MUL_MAT`
and `MUL_MAT_ID` on Vulkan against the CPU, for the three weight formats of
the Qwen4 `UD-Q4_K_M` file:
- IQ4_XS: expert `gate`/`up`;
- Q5_K: expert `down`;
- IQ4_NL: the per-layer embedding table.

| Mesa | integer dot | passed | IQ4_XS failures | IQ4_NL failures | Q5_K failures |
|---|---|---:|---:|---:|---:|
| 24.2.8 | on | 148 / 259 | **73** | **38** | 0 |
| 24.2.8 | off | 221 / 259 | 0 | **38** | 0 |
| 26.3.2 | on | **259 / 259** | 0 | 0 | 0 |
| 26.3.2 | off | **259 / 259** | 0 | 0 | 0 |

The failures are gross: normalized error ≈ 1, i.e. completely wrong outputs.
This confirms Step 10 on a different instrument. On Mesa 24.2.8, IQ4_XS is
wrong only on the integer path, and disabling it fixes IQ4_XS.

It also adds a new fact: **on Mesa 24.2.8 IQ4_NL is wrong even with integer
dot off**. In this setup Qwen4's IQ4_NL table runs on the CPU
(`-ot per_layer_token_embd=CPU`), so production was not affected. Anyone who
moves that table to the GPU on Mesa 24.x would be, which is one more reason
to use Mesa ≥ 25.2.8.

**Level 2, meaning, live.** The suite sends 6 questions with one checkable
answer and a 29k-token needle. It was run in the Collaudo bench with integer
dot **on**:

| Mesa | Verdict | What it saw |
|---|---|---|
| 24.2.8 | 🔴 RED | warehouse in dialect («operaziuni», «calcolauni», «manera», «Sotrazione», «corrispònduni»); and a **new** question, *«Ho 40 mele. Ne mangio 5, ne regalo 12… e poi ne compro altre 9»*, answered **14 instead of 32**, explained as *«"Ne" pareci esser "minus" (töj) in li calcol»*: the partitive read as a minus sign, on a question the model had never been asked |
| 26.3.2 | 🟢 GREEN | 7 / 7 |

**Production check.** This was run after the driver update on the server.
Qwen4 was started exactly as the gateway starts it. Checks on the live
process:
- private RADV 26.3.2 and libdrm 2.4.134 mapped in the process;
- integer dot off;
- GTT 25.47 GiB, i.e. the KV is in system RAM;
- `n_ctx` 1,048,576.

Then the full suite.

- **The first run came back RED, and the suite was wrong.** The answer was a
  correct **278**. In a closing note, though, the model wrote *«if instead
  the warehouse gave away 35 more, it would be 243 − 35 = 208»*. The suite's
  "known wrong answer" rule fired on any 243 after the last 278. The rule
  was changed: a known wrong value now counts only when the right final
  answer is missing. That production answer was added to `calibrate.py` as
  a case that must pass.
- **Second run: 🟢 GREEN, 7 / 7.** Decode was 37–38 tok/s on the short
  questions and 30.6 tok/s on the 29k-token needle.

The false alarm is itself the Step 17 lesson: *a red test can be right about
the fact and wrong about the culprit*. Here the fact was a 243 in the text.
The culprit was the test, not the model.

Evidence: [`evidence/validation-2026-12-10/`](../../evidence/validation-2026-12-10/):
- `numeric/`: full `test-backend-ops` output;
- `suite-live/`: RED and GREEN reports;
- `production/`: process checks, the false alarm and the green run.
