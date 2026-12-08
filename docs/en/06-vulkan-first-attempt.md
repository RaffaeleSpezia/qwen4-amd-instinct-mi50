# Step 6 — First move to Vulkan: 3.36 tokens/s, still unusable

After the ROCm screening, the 14:10 decision was "retain Pippo38". One road was
untried: the **Vulkan** backend, with build C from step 4.

## The profile

```
--profile gpu --runtime mi50-vulkan --vk-system-memory --host-mmproj --ubatch 32
```

Three differences from every ROCm profile:

- `--profile gpu`: **no** `--cpu-moe`, no `--n-cpu-moe`. The experts stay on the
  GPU. Only the PLE goes to the CPU (`-ot per_layer_token_embd=CPU`) and the
  vision projector stays host-side (`--no-mmproj-offload`).
- `--vk-system-memory` → sets `GGML_VK_ALLOW_SYSMEM_FALLBACK=1`: when VRAM runs
  out, the driver may allocate in system RAM instead of failing.
- `--ubatch 32` instead of 128 or 1.

The full Vulkan runner environment:

```
HSA_OVERRIDE_GFX_VERSION=9.0.6
HIP_VISIBLE_DEVICES=0
HSA_ENABLE_SDMA=0
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json
GGML_VK_ALLOW_SYSMEM_FALLBACK=1
```

with `--device Vulkan0` on the command line.

## The result

| Measure | Value |
|---|---:|
| Prompt tokens | 70 |
| Tokens generated | 927 |
| **Decode** | **3.36 tok/s** |
| Prefill | 6.29 tok/s |
| Time to first visible text | 168.6 s |
| Total duration | 286.9 s |
| Finish reason | `stop` |
| **Answer** | **278 — correct** |

**Five times faster than ROCm, and still three times below the minimum
threshold.** A note recorded at the time:

> Vulkan ran without the concurrent compiler, answered 278 twice and drifted into
> dialect.

Two pieces of information in one line: the speed was not penalized by external
load, and **the language defect was already visible on 6 December**, before any
optimization. The text read «Calcolo dla giacenza finale» while reaching the right
result. That places the language problem *before* the cache change: the
optimization did not introduce it.

[Measurement and command](../../evidence/perf/20261206-140332-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Full answer](../../evidence/perf/20261206-140332-qwen4-UD-Q4_K_M-gpu/screen-message.json)

## Where the time went: the measurement that pointed the way

At 14:13 a dedicated transfer-profiling run sampled `amdgpu`'s `pcie_bw` counters
every second alongside VRAM and GTT usage. Twenty-four samples during generation:

| | VRAM (median) | GTT (median) | PCIe bandwidth (upper estimate) |
|---|---:|---:|---:|
| `--vk-system-memory` profile | **31.43 GiB** | 18.16 GiB | 0.035 GB/s |

VRAM is **saturated**: 31.43 GiB of 32. And the PCIe bandwidth in use is
negligible — 35 MB/s on an 8 GT/s ×16 link. The link was not the bottleneck:
**the GPU was waiting.**

The reading given at the time: with a plain system fallback, the *driver* decides
what ends up in RAM, and it chooses badly. It fills VRAM and then evicts
*whatever* — including weights that are re-read every token. The result is a
constant shuffling of small, unpredictable transfers that never saturate the bus
but cost latency at every step.

> `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` **is not the optimization**. It is what keeps
> the process from dying, and it was already active in the 3.36 tokens/s run.
> Anyone looking for step 7's gain in that variable will not find it.

[PCIe, VRAM and GTT samples before the change](../../evidence/perf/20261206-141309-qwen4-UD-Q4_K_M-gpu/pcie-decode.json)

This is where step 7's idea comes from: **do not let the driver choose.** Decide
ourselves which tensors go to system RAM — and choose the KV cache.
