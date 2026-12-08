# Step 15 — The final production configuration

This is the destination: what runs, with which arguments, in which environment, and
how to verify it is really so.

## The full runner command

Recorded from the real process that passed step 11's verification
(`config/runner-effective.json`):

```bash
/home/lele/ai-provider/runtimes/mi50-vulkan-mapped-kv/llama-server \
  --model   /mnt/raid0/llm/models/qwen4-35b-a3b-abliterated-sc117/UD-Q4_K_M/Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00001-of-00002.gguf \
  --mmproj  /mnt/raid0/llm/models/qwen4-35b-a3b-abliterated-sc117/mmproj-BF16.gguf \
  --alias   qwen4-35b-a3b-abliterated \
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
  --metrics --slots \
  --slot-save-path /mnt/raid0/llm/kv-cache/qwen4-35b-a3b-abliterated/mi50-vulkan-mapped-kv/f16/gpu
```

## The environment

```bash
HSA_OVERRIDE_GFX_VERSION=9.0.6
HIP_VISIBLE_DEVICES=0
HSA_ENABLE_SDMA=0
LD_LIBRARY_PATH=/home/lele/ai-provider/runtimes/mi50-vulkan-mapped-kv
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json
GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1     # step 11 — correctness
GGML_VK_ALLOW_SYSMEM_FALLBACK=1           # step 6  — avoids death by OOM
GGML_VK_MAPPED_KV=1                       # step 7  — speed (11.2×)
```

**The three `GGML_VK_*` variables do three different things and are not
interchangeable.** This is the most likely confusion for anyone reproducing the
work:

| Variable | Purpose | If missing |
|---|---|---|
| `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` | **correctness** of IQ4_XS products | the model changes the meaning of sentences |
| `GGML_VK_MAPPED_KV=1` | **speed**: KV cache in system RAM | ~3 tok/s instead of ~37 |
| `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` | **survival**: allows allocation outside VRAM | the process dies out of memory |

## Why each of these arguments

| Argument | Reason | Step |
|---|---|---|
| `--ctx-size 0 --fit off` | takes the native context (1,048,576) and does **not** let the server shrink it to make the model fit | 0, 3 |
| `--cache-type-k f16 --cache-type-v f16` | no silent precision change; Qwen4's KV stays FP16 | 0 |
| `--flash-attn on` | required to make native-context KV tractable | 3 |
| `--ubatch-size 32` | at microbatch 1 the answer changed (for the worse) | 9 |
| `-ot per_layer_token_embd=CPU` | moves ~10.73 GiB of PLE table out of VRAM | 3 |
| `--no-mmproj-offload` | the BF16 vision projector is not needed for text workloads | 3 |
| `--predict -1 --timeout -1` | a model is not judged on a truncated answer | 0, 1 |
| `--reasoning-effort high --reasoning-preserve` | the requested level, with reasoning kept in history | 0 |
| `--seed 42 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0` | Qwen's official *thinking* recipe; fixed seed for comparing runs | 2, 9 |
| `--cache-prompt --cache-ram -1` | prefix reuse: what makes 128k prompts usable | 13 |
| `--slot-save-path …` | preserves slots across model unloads | — |
| `--no-context-shift` | do not let the context slide unexpectedly | — |

## The catalog entry

```json
"serving": {
  "kv_profile": "f16",
  "kv_device": "gpu",
  "speculative": "none",
  "runtime": "mi50-vulkan-mapped-kv",
  "sampling": { "temperature": 1.0, "seed": 42 },
  "vulkan_integer_dot_product": false,
  "persist_slots": true
}
```

The `vulkan_integer_dot_product: false` field is what the provider translates into
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`. `speculative: "none"` keeps the MTP head
present in the GGUF switched off.

Scope of validity declared in the catalog:

> *Q4, full native context configured; arithmetic, coding and 15,940-token
> retrieval on MI50. **Vision not evaluated**.*

[Full catalog entry](../../config/qwen4-catalog-entry.json) ·
[Effective command and environment](../../config/runner-effective.json)

## Hashes to verify

| Object | SHA-256 |
|---|---|
| `libggml-vulkan.so.1.1.1` (mapped-KV runtime) | `7de04b1834eee0b4c80da5fc5edb5f13a8905e11ac244d7d6ff3d92c81446cbb` |
| GGUF shard 1 | `2289d497f1037acc3880248f80f426b38cbde6ffaac2a7ca833c2c031b4c053b` |
| GGUF shard 2 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `mmproj-BF16.gguf` | `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e` |

The modified source file is `ggml/src/ggml-vulkan/ggml-vulkan-buffers.cpp`. The
original build stays in `build-74e7f44/vulkan/bin`, the measured one in
`build-74e7f44/vulkan-mapped-kv/bin`.

## Final performance, all together

| Workload | Prompt | Generated | Decode | Prefill | First text |
|---|---:|---:|---:|---:|---:|
| Arithmetic (quick check) | 70 | 927 | **37.59 tok/s** | 59.0 tok/s | 15.2 s |
| Arithmetic via gateway, corrected profile | 70 | 1,248 | **36.65 tok/s** | — | — |
| Coding (LRU cache + tests) | 77 | 6,124 | **33.33 tok/s** | 63.1 tok/s | 107.4 s |
| Long-text retrieval | 15,940 | 971 | **31.93 tok/s** | 182.4 tok/s | 110.4 s |
| Five Italian tasks | — | 8,335 total | **35.7–38.8** (median 36.4) | — | — |
| Follow-up with 32k cached | 33,028 | 586 | **30.1 tok/s** | 157.2 (cold) | — |
| Follow-up with 64k cached | 65,575+ | — | **27.5 tok/s** | 122.4 (cold) | — |
| Follow-up with 128k cached | 131,334 | 675 | **23.3 tok/s** | 92.0 (cold) | — |

Baseline on the same machine (step 1, Pippo38): 23.52 tokens/s on coding and 21.45
on long text.

Runner load times: **239.71 s** cold, **53.76 s** when the kernel still has the
files in page cache.

## Repeating a test

From the experiment directory, with the gateway running and the MI50 free:

```bash
cd /home/lele/ai-provider/experiments/qwen4-20261206
py=/home/lele/ai-provider/runtimes/api/bin/python
q4=(--quant UD-Q4_K_M --profile gpu --runtime mi50-vulkan
    --vk-system-memory --vk-mapped-kv --host-mmproj --ubatch 32)
GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 "$py" probe.py "${q4[@]}" --screen
```

The command opens `llama-server` on `127.0.0.1:18084`, waits for the model to finish
answering and shuts the process down. If the gateway reports `production_busy`, the
GPU is already assigned: resume when it is free. Without `--screen` it runs the two
application tasks (coding and long text).

Every launch creates a directory under `runs/` with parameters, requests, complete
streams, errors and timings.

### Reading the results

```bash
run=runs/20261206-142335-qwen4-UD-Q4_K_M-gpu

# task, prompt tokens, generated tokens, tok/s, seconds to first text, total seconds
jq -r '.tests[] | [.task, .timings.prompt_n, .timings.predicted_n,
       .timings.predicted_per_second, .first_content_s, .elapsed_s] | @tsv' "$run/result.json"

# the library MUST come from vulkan-mapped-kv/bin
grep -o 'vulkan-mapped-kv/.*libggml-vulkan[^"]*' "$run/libraries.json"

# the two mapped-KV lines and slot initialization
grep -E 'mapped KV in system RAM|KV buffer size|initializing, n_slots' "$run/server.log"

# effective context and generation cap
jq '.default_generation_settings | {n_ctx, n_predict: .params.n_predict}' "$run/props.json"
```

**What must be true:** the library comes from `vulkan-mapped-kv/bin`; the log shows
`mapped KV in system RAM` with the two totals **20,480 and 5,120 MiB**;
`n_ctx = 1048576` and `n_predict = -1`.

[Benchmark harness](../../scripts/probe.py)
