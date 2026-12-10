# Appendix — MI50 and the Mesa driver: what applies to other models

> **This page is separate from the Qwen4 story.** The rest of this repository
> is about one model, Qwen4-35B-A3B, on the MI50. This appendix collects what
> the same investigation found about **the card and the driver** that is
> useful for **any** model run with llama.cpp on Vulkan on a gfx906 card
> (Instinct MI50/MI60, Radeon VII, Radeon Pro VII). The results for two other
> models are reported only as examples.

🇮🇹 *Italiano: [../it/APPENDICE-MI50-ALTRI-MODELLI.md](../it/APPENDICE-MI50-ALTRI-MODELLI.md)*

## 1. If you use IQ4 weights on Vulkan with Mesa 24.x, your results may be wrong

llama.cpp's `test-backend-ops` compares each operation on the GPU with the CPU.
It was run on `MUL_MAT` and `MUL_MAT_ID`, the matrix multiplications of
ordinary and expert (MoE) layers, for three quantization formats:

| Mesa RADV | integer dot | IQ4_XS | IQ4_NL | Q5_K | passed |
|---|---|---|---|---|---:|
| 24.2.8 | on (default) | ❌ 73 failures | ❌ 38 | ✅ | 148 / 259 |
| 24.2.8 | off (`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`) | ✅ | ❌ **38** | ✅ | 221 / 259 |
| 26.3.2 | on | ✅ | ✅ | ✅ | **259 / 259** |
| 26.3.2 | off | ✅ | ✅ | ✅ | **259 / 259** |

The failures are not small: normalized error ≈ 1, i.e. the output has
nothing to do with the right one.

What this means for any model:
- **IQ4_XS** weights (common in "UD" and imatrix quantizations): wrong on
  Mesa 24.2.8 unless integer dot is disabled.
- **IQ4_NL** weights: wrong on Mesa 24.2.8 **even with integer dot
  disabled**. The environment variable does **not** protect them.
- **Q5_K**: correct.
- **Mesa ≥ 25.2.8 is correct.** The bug was fixed between 24.2.8 and 25.2.8.
  Verified on 25.2.8, 26.3.1 and 26.3.2 (Step 18).

Other formats (Q4_K, Q6_K, Q8_0…) were **not** tested here. Running the
same command on your own setup takes about a minute; see §4.

> **A model can look fine and still be miscomputing.** On Mesa 24.2.8 one of
> the two models below (IQ4_NL) answered both test questions correctly, even
> though `test-backend-ops` shows that its weight format is computed wrongly
> on that driver. Two right answers are not proof. That is why the numeric
> check exists.

## 2. Example: two other models on the same MI50

These were run on the host, with the production binaries (llama.cpp
`8d60873`, `mi50-vulkan` runtime), the system driver 24.2.8 against a private
Mesa 26.3.2. Both models answered the warehouse question (278) and the store
question (243) correctly with both drivers. Speed is from `llama-bench`,
3 repetitions, pp512 / tg128, in tok/s:

| Model | Format | Mesa 24.2.8 | Mesa 26.3.2 | Change |
|---|---|---:|---:|---|
| gemma-4-31B (heretic) | Q5_K_M | 133.3 / 19.5 | 141.8 / **21.4** | prefill +6 %, decode **+10 %** |
| Inkling-2-Mini | IQ4_NL | 404.3 / 18.9 | 443.0 / **16.7** | prefill +9 %, decode **−11 %** |

The 26.3.2 figures were measured twice, before and after installation in
production, and agree within about 1 %. So a newer driver does not speed up every
model: one gained, one lost. For the IQ4_NL model the correctness argument of
§1 still wins, because on Mesa 24.2.8 its format is wrong.

## 3. How to get a recent Mesa without upgrading the whole system

The server runs Ubuntu 24.10, which is out of support, and no PPA ships a
recent Mesa for it. Upgrading the OS would have touched ROCm and CUDA as
well. The approach used instead works for any model:

1. **Build only the AMD Vulkan driver (RADV) from the official sources.**
   Verify the GPG signature of the tarball. Build with `-Dvulkan-drivers=amd
   -Dgallium-drivers= -Dllvm=disabled`, so the result needs no LLVM.
   Mesa 26.3.2 needs **libdrm ≥ 2.4.133**: build libdrm 2.4.134 from its
   signed tarball as well.
2. Copy three files into a private folder: `libvulkan_radeon.so`,
   `libdrm_amdgpu.so.1`, `libdrm.so.2`. That is about 21 MB.
3. Write an ICD manifest pointing to that `libvulkan_radeon.so` with an
   **absolute path**.
4. Start `llama-server` with:
   ```bash
   VK_ICD_FILENAMES=/path/radeon_icd.json \
   LD_LIBRARY_PATH=<llama.cpp libs>:/path/lib  llama-server ...
   ```
   Only that process uses the new driver; the rest of the system keeps the
   old one.
5. Remove any inherited `VK_DRIVER_FILES`. Newer Vulkan loaders give it
   precedence over `VK_ICD_FILENAMES`.
6. Check that it really loaded:
   ```bash
   grep libvulkan_radeon /proc/<pid>/maps
   ```
   The path must be the private one.

Two practical traps:
- **Since Mesa 25 the manifest is called `radeon_icd.json`**, no longer
  `radeon_icd.x86_64.json`. A leftover `VK_ICD_FILENAMES` pointing to the
  old name makes `llama-server` fail with `invalid device: Vulkan0`, or
  silently load a different driver than you think.
- The private libdrm prints `…/libdrm/amdgpu.ids: No such file or
  directory`. It is harmless: that table only holds marketing names.

## 4. Check your own setup in a few minutes

The [validation suite](../../scripts/validation/README.md) is not specific to
Qwen4. With any OpenAI-compatible server:

```bash
# numeric: your GPU vs the CPU, on the quantization formats you use
test-backend-ops test -b Vulkan0 -o MUL_MAT,MUL_MAT_ID -p "type_a=(iq4_xs|iq4_nl|q4_K|q5_K|q6_K)"

# meaning: questions with one checkable answer + dialect / loop / echo detectors
python3 scripts/validation/validate.py --url http://127.0.0.1:8080 --label my-model
```

The meaning level's questions are in Italian with English controls: they
caught the fault here before English did. Their expected answers do not
depend on the model.

## 5. Limits

- One card (MI50, gfx906), one kernel and one llama.cpp source per runtime.
  Other GPUs may behave differently.
- Only three quantization formats were tested numerically.
- The two example models were checked with two questions and `llama-bench`,
  not with a full quality evaluation.

Evidence: [`evidence/other-models-2026-12-10/`](../../evidence/other-models-2026-12-10/)
(example models) ·
[`evidence/validation-2026-12-10/numeric/`](../../evidence/validation-2026-12-10/numeric/)
(`test-backend-ops`).
