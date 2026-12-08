# Step 10 — Finding the cause: token-fixed tracing and an FP64 reference

This is the technical centrepiece. In short: **two matrix multiplications inside
the experts, in the Vulkan backend, were wrong by 68% and 72%**. Not by rounding:
by a broken computation path that lost about half of the result's magnitude.

## The strategy

You cannot learn anything by comparing two generated answers: every sampled token
amplifies differences and the comparison is useless after three words. What was
needed was to compare **the same computation on the same data**.

So a recorder was built (`evidence/routing/routing.cpp`) that:

1. feeds **the same tokenizer IDs** to CPU, ROCm and Vulkan;
2. walks the sequence **one token at a time**;
3. records, for every position and each of the 40 layers: the 256 expert scores,
   the 8 selected IDs, the intermediate tensors and the next-token scores;
4. **zeroes the state** at the start of each text.

Two sequences: the Italian one (70 tokens, 48 of them the user message) and its
English translation containing «buys back 35» (67 tokens, 45 of them the user
message). The English control matters: if the error is there too, this is not an
"Italian problem".

Native context 1,048,576 tokens, microbatch 1, FP16 KV in host RAM, Flash
Attention on. Harness sanity check: on each backend the **16 shared prefix tokens,
after zeroing, produce bit-identical final scores**. The recorder is deterministic.

[Recorder](../../evidence/routing/routing.cpp) ·
[Italian input](../../evidence/routing/it.json) ·
[English input](../../evidence/routing/en.json) ·
[Run parameters](../../evidence/routing/run.py) ·
[Runtime hashes](../../evidence/routing/runtime.sha256)

## The independent reference

Comparing Vulkan against ROCm only says they differ, not which one is wrong. An
arbiter was needed. It was built by recomputing the first layer's expert block
**in double precision**, from the weights dequantized out of the GGUF
(`evidence/routing/first_layer.py`):

- for each of the 8 selected experts: the two projections `gate` and `up`, their
  SwiGLU combination, then the `down` projection;
- the sum of the 8 weighted contributions plus the shared expert's contribution.

A decisive methodological detail: **each backend is compared against the reference
computed on *its* input and *its* actual expert IDs.** That way an error
accumulated *before* the block does not contaminate the arithmetic comparison
*inside* the block. One thing is measured at a time.

The metric is relative percent error **100 × ‖y − r‖₂ / ‖r‖₂**, where *r* is the
FP64 reference. It measures fidelity **to the weights stored in the GGUF**; the
deviation introduced in producing that GGUF from the original checkpoint is a
different quantity and is not measured here.

## First result: the router is innocent

The natural suspect in a MoE is that the selector picks the wrong experts. **It
does not.** On every backend and in both languages:

| Check | CPU | ROCm 7.2 | Vulkan |
|---|---:|---:|---:|
| Decisions examined (it) | 1,920 | 1,920 | 1,920 |
| Top-8 violations (native scores) | **0** | **0** | **0** |
| Top-8 violations (scores recomputed in double) | **0** | **0** | **0** |
| First-layer router matrix error | 4.7 × 10⁻⁸ | 4.1 × 10⁻⁸ | 4.2 × 10⁻⁸ |

The check was: the best *excluded* candidate must not beat the worst of the 8
*included* by more than 0.000001 points. Satisfied across all **1,920 Italian** and
**1,800 English decisions**, on all three backends, using both the backends' own
scores and scores recomputed in FP64.

And the router matrix itself is extremely accurate on Vulkan — **4.2 × 10⁻⁸**. The
reason is instructive: **the expert-selector weights are FP32**, not quantized.
They never travel the path that is about to break.

> Conclusion: given its input, the router chooses correctly. If it chooses
> different experts, it is because **it receives a different input**.

## Second result: where the divergence explodes

Comparing the first layer's intermediate tensors against the CPU's, along the
computation path:

| Tensor (first layer) | CPU ↔ ROCm | CPU ↔ Vulkan |
|---|---:|---:|
| `model.input_embed` | 0.0 | 0.0 |
| `hc_init` (hyper-connection) | 0.0 | 0.0 |
| `linear_attn_out-0` (attention output) | 0.014% | 1.57% |
| `router_input-0` (selector input) | 0.088% | 1.62% |
| **`ffn_out-0` (expert block output)** | **0.97%** | **42.29%** |

That is the graph of a fault: identical embeddings, near-identical attention,
near-identical router input — and then **the expert block output jumps to 42%**.
The defect is inside the MoE block, not before it.

Measured against the FP64 reference (not against the CPU), on the token «ne»:

| Observed token | CPU | ROCm 7.2 | Vulkan |
|---|---:|---:|---:|
| «ne» in «ne riacquista» | 1.90% | 0.70% | **58.19%** |
| «back» in «buys back» | 0.84% | 0.48% | **39.69%** |

The error is present **in English too**: this is not a language problem, it is an
arithmetic problem that manifests more or less severely depending on the
activations.

## Third result: the propagation

| Comparison (Italian) | Identical 8-expert sets of 1,920 | Mean shared experts | Tokens with same output top-1 | Mean symmetric KL of output |
|---|---:|---:|---:|---:|
| CPU ↔ ROCm | **1,184** | 7.55 / 8 | 39 | 0.064 |
| CPU ↔ Vulkan | **68** | 4.71 / 8 | 19 | **1.714** |
| ROCm ↔ Vulkan | **70** | 4.70 / 8 | 21 | **1.641** |

CPU and ROCm are almost the same model. Vulkan **is not**: it shares fewer than
five experts out of eight, and the next-token distribution differs by a symmetric
KL of 1.7 — an enormous value, not a rounding artefact.

On the token «ne» specifically: at **layer 0** all three pick **the same eight
experts**; at layer 1 ROCm and Vulkan share 5; at layers **16, 20 and 21 they
share none**. The first set divergence on Vulkan appears already at layer 0 in a
different position (the token «.», where the eighth expert is 144 against 97).

![Experts shared between ROCm and Vulkan on the token «ne» across the 40 layers](../../evidence/routing/routing-ne.png)

[Full comparison](../../evidence/routing/comparison.json) ·
[FP64 first-layer reference](../../evidence/routing/first_layer.py) ·
[Analysis](../../evidence/routing/analyze.py)

## Fourth result: isolating the operation

So far we know *where*. To learn *what*, a program was written
(`evidence/routing/expert_op.cpp`) that calls the GGML `MUL_MAT_ID` operator
**directly**, outside the model, with identical bytes on every executor:

- **input**: the FP32 activation **taken from the real Vulkan trace** at the token
  «ne» (ID 808, position 38 counting from zero);
- **experts**: the 8 IDs actually chosen — 155, 146, 236, 240, 251, 97, 93, 129;
- to test `down`, its activation was **rebuilt from `gate` and `up` in FP64,
  rounded once to FP32** and distributed identically to all executors: that way
  `down`'s own error is separated from the propagation of upstream errors.

The Vulkan variant changes **one single computation option**:
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`.

### The result

| Projection | Weights | ROCm 7.2 | **Vulkan** | Vulkan, integer dot off |
|---|---|---:|---:|---:|
| `gate` | IQ4_XS | 0.544% | **67.72%** | **0.0000114%** |
| `up` | IQ4_XS | 0.605% | **71.67%** | **0.0000126%** |
| `down` | Q5_K | 0.946% | 0.0000205% | 0.0000205% |

Row by row:

- `gate` and `up` have **IQ4_XS** weights and are wrong by **68% and 72%**.
  Per expert: `gate` from 64.45% to 75.14%; `up` from 66.50% to 78.40%.
- `down` has **Q5_K** weights and is **correct** (2 × 10⁻⁵ %), with and without
  the option.
- Disabling the integer dot-product path brings `gate` and `up` down to **about a
  ten-millionth of a percent**: more accurate than ROCm.

One detail qualifies the kind of fault. The file also records `relative_gain`, the
ratio between the measured output's magnitude and the reference's:

| | `gate` | `up` | `down` |
|---|---:|---:|---:|
| ROCm | 1.0002 | 1.0000 | 1.0006 |
| **Vulkan** | **0.4972** | **0.4865** | 1.0000 |
| Vulkan, integer off | 1.0000 | 1.0000 | 1.0000 |

**The result has roughly half the magnitude it should have.** This is not
distributed noise: it is a systematic loss of about 50% of the amplitude,
consistent with an integer accumulation that truncates or drops contributions. A
halved and distorted activation perfectly explains why, two layers later, the
router picks different experts.

[Per-operation and per-expert values](../../evidence/routing/expert-op-comparison.json) ·
[Isolated operator](../../evidence/routing/expert_op.cpp) ·
[Input preparation](../../evidence/routing/expert_fixture.py) ·
[Input data](../../evidence/routing/expert-op-input/)

## The diagnosis

In the Vulkan backend, on **gfx906 with RADV 24.2**, the matrix-multiplication
path that uses **integer dot-product instructions** produces wrong results for
**IQ4_XS** weights. Q5_K weights travel a different path and are correct.

Declared limitation: the comparison **does not localize the defect further** among
shader implementation, driver compilation and hardware execution. It establishes
that this path, on this platform, is wrong.

Note that this is the **third** Vulkan defect found on this card, after the two
shared-memory table patches of step 0, and it **survives both**: an independent
problem at a different point in the computation.

## From cause to symptom: the full chain

Putting step 8 and step 10 together:

1. The `gate` and `up` projections in IQ4_XS lose ~half their magnitude →
2. the first layer's expert block output is wrong by 58% →
3. the distorted activations propagate: from the second layer the router picks
   different experts, down to zero shared experts at some layers →
4. the next-token distribution diverges (symmetric KL 1.7) →
5. the model **no longer recognizes Italian** and classifies it as Friulian →
6. it reads the partitive «ne» as a **negation** →
7. it answers **243 instead of 278**, in Friulian.

A rounding error in one multiplication became, seven steps later, a failure of
language comprehension. That is why *"the model talks strangely"* had to be treated
as a numerical bug rather than a prompting problem.
