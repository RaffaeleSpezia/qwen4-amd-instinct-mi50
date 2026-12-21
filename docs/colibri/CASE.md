# Colibrì on repurposed hardware · How we chose what to change

[General method](../agent-optimization/README.md) · [Italiano](CASO.md) · [Inventory](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/HARDWARE-IT-EN.md) · [Original reports](RAPPORTI-ASTRA.md)

**Raffaele Spezia · 19–21 December 2026** · Server experiments with Astra (Codex), synthesis with ChatGPT. Independent study of [Colibrì](https://github.com/JustVugg/colibri/tree/3f367b9bd0b426db1856948c0df94219e1b1a0b7).

**The most instructive decision was rejecting a change that copied less data.** On HIP, explicit copies fell from 511.88 to 467.75 GB. All five responses slowed down with identical generated token IDs. The counter omitted direct host reads. A local measurement suggested a direction. The complete workload decided whether to pursue it.

Historical median throughput rose from **5.95 to 16.05 visible tokens/s** across several series. The final isolated comparison was **15.09 → 16.05 (+6.4%)**. The minimum was 14.97. Source fidelity remained 4/5. The method helped select and reject interventions. One machine and one final paired series leave independent replication open.

## 1 · What we measured

[Qwen3.8-Flash-Next](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF/tree/f5d175de2cf7f720d45d6064019a81fcf056e986) · UD-Q4_K_XL · 4 shards · Q8_0 MTP · FP16 KV in host RAM · 262,144 configured positions. The test did not fill this window. Qwen4 on llama.cpp belongs to a separate study. These changes target application kernels and engine code. The test stack used RADV 26.3.2 and isolated ROCm 6.3.3.

Divide native visible token intervals by elapsed time from first to last visible text. For aggregate rates, sum intervals and times before dividing. The first token may belong to reasoning. On the warehouse task the running counter showed 8.49 while the entire visible answer measured 6.01. We therefore separate time to first token (TTFT), first visible text, total decode and visible rate. [Early measurements](RAPPORTI-ASTRA.md#r04)

## 2 · Hardware and data path

- Supermicro X9DRi-LN4+/X9DR3-LN4+ rev. 1.20A, shared firmware identifier. BIOS 3.2 dated 4 March 2015. Two [Xeon E5-2620 v2](https://www.intel.com/content/www/us/en/products/sku/75789/intel-xeon-processor-e52620-v2-15m-cache-2-10-ghz/specifications.html) processors launched in Q3 2013, 2.10 GHz, 12 cores and 24 threads total, AVX and F16C, no AVX2 or FMA.
- Reclaimed Samsung and Micron DDR3 ECC Registered 2Rx4. 20 × 8 GiB rated at 1333 MT/s and 1 × 16 GiB at 1600, **all running at 1066 MT/s**. 176 GiB installed, 168.85 visible. Channels in GiB per socket 24/24/24/24 and 24/24/32/0. [Part numbers and slots](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/HARDWARE-IT-EN.md)
- MI50 gfx906, 32 GiB HBM2 on node 0. The GPU segment negotiates PCIe 4.0 ×16. The 3.0 ×16 segment on the host path caps theoretical bandwidth at 14.67 GiB/s per direction before further overhead. M40 excluded from the final profile.

| Historical medians | Local | Remote |
|---|---:|---:|
| Single-core RAM copy (MiB/s) | 1867 | 1256 |
| Dependent reads (ns) | 154 | 257 |
| HIP, registered RAM → HBM, 64 MiB (GiB/s) | 12.75 | 9.08 |

HIP verified physical page placement. Standard Vulkan buffers reached 12.16 and 12.17 GiB/s under two NUMA policies with unknown residency. Shader read bandwidth and reverse HBM → RAM bandwidth remain unmeasured. Default, local and alternating policies yielded 10.46 / 10.29 / 10.45 on the model. We kept the default. Moving from 16.05 to 20 requires dropping from 62.3 to 50 ms/token. To test newer CPUs and RAM, move the same MI50, freeze software and inputs and remeasure transfers and response. [NUMA](RAPPORTI-ASTRA.md#r10)

### Reuse and indicative costs

Reusing available parts made the experiment possible. Asking prices checked on 21 December 2026 from indexed listings, including older offers, with varying condition and availability. These are category examples. Actual expenditure, electricity use and avoided emissions remain unknown.

| Example | Asking price |
|---|---:|
| [Xeon E5-2620 v2](https://www.ellebizeta.com/de/processori-per-server/4033-cpu-intel-xeon-e5-2620v2-sr1an-21-ghz-6-core-15-mb-cache-processore.html) × 2 | 2 × €20 |
| [8 GiB PC3-10600R Dataram](https://ram-co-shop.de/8-GB-DDR3-RAM-240-pin-Registered-ECC-2Rx4-PC3-10600R-Dataram-64316) | €5.39 |
| [16 GiB Samsung PC3-12800R](https://www.green-memory.it/Samsung-16GB-RAM-Modul-DDR3-1600-MHz-PC3-12800R-RDIMM-ECC-refurbished/GM100021) | €34.90 |
| [X9DRi-LN4F+ + 2 × E5-2650L v2 + 64 GB](https://www.kleinanzeigen.de/s-multimedia-elektronik/niedersachsen/intel-xeon-e5-1620/k0c161l2428) | €250 |
| [MI50 32 GB](https://www.kleinanzeigen.de/s-anzeige/amd-radeon-instinct-mi50-32gb-pcie-4-0/3548419993-225-6901) | €525 |

The board listing bundles different CPUs and includes RAM. Do not sum the rows. Chassis, cooling, power supply and disks are excluded. The GPU can dominate replication costs.

## 3 · Decision log

Rows group related trials. Each arrow belongs to its own comparison. [C00–C14 log](README.md) · [Historical data](EXPERIMENTS.csv) · [Backend diagnostics](BACKENDS.md)

| Trial | Intervention and consequence |
|---|---|
| [C00–01](RAPPORTI-ASTRA.md#r02) | Fixed double counting of host KV. Of 21 GiB requested, 16.01 → 19.66 available. Initial placement based on a separate Italian corpus raised the five-prompt median from 5.95 to 6.73 with unchanged routing logic. |
| [C02](RAPPORTI-ASTRA.md#r06) | Queue saturation. Reusing three compatible buffers after the last GPU use and publishing only after copying cut skipped attempts from 319,030 to zero. Promotions rose from 2,878 to 12,113 including warm-up. Median 7.98. |
| [C03–06](RAPPORTI-ASTRA.md#r08) | Gate/up and down took 54.9% and 23.4% of profiled GPU time. Geometry 16/2/32 → 9.88. Increasing HBM slots from 5,650 to 6,570 → 10.46. No stable NUMA benefit. |
| [C07–09](RAPPORTI-ASTRA.md#r12) | Against 10.46, speculative row reuse reached 10.28, on-demand staging 10.56 and the first shared-memory Q5_1 down kernel 10.26. None earned automatic adoption even though the single-row HBM microtest fell from 596 to 392 µs. |
| [C10–14](RAPPORTI-ASTRA.md#r17) | QSA indices in RAM, expert budget 24 → 26 GiB, 11.67 → 12.20. Adaptive MTP depth → 12.58. No isolated effect established for reclaiming prefill memory. Separate series 12.09 with minimum 11.66. Exchange publication variant discarded after one case at 5.84 → 5.98. |
| [Vulkan](RAPPORTI-ASTRA.md#r29) | Stage gate/up and read down from RAM in 43 Q5_1 layers. Also stage down in five Q8_0 layers. Probability-based MTP 14.23 → 14.72. Down tile ordering and 7,671 slots → historical 15.40. An extra 604.7 MiB gate/up cache reduced this to 14.69 and was dropped. |
| [Prefill](RAPPORTI-ASTRA.md#r33) | Changing expert 242’s workload affected rounding in expert 136 at fixed input. Stabilizing kernel selection reduced placement dependence but lowered the median to 13.98. Retained for diagnosis. |

### Did forecasting experts pay off?

[First series](RAPPORTI-ASTRA.md#r15) with Tesla M40 off, scoring only and prefetch, 10.13 / 9.87 / 9.83. Only 243 of 430 copies saw use. [Second series](RAPPORTI-ASTRA.md#r19) with 7,722 slots, 11.95 / 12.97 / 12.45 and 12.16 with protected copies. The fastest arm made no prediction-driven transfers.

After replay and calibration, [control, CPU ranking, prediction only and legacy M40 policy](RAPPORTI-ASTRA.md#r45) reached 14.06 / 14.18 / 14.03 / 14.31. Under the legacy policy, 192 of 434 observable evicted experts were needed from RAM again within 32 frames. Aggregate throughput on two unseen tasks fell from 14.56 to 14.41. M40 stayed off. Future decisions should price evictions alongside predicted reuse.

### HIP port and numerical checks

1. [Correctness](RAPPORTI-ASTRA.md#r22). Eight-bit activations and INT8 router conversion complicated comparison. Tests covered FP32 paths, compact GTT storage and matched residency. Across 15+1 positions, 768/768 expert sets agreed, with 0.1693% relative decode logit L2 error. Indexed float projection enabled the original MTP head.
2. [QSA](RAPPORTI-ASTRA.md#r72). 64 threads per 16 keys preserved summation order. On one profiled request scoring dropped from 61.95 to 1.20 ms/interval and throughput rose from 4.74 to 6.21 with 3,899 identical tokens. Profiling affects timing.
3. [Memory](RAPPORTI-ASTRA.md#r74). Ported placement, buffer reuse, format-specific copies, grid and down ordering. Memory guards stopped the duplicated pool and two incomplete series. Compact HBM/RAM swaps and 48 GTT allocations for KV and indices passed fixed-token checks. Interrupted series stay excluded.
4. [Five prompts](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip/PORT-SUITE-03/CONFRONTO.md). HIP with 7,311 residents versus historical Vulkan with 7,671 slots. Median 10.36 versus 15.40, minimum 9.39 versus 13.17, TTFT 10.32 versus 6.78 s. Fidelity 4/5 for both. In a separate HIP profile staging took 34.3%. [Rejected trials](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/REPORT-v0.2.md) include direct Q8_0 down (10.36 → 9.76) and Vulkan FETCH8 (operator 1.720 → 1.742 ms).

## 4 · The adopted change

Q51-WAVE32 assigns one output row to each half of a wave64. With four experts in RAM, isolated down time fell from 0.663 to 0.413 ms and the full operator from 1.754 to 1.462 ms. All 10,240 FP32 outputs matched bit for bit. On the full model only the shader changed between A and B, using fresh processes, identical initial map, seed and sampler, one excluded warm-up and natural stops.

| Case | A tok/s | B tok/s | TTFT A (s) | TTFT B (s) | Both faithful |
|---|---:|---:|---:|---:|---|
| it-magazzino | 15.70 | 16.05 | 6.71 | 6.57 | yes |
| val-acqua | 15.04 | 16.92 | 6.70 | 7.00 | yes |
| val-python | 15.09 | 15.32 | 6.95 | 6.86 | yes |
| val-richiamo | 15.31 | 16.87 | 9.44 | 9.30 | yes |
| val-verbale | 13.89 | 14.97 | 6.81 | 6.46 | no |
| **Median** | **15.09** | **16.05** | **6.81** | **6.86** | **4/5** |

Only the warehouse task kept all 422 tokens identical (+2.2%). Visible aggregate 14.98 → 15.73, or 15.21 → 15.91 on the four faithful cases. Aggregate total decode 14.18 → 14.89. Six Python calls passed. In the minutes A invented a requirement for a pianist, B a prior discussion and references to an office or director. The profile was activated. Faithful minutes still require human review.

[CSV](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/casi.csv) · [JSON](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/suite.json) · [Patch, replay, log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/README.md) · [Smoke test](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/smoke/flash-wave32)

## 5 · Reproduce and verify

For an offline recount, extract suite-base.tar.gz and suite-wave.tar.gz into separate empty directories. From the trial directory run the following with paths to the extracted archives and original tokenizer. To rerun inference use the [build](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/ricette/build-vulkan.sh) and the replay procedure above. Local weights, path mapping and resource monitoring are required. Bootstrap on a second machine remains untested.

```bash
git clone --branch colibri/repro-v0.3 https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50.git mi50-replay
cd mi50-replay
git checkout --detach c5935976fd02b3a60c0ff1c19078f26dbc916636
cd docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32
python3 verifica.py base "$BASE_ARCHIVE_DIR" "$TOKENIZER"
python3 verifica.py wave "$WAVE_ARCHIVE_DIR" "$TOKENIZER"
```

[Operational check](MANUALE-OPERATIVO.md) with a ready server, correct answer of 47 washers, first token 20.30 s, first text 27.49 s. Graceful shutdown and GPU release at 14:26 CET. On the installed, idle test host after shutdown, `mi50-profili flash start --shader tile-down` restores the control for one start.

**What about 20.40 tokens/s?** The [16 GB fork](https://github.com/atretador/gfx906-16gb-expert-pool/blob/gfx906-expert-pool/README.md) reports one warm 700-token decode with 80 slots per tensor, AtomicChat 3.84 bpw IQ4_XS, 128K, Q8_0 KV and MTP off. External host RAM remains unverified. To compare engines we propose identical Q4 shards, cache, context, MTP off and identical prompts on the same host after checking compatibility. Measure MTP and extra capacity separately. This trial remains open.
