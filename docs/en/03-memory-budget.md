# Step 3 — Memory budget: why 32 GiB is not enough

This step contains no speed measurements. It contains the arithmetic that explains
**why** every attempt in steps 5 and 6 went badly. Skip this arithmetic and you
will spend months trying flag combinations.

## The budget at native context

With the native 1,048,576-token window and an FP16 KV cache, the Vulkan backend
asks for:

| Item | Footprint |
|---|---:|
| Model weights (Q4, after offloading the PLE) | ~21.15 GiB (the backend reports 21,657.75 MiB) |
| FP16 KV cache — attention | 20,480 MiB (20 GiB) |
| FP16 KV cache — index (`cache_idx_k_l*`) | 5,120 MiB (5 GiB) |
| Recurrent state | ~0.25 GiB |
| Compute buffers | ~2.64 GiB |
| **Total** | **~49 GiB** |

The card has **32**. The shortfall is about 17 GiB: this is not a tuning problem,
it is a configuration that **cannot fit**.

A note on the stated estimate in `study.json`: the 25 GiB of FP16 cache is marked
as an **estimate, not a measurement**, and the estimate *excludes* recurrent
state, compute buffers, model weights, vision and optional MTP. The conclusion
written at the time is still the right one to remember:

> Model size alone does not establish feasibility.

## First forced move: the PLE table

Qwen4 has a *per-layer token embedding*: `per_layer_token_embd.weight`, about
**10.73 GiB**. It is a lookup table, not a matrix carrying heavy multiplication.
So it goes to the CPU:

```
-ot per_layer_token_embd=CPU
```

This frees ~10.7 GiB of VRAM at the cost of a RAM access per token. It is the only
move in this project that turned out to be free.

## Second: the vision projector

`mmproj-BF16.gguf` (0.90 GB) is kept host-side with `--no-mmproj-offload` (the
probe's `--host-mmproj` flag). Qwen4 was not evaluated on images on this machine,
so the projector is pure cost: keeping it out of VRAM is correct.

## The four possible roads, and what each promised

This is where step 5's profile matrix comes from. Written before any run, in
`evidence/perf/study.json`:

| Profile | Idea |
|---|---|
| `cpu-experts` | **All** routed experts and the PLE in RAM; only non-expert work on the MI50. |
| `gpu-cache` | Same weights, but tune a GPU *expert cache* and the share of misses computed by the CPU. |
| `gpu-cache-numa0` | As above, with RAM and threads pinned to the GPU-local socket. |
| `selective-expert-offload` / `split` | Keep as many static experts in VRAM as the native context permits. |
| `host-kv` | Leave the weights on the GPU and move **the KV cache** to host RAM (`--no-kv-offload`). |
| `MTP` | Measure the integrated speculative head, *if* the native context fits, at the same precision. |

The insight that eventually won — move the **KV cache**, not the experts — was
already on the list as `host-kv`. Step 5 will show that on ROCm that road works
but is desperately slow; step 7 will show that on Vulkan, done properly, it is the
answer.

## Why moving the KV cache is the right move (in hindsight)

Worth stating plainly, because it transfers to other long-context MoE models on
small cards:

- **Weights** are read every token and unpredictably (which 8 of 256 experts are
  needed depends on the token): they must live in fast memory.
- The **KV cache** is read far more regularly and, with Flash Attention, in
  blocks: it tolerates slower but larger memory much better.
- The KV cache is also the item that **grows with context**: it is the only one
  you can move once and never reconsider as prompts get longer.

Putting the experts in RAM and the KV in VRAM is the opposite choice — and it is
exactly what produced 0.66 tokens/s in step 5.
