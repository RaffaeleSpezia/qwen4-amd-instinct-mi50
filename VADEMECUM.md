# Vademecum — Qwen4-35B-A3B on an AMD Instinct MI50

**The essential procedure for a correct installation**, without the story of how we
got here. For that, see the [step-by-step documentation](docs/en/INDEX.md).

Expected result: **~37 tokens/s decode**, a configured context of 1,048,576 tokens,
and numerically correct answers.

---

## 0. Prerequisites

| Requirement | Reference value | Note |
|---|---|---|
| GPU | AMD Instinct MI50 32 GiB (Vega 20, `gfx906`) | Radeon Pro VII is the same card |
| System RAM | **≥ 64 GiB** | the KV cache lives there (25 GiB at native context); the reference server has 168 |
| Driver | **Mesa RADV ≥ 25.2.8 recommended** | **24.2.8 miscomputes IQ4_XS on the integer-dot path** (needs `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`); fixed in 25.2.8+ — [Step 18](docs/en/18-driver-verification.md) |
| Vulkan SDK | 1.4.363.0 | needed only to build (`glslc`) |
| Kernel | ≥ 6.11 | reference: 6.11.0-29 |
| Disk space | ~40 GB | Q4 weights + projector |

> ⚠️ **If your CPU lacks AVX2** (e.g. Xeon E5 v2), **no prebuilt llama.cpp binary
> will work**, including the gfx906 forks. You must build with
> `-DGGML_AVX2=OFF -DGGML_FMA=OFF`.

---

## 1. Download and verify the weights

```
SC117/Qwen4-35B-A3B-abliterated-UD-GGUF  @  e37cb4dda0a125f1c3e62d882235c7513ee670f6
```

Required files (**`UD-Q4_K_M`** quantization):

| File | Bytes | SHA-256 |
|---|---:|---|
| `…UD-Q4_K_M-00001-of-00002.gguf` | 23,664,328,800 | `2289d497f1037acc3880248f80f426b38cbde6ffaac2a7ca833c2c031b4c053b` |
| `…UD-Q4_K_M-00002-of-00002.gguf` | 11,520,258,240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `mmproj-BF16.gguf` | 902,822,144 | `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e` |

**Verify the hashes before going further.** An interrupted download produces symptoms
identical to a bug.

> **Do not use Q5.** With 43.2 GB of weights alone plus 25 GiB of cache it does not
> fit on this card: in testing, no Q5 profile ever reached the end.

---

## 2. Build llama.cpp with the Vulkan backend

Reference commit: **`74e7f44`** (first `qwen4exp` support).

### 2a. Apply the gfx906 patches — all three

In order, against a clean source tree:

```bash
# 1. MXFP4 shared-memory table as 32-bit (Vega/RADV loses byte-wide stores)
patch -p1 < patches/vulkan-mxfp4-vega-shared32.patch

# 2. the same fix for IQ4_NL/IQ4_XS — AFTER the previous one
patch -p1 < patches/vulkan-iq4nl-vega-shared32.patch

# 3. KV cache allocated in GPU-addressable system RAM
patch -p1 < patches/vulkan-mapped-kv.patch
```

The first two concern the **correctness** of the dequantization kernels: without
them the backend reads corrupted prompts (relative error ≈ 1.0 for n > 8, i.e. the
entire prefill). The third is the **optimization** that takes you from 3 to 37
tokens/s.

### 2b. Build

```bash
sdk=/path/to/VulkanSDK/1.4.363.0/x86_64
export VULKAN_SDK="$sdk" PATH="$sdk/bin:$PATH" LD_LIBRARY_PATH="$sdk/lib"

cmake -S . -B build-vulkan -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF \
  -DCMAKE_PREFIX_PATH="$sdk" \
  -DVulkan_GLSLC_EXECUTABLE="$sdk/bin/glslc" \
  -DVulkan_INCLUDE_DIR="$sdk/include" \
  -DVulkan_LIBRARY=/lib/x86_64-linux-gnu/libvulkan.so.1 \
  -DSPIRV-Headers_DIR="$sdk/share/cmake/SPIRV-Headers" \
  -DGGML_NATIVE=ON -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF

cmake --build build-vulkan --target llama-server -j12
```

Adjust `-DGGML_AVX2`/`-DGGML_FMA` to your CPU. `glslc` must come from the SDK; the
runtime loader stays the system one.

### 2c. Check the binary starts

```bash
build-vulkan/bin/llama-server --help > /dev/null && echo "build OK"
sha256sum build-vulkan/bin/libggml-vulkan.so.*
```

---

## 3. Start the server

```bash
export HSA_OVERRIDE_GFX_VERSION=9.0.6
export HIP_VISIBLE_DEVICES=0
export HSA_ENABLE_SDMA=0
# Mesa < 25: radeon_icd.x86_64.json — Mesa >= 25: radeon_icd.json (check: ls /usr/share/vulkan/icd.d/)
export VK_ICD_FILENAMES=$(ls /usr/share/vulkan/icd.d/radeon_icd*.json | head -1)

# the three variables that matter — they do three DIFFERENT things
export GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1   # correctness on Mesa 24.x (without: wrong answers); optional on Mesa >= 25.2.8
export GGML_VK_MAPPED_KV=1                     # speed       (without: ~3 tok/s)
export GGML_VK_ALLOW_SYSMEM_FALLBACK=1         # survival    (without: OOM)

llama-server \
  --model  /path/Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00001-of-00002.gguf \
  --mmproj /path/mmproj-BF16.gguf \
  --alias  qwen4-35b-a3b-abliterated \
  --host 127.0.0.1 --port 18081 \
  --device Vulkan0 \
  --n-gpu-layers all \
  --ctx-size 0 --fit off \
  --parallel -1 --kv-unified --cont-batching \
  --cache-prompt --cache-ram -1 \
  --cache-type-k f16 --cache-type-v f16 \
  --flash-attn on \
  --ubatch-size 32 \
  -ot per_layer_token_embd=CPU \
  --no-mmproj-offload \
  --jinja \
  --predict -1 --timeout -1 --no-context-shift \
  --reasoning auto --reasoning-effort high \
  --reasoning-budget -1 --reasoning-preserve \
  --seed 42 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 \
  --load-mode none --lazy-mode off \
  --metrics --slots
```

### The three variables, plainly

| Variable | Does | If missing |
|---|---|---|
| `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` | fixes IQ4_XS products, wrong by **68-72%** on gfx906 **with Mesa 24.2.8** (driver bug, fixed in Mesa ≥ 25.2.8) | on Mesa 24.x the model **changes the meaning of sentences**; on Mesa ≥ 25.2.8 it can be left out (faster prefill) |
| `GGML_VK_MAPPED_KV=1` | puts the KV cache in system RAM | **3.36 instead of 37.59 tok/s** |
| `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` | permits allocations outside VRAM | the process dies |

> ⚠️ `GGML_VK_MAPPED_KV` is checked by **presence**, not value: even `=0`
> **enables** it. To disable it you must `unset` it.

### The indispensable arguments, and why

| Argument | Why |
|---|---|
| `-ot per_layer_token_embd=CPU` | moves ~10.73 GiB of PLE table out of VRAM. **Without this it will not start.** |
| `--ctx-size 0 --fit off` | native context, and the server will not shrink it on its own |
| `--flash-attn on` | makes native-context KV tractable |
| `--ubatch-size 32` | at microbatch 1 the answer changes for the worse |
| `--cache-type-k/v f16` | declared cache precision |
| `--no-mmproj-offload` | the vision projector takes no VRAM |
| `--predict -1 --timeout -1` | no truncated answers |
| `--cache-prompt --cache-ram -1` | prefix reuse: essential beyond 32k tokens |

---

## 4. Verify the installation — 4 mandatory checks

### 4.1 The KV cache is in system RAM

**Two** lines must appear in the startup log:

```
ggml_vulkan: mapped KV in system RAM: 20480.00 MiB
ggml_vulkan: mapped KV in system RAM:  5120.00 MiB
```

20,480 MiB = attention, 5,120 MiB = Qwen4's sparse-attention index. **If you do not
see both, the patch is not active** and speed will be ~3 tokens/s.

### 4.2 Context and generation cap

```bash
curl -s localhost:18081/props | jq '.default_generation_settings
  | {n_ctx, n_predict: .params.n_predict}'
# expected: { "n_ctx": 1048576, "n_predict": -1 }
```

### 4.3 The numerical fix is active in the process

```bash
pid=$(pgrep -f 'llama-server.*qwen4')
tr '\0' '\n' < /proc/$pid/environ | grep GGML_VK
# all three must be there
```

### 4.4 The correctness test — the warehouse problem

```bash
curl -s localhost:18081/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model":"qwen4-35b-a3b-abliterated","seed":42,"temperature":1.0,
  "messages":[{"role":"user","content":"Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35. Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo."}]
}' | jq -r '.choices[0].message.content'
```

The Italian prompt is deliberate: it is the sentence that exposes the bug. It means
*"A warehouse receives 17 crates of 23 items. It sells 148 items and buys back 35 of
them. Compute the final stock, show the steps and verify with a second
calculation."*

| Answer | Meaning |
|---|---|
| **278** | ✅ Installation correct. |
| **243** | ❌ `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` is not active. The model is reading the partitive «ne» as a negation. |
| text in Friulian / marked dialect | ❌ Same problem. |

This single test covers the installation's most insidious bug: an error that **makes
no noise** — the steps are coherent, the total is wrong.

---

## 5. Expected performance

| Workload | Prompt | Decode |
|---|---:|---:|
| Short arithmetic | 70 tokens | **37.6 tok/s** |
| Code generation | 77 tokens | **33.3 tok/s** |
| Long-text retrieval | 15,940 tokens | **31.9 tok/s** (prefill 182 tok/s) |
| Follow-up with 32k cached | 33,028 tokens | **30.1 tok/s** |
| Follow-up with 64k cached | 65,575 tokens | **27.5 tok/s** |
| Follow-up with 128k cached | 131,334 tokens | **23.3 tok/s** |

**Cold read** (the cost to plan for):

| Tokens | Time | Rate |
|---:|---:|---:|
| 32,768 | 3.47 min | 157.2 tok/s |
| 65,536 | 8.92 min | 122.4 tok/s |
| 131,072 | **23.75 min** | 92.0 tok/s |

Prefix reuse works: the second turn on a 128k document needs **88 tokens of fresh
prefill, 1.75 s**, not 24 minutes. Paying the read once and then conversing is the
correct usage pattern.

Runner load: **~240 s** cold, **~54 s** with the files still in page cache.

---

## 6. Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| **~3 tok/s** | `GGML_VK_MAPPED_KV` missing, or the wrong library loaded | look for the two `mapped KV in system RAM` lines; check where `libggml-vulkan.so` comes from |
| **Answer 243 instead of 278**, or dialect drift | integer dot product active **on Mesa 24.x** | upgrade to Mesa ≥ 25.2.8, or `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` |
| **`no devices` / `invalid device: Vulkan0`** after a Mesa upgrade | `VK_ICD_FILENAMES` still points to `radeon_icd.x86_64.json`, renamed `radeon_icd.json` in Mesa 25 | point it to the existing file |
| **Dialect text or foreign words** | (a) integer path active; (b) known model defect | check (a) first with the warehouse test; if 278 is correct, see [open questions](docs/en/16-open-questions.md) |
| **Dies on the first prefill** | out of memory | you need `-ot per_layer_token_embd=CPU`, `--no-mmproj-offload`, `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` |
| **`failed to allocate compute pp buffers`** | microbatch too large | use 32, not 128 |
| **Prompts read as garbage** | the MXFP4/IQ4_NL patches are missing | reapply the patches from step 2a |
| **HTTP 200 and zero text** | the server died after the header | check the kernel log for `segfault` |
| **Different answers at the same seed** | normal | the seed is not enough: also record concurrent load, cache, backend, microbatch |

Messages that **prove nothing**:

- `offloaded 42/42 layers to GPU` — appears at both 3 and 37 tokens/s;
- `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` present — it was active in the slow case too;
- `GGML_VK_MAPPED_KV=0` — **enables** the patch, it does not disable it.

---

## 7. What this installation does **not** guarantee

Know this before putting it in production:

- **Italian is not perfect.** After the fix, foreign-language intrusions remain in 4
  answers out of 5 across a five-task sample («lacapacity di deflusso», «la bozza
  describe», «receivedi»). This is a **known Qwen4 defect**, documented also on an
  RTX 5080, on the official BF16/FP8 checkpoint and with greedy decoding: it does
  not depend on the MI50. [Details](docs/en/16-open-questions.md)
- A **semantic error** can remain on delicate rewordings: in testing it turned "not
  before Friday" into "by Friday", inverting the constraint. The output-head
  measurement gives that token **98.73%** probability with arithmetic correct to
  10⁻⁶: it is neither a runtime nor a sampling problem.
  [Details](docs/en/14-final-head-and-rocm-crosscheck.md)
- **Vision was not evaluated.** The projector is loaded but untested.
- **The full window was not exercised**: the longest measured prompt is 131,072
  tokens, about 12.5% of the configured million.
- **The MTP head is off** (`speculative: none`). It exists in the GGUF but must be
  measured separately.
- **Generated code needs review**: in testing the implementation was correct (3,000
  comparison operations passed) but the **tests the model wrote** contained a syntax
  error and an inconsistent expectation.
- **ROCm is not a ready alternative** for this model: in testing the best profile
  managed 0.66 tokens/s, and on the IT05 case the server died with a `segfault` in
  `librocblas.so.5.2.70200`.
