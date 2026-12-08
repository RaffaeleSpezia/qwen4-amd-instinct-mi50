# Step 7 — The optimization: KV cache mapped into system RAM

**From 3.36 to 37.59 tokens/s: 11.2×, with identical weights, prompt, settings and
seed, producing a byte-identical answer.** This is the step that turned Qwen4 from
a curiosity into a production model, and it comes down to a ~50-line patch plus one
environment variable.

## The idea

In step 6 the problem was not PCIe bandwidth (35 MB/s used on a ×16 link): it was
*which* data ended up outside VRAM. The system fallback lets the driver choose,
and the driver evicts weights too.

The patch moves that decision inside llama.cpp: **the KV cache — and only the KV
cache — is allocated in GPU-addressable system memory**, while weights and compute
buffers follow ordinary Vulkan allocation and stay in VRAM.

The non-obvious point, and the reason this works at all: the mapped buffers are
**presented to the scheduler as ordinary Vulkan buffers**. The scheduler does not
know the memory is in RAM, so it **keeps running attention on the MI50**. No
compute is moved to the CPU.

## The patch

Modified file: `ggml/src/ggml-vulkan/ggml-vulkan-buffers.cpp`
(`patches/vulkan-mapped-kv.patch`). Three changes:

**1. It activates only on request.** The buffer-type interface gains a
*tensor-group* allocation function, but only if the environment variable is
present:

```c
/* .alloc_buffer_n */ std::getenv("GGML_VK_MAPPED_KV") ? allocate_tensor_group : nullptr,
```

> Watch out for one operational detail: the backend checks the variable's
> **presence**, not its value. Even `GGML_VK_MAPPED_KV=0` **enables** it. To
> restore the original behaviour you must `unset` it.

**2. It can demand a non-device-local heap.** `ggml_vk_create_buffer` gains a
`require_system_heap` parameter: when true, it skips every memory type whose heap
carries the `eDeviceLocal` flag. Without this, the driver would happily hand back
VRAM and the patch would do nothing.

```c
const auto heap = mem_props.memoryTypes[*mtype_it].heapIndex;
if (require_system_heap && (mem_props.memoryHeaps[heap].flags & vk::MemoryHeapFlagBits::eDeviceLocal)) {
    continue;
}
```

**3. It recognizes cache tensors by name.** A tensor group is treated as KV cache
only if **all** of its members to be allocated have a name starting with
`cache_k_l`, `cache_v_l` or `cache_idx_k_l`:

```c
kv = std::strncmp(t->name, "cache_k_l", 9) == 0 ||
     std::strncmp(t->name, "cache_v_l", 9) == 0 ||
     std::strncmp(t->name, "cache_idx_k_l", 13) == 0;
if (!kv) break;
```

Note `cache_idx_k_l`: that is Qwen4's sparse-attention index (step 2), the 5 GiB a
naive approach would forget.

Recognized groups get `eHostVisible | eHostCoherent` memory from a non-device-local
heap; every other group falls through to the normal Vulkan allocator. The
allocation emits a log line that doubles as a verification:

```
ggml_vulkan: mapped KV in system RAM: 20480.00 MiB
ggml_vulkan: mapped KV in system RAM:  5120.00 MiB
```

**Two lines, 20,480 and 5,120 MiB**: attention and index. If you do not see both,
the patch is not active and speed will fall back to ~3 tokens/s.

## The result, head to head

Same prompt, same seed 42, same binary apart from the Vulkan library:

| Measure | `--vk-system-memory` | **+ `--vk-mapped-kv`** |
|---|---:|---:|
| Tokens generated | 927 | 927 |
| **Decode** | 3.36 tok/s | **37.59 tok/s** |
| Prefill | 6.29 tok/s | 59.03 tok/s |
| Time to first visible text | 168.6 s | **15.15 s** |
| Total duration | 286.9 s | **25.83 s** |
| Answer | 278 | 278 |

The decisive check: **the message produced is byte-identical**, reasoning
included — SHA-256
`4870119bd7a282d660c9d1709315cd98a327918b1c4c6e01994d2d8bbe65ec7b`. This is not an
optimization that changes the output: it is the same answer, 11.2× faster.

## Proof of the mechanism

The same 24 one-second samples from step 6, repeated after the change:

| | VRAM (median) | GTT (median) | PCIe bandwidth (upper estimate) |
|---|---:|---:|---:|
| Before (`sysmem fallback`) | 31.43 GiB | 18.16 GiB | 0.035 GB/s |
| **After (`mapped KV`)** | **24.06 GiB** | **25.53 GiB** | **0.379 GB/s** |

It reads exactly as predicted:

- **7.4 GiB of VRAM freed**, moved to GTT (RAM mapped for the GPU).
- PCIe traffic **rises 10.7×**: the KV cache now genuinely travels over the bus.
  And that is the desired behaviour — 0.379 GB/s is still a tiny fraction of a
  PCIe 3.0 ×16 link.
- The freed VRAM now holds the frequently-read data, i.e. the expert weights.
  **The gain was obtained over the same PCIe link**: no hardware changed, only
  *who* uses it.

The bandwidth figures are declared as an **upper estimate** (RX/TX packets per
second × maximum payload), not an exact measurement.

[Samples before](../../evidence/perf/20261206-141309-qwen4-UD-Q4_K_M-gpu/pcie-decode.json) ·
[Samples after](../../evidence/perf/20261206-141838-qwen4-UD-Q4_K_M-gpu/pcie-decode.json) ·
[Measurement after](../../evidence/perf/20261206-141838-qwen4-UD-Q4_K_M-gpu/result.json)

## Validation on real workloads

The warehouse problem is a quick check, not an acceptance test. At 14:23 a full run
with step 1's other two tasks was launched:

| Task | Prompt | Generated | Decode | Prefill | First text | Duration |
|---|---:|---:|---:|---:|---:|---:|
| Coding (LRU cache) | 77 | 6,124 | **33.33 tok/s** | 63.14 tok/s | 107.41 s | 184.95 s |
| Long context | 15,940 | 971 | **31.93 tok/s** | 182.36 tok/s | 110.41 s | 118.44 s |

Against step 1's baseline (Pippo38: 23.52 and 21.45 tokens/s): **Qwen4 is faster on
both tasks**, with a configured context four times larger. The two models tokenize
differently, so the comparison is indicative, not an exact ratio.

On the long text the model found **the exact note with code `VERDE-4721`** in
15,940 tokens.

Runner startup times, across the two recorded launches: **239.71 s** and
**53.76 s**. The first load is always slow (19 GB from disk); later loads in the
same session are fast because the kernel still holds the files in page cache.

## Quality, stated in full

The generated code **was not perfect**, and that must be written down:

- The LRU cache implementation passed **3,000 comparison operations** against
  `OrderedDict` (capacities 1, 2 and 7, seed 286). Correct.
- **The tests the model wrote contain two defects**: a syntax error at line 78
  (`def test_puts Ripetuti_stessa_chiave():`, `(` expected) and an inconsistent
  expectation — `test_chiavi_hashable_tuple_string_int` expects four keys retained
  at capacity three.
- The original **was not edited**: the defect is recorded, not hidden.

Final recorded status: `throughput_validated_generated_test_suite_defective`.
Throughput is validated; the generated test suite needs review before use.

[Code quality](../../evidence/perf/20261206-142335-qwen4-UD-Q4_K_M-gpu/coding-quality.json) ·
[Full measurements](../../evidence/perf/20261206-142335-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Long-context answer](../../evidence/perf/20261206-142335-qwen4-UD-Q4_K_M-gpu/long-context-message.json)

## Diagnostics: what to check if speed drops back to ~3 tokens/s

In order, because two of these messages **mislead**:

1. **Which library is loaded.** It must come from `vulkan-mapped-kv/bin`. Check
   the run's `libraries.json`, not the command line.
   Expected SHA-256 of `libggml-vulkan.so.1.1.1`:
   `7de04b1834eee0b4c80da5fc5edb5f13a8905e11ac244d7d6ff3d92c81446cbb`.
2. **The two `mapped KV in system RAM` lines** in the log, with totals 20,480 and
   5,120 MiB.
3. ⚠️ **`GGML_VK_ALLOW_SYSMEM_FALLBACK=1` proves nothing**: it was already active
   in the 3.36 tokens/s run.
4. ⚠️ **`offloaded 42/42 layers to GPU` proves nothing**: it reports *logical*
   layer assignment and appears in both cases.
5. Remember that **`GGML_VK_MAPPED_KV=0` enables** the patch (presence counts).

[Variant build commands](../../evidence/build/vulkan-mapped-kv-commands.json) ·
[The patch](../../patches/vulkan-mapped-kv.patch)
