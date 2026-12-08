# Step 5 — ROCm profile screening: this is where it "ran badly and slowly"

This is the step remembered as "at first it ran badly, it was slow". The numbers
explain why: **sixteen profiles tried, exactly one finished, at 0.66 tokens/s.**
With a minimum threshold of 10 tokens/s, that afternoon's verdict was *not* to put
Qwen4 into production.

Each profile got **one** run with the `screen` task (the warehouse problem,
70-token prompt), native context, FP16 KV, HIP backend on ROCm 7.2.

## First pass: Q5 — no profile completed

Seven profiles on `UD-Q5_K_XL`, all exiting with code 1:

| Profile | Arguments |
|---|---|
| `experts-ram` | `--profile cpu-experts --ubatch 128` |
| `cache-1GiB` | `--profile gpu-cache --cache-mib 1024 --ubatch 128` |
| `cache-2GiB-numa0` | `--profile gpu-cache-numa0 --cache-mib 2048 --ubatch 128` |
| `cache-2GiB-numa0-cpu50` | same plus `--cpu-share 0.5` |
| `layers-split` | `--profile split --gpu-layers 24 --host-expert-layers 30 --ubatch 128` |
| `kv-ram` | `--profile host-kv --ubatch 128` |
| `kv-ram-partial-experts` | `--profile host-kv --host-expert-layers 12 --ubatch 64` |

Recorded status: **`no_profile_completed_inspect_runtime_logs`**. With 43.2 GB of
weights alone plus 25 GiB of cache, Q5 never had a chance on this card. It was
abandoned here, which leaves a Q4/Q5 quality comparison undone (see step 16).

[Q5 outcomes](../../evidence/perf/comparison.json)

## Second pass: Q4 — nine profiles, one arrival

| # | Profile | Arguments | Outcome |
|---:|---|---|---|
| 1 | `experts-ram` | `cpu-experts --ubatch 128` | **crash**: `ROCm error: out of memory` during compute (`ggml-cuda.cu:117`) |
| 2 | `cache-1GiB` | `gpu-cache --cache-mib 1024 --ubatch 128` | **crash**: `GGML_ASSERT(buffer) failed` in `ggml-backend.cpp:329` |
| 3 | `cache-2GiB-numa0` | `gpu-cache-numa0 --cache-mib 2048 --ubatch 128` | **crash at startup**: `failed to allocate compute pp buffers` |
| 4 | `cache-2GiB-numa0-cpu50` | same plus `--cpu-share 0.5` | **crash at startup**: same error |
| 5 | `layers-split` | `split --gpu-layers 24 --host-expert-layers 30 --ubatch 128` | model loaded (**29.38 GB** VRAM), then died on the first prefill |
| 6 | `kv-ram` | `host-kv --ubatch 128` | model loaded (22.29 GB), then died on the first prefill |
| 7 | `kv-ram-partial-experts` | `host-kv --host-expert-layers 12 --ubatch 64` | loaded, **2 tokens at 0.61 tok/s**, then died |
| 8 | `experts-ram-ubatch16` | `cpu-experts --ubatch 16` | loaded (**33.96 GB** VRAM: beyond the card's 32 GiB), then died |
| 9 | **`kv-ram-ubatch1`** | **`host-kv --ubatch 1`** | **completed** |

In cases 5–8 the client always records the same error:

```
RemoteProtocolError('peer closed connection without sending complete message body')
```

and `server.log` ends on a normal line (`launch_slot_: processing task`), with no
error message. That means the process was killed abruptly — consistent with memory
exhaustion, not with a handled error. Case 8 says it outright: **33.96 GB in use
on a 32 GiB card**.

## The only profile that finished

`host-kv --ubatch 1`: KV cache entirely in host RAM (`--no-kv-offload`),
microbatch 1.

| Measure | Value |
|---|---:|
| Tokens generated | 1,381 |
| **Decode** | **0.66 tok/s** |
| Prefill | 0.80 tok/s |
| Time to first visible text | **895.6 s** (nearly 15 minutes) |
| Total duration | **2,163.8 s** (36 minutes) |
| Finish reason | `stop` (complete answer) |
| **Answer** | **278 — correct** |

Two notes recorded alongside, both important:

> The ROCm mean includes compiler contention; without the compiler, a 20-second
> window measured 1.00 token/s.

So 0.66 tokens/s is pessimistic because of contention; the clean figure is ~1.0.
It changes little: that is 10–15× below the minimum threshold.

> The GPU backend requested 21,657.75 MiB of weights and 25,600 MiB of FP16 KV
> including the index. The test **did not attribute execution time per kernel**.

The second note is a declared limitation: it was known *that* it was slow, not yet
*where* the time went.

## The data point that matters in step 9

**This slow answer was in correct Italian.** The model wrote «Pezzi riacquistati
(entrano in magazzino)» — *repurchased items (entering the warehouse)* — and
computed 278. When, two days later, the same GGUF on Vulkan answered 243 in
mangled Italian, this run became the proof that **the weights were not the
cause**: the same bytes, on the same card, had already given the right answer in
the right language.

[ROCm answer](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json) ·
[Measurement](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/result.json) ·
[All nine Q4 profiles](../../evidence/perf/comparison-q4.json)

## The decision taken at 14:10 on 6 December

Recorded in `study.json` under `q4_decision`:

- minimum 10 tokens/s, desired 15;
- workload: a single arithmetic prompt, native context, FP16 KV;
- automated inference queue: **stopped**;
- **production choice: retain Pippo38.**

At that point Qwen4 was a model that worked and answered correctly at an unusable
speed. Step 6 tries the other backend; step 7 reverses the decision in eight
minutes.
