# A numerical error in Qwen4's expert projections on an AMD Instinct MI50

An Italian-language case study with llama.cpp, ROCm and Vulkan · 7 December 2026

*English translation of [the Italian original](paper-1-errore-numerico-it.md)
([PDF](paper-1-errore-numerico-it.pdf)).*

## Abstract

Asked about a warehouse's closing stock, the same Qwen4-35B-A3B treated «ne
riacquista 35» (*buys back 35 of them*) as an inflow of 35 items on ROCm and as an
inflow of zero items in a Vulkan answer. To locate where the two executions
diverge, we recorded prompt reading on the same GPU and recomputed selected
operations from the quantized weights. On the token «ne» both backends select the
same eight experts in the first layer. Yet the block's output deviates from its
double-precision reference by 0.70% on ROCm and 58.19% on Vulkan. Reproducing two
multiplications internal to the experts with identical inputs, the Vulkan error
reaches 67.72% and 71.67%. Disabling the integer dot-product path brings both
errors below 0.000013%. In the full-prompt comparison, the Vulkan answer moves from
243 to the correct closing stock of 278 and recognizes the 35 items as an inflow.
It retains an Italian grammatical error and a false mathematical justification. The
change in outcome is observed on a single problem, and the numerical option acts on
the whole process.

## 1. The warehouse case

> A warehouse receives 17 crates of 23 items. It sells 148 items and buys back 35
> of them. Compute the closing stock, show the steps and verify with a second
> calculation.

The expected stock is **278 items**. The crates hold 391 items, the sale leaves
243, and the buy-back adds 35. In the Italian text «ne» refers back to «pezzi»
(*items*). On 6 December, on ROCm with microbatch 1 and the KV cache in host
memory, the model made explicit that the 35 items enter the warehouse and computed
278. On 7 December, on Vulkan with microbatch 1 and a mapped KV cache, it assigned
the buy-back a movement of zero and answered 243. In that same answer it mixed
Italian forms, dialect forms and two Chinese characters. An earlier Vulkan answer at
microbatch 32 had instead returned 278 in mixed language. These observations
distinguish two separately verifiable criteria: the sign of the movement, and the
use of standard Italian.
[ROCm answer](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json) ·
[Vulkan counterexample](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/screen-message.json) ·
[Vulkan answer at microbatch 32](../../evidence/perf/20261206-141838-qwen4-UD-Q4_K_M-gpu/screen-message.json)

## 2. Materials and method

**Configuration.** An AMD Instinct MI50 32 GiB, Vega 20 architecture (`gfx906`),
runs both llama.cpp builds derived from `74e7f44`. The Vulkan path uses RADV and the
local build with mapped-KV support. The system reports Linux `6.11.0-29-generic` and
the Mesa Vulkan package `24.2.8-1ubuntu1~24.10.1`. The HIP comparison uses ROCm 7.2.
All processes read the same SC117 shards, revision `e37cb4d`, GGUF format
`UD-Q4_K_M`. That label describes a mixed quantization. In the first layer the
individual `gate` and `up` matrices are IQ4_XS, the `down` matrix is Q5_K, and the
expert-selector weights are FP32.
[Weight manifest](../../evidence/perf/download-UD-Q4_K_M.json) ·
[Runtime hashes](../../evidence/routing/runtime.sha256) ·
[Qwen4 model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) ·
[Model graph in llama.cpp](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/src/models/qwen4exp.cpp)

**Token-fixed trace.** We fed the CPU, ROCm and Vulkan the same IDs of the Italian
prompt. We then zeroed the state and ran the same procedure on the English
translation, which contains «buys back 35». The test walks the sequence one token at
a time and records the expert scores, the eight selected IDs and the next-token
scores. The context is 1,048,576 tokens, with microbatch 1, FP16 KV in host RAM and
Flash Attention active. The two complete sequences measure 70 and 67 tokens. For the
linguistic analysis we consider the 48 and 45 tokens of the user message, excluding
the template. On each backend the 16 shared prefix tokens, after zeroing, produce
bit-identical final scores.
[Italian input](../../evidence/routing/it.json) ·
[English input](../../evidence/routing/en.json) ·
[Recorder](../../evidence/routing/routing.cpp)

**Independent reference.** For each expert, the block computes two projections of
the input, `gate` and `up`, combines them through SwiGLU and applies `down`. The
`gate` projection belongs to the already-selected expert. A different matrix, used
upstream by the *router*, scores the 256 candidates. To verify the whole first-layer
block we dequantized the GGUF weights, recomputed the projections in FP64 and summed
the eight weighted contributions plus the shared expert's contribution. Each backend
is compared against the reference computed on its own input and its own actual IDs.
This way an error accumulated before the block does not alter the arithmetic
comparison inside the block.
[Block reconstruction](../../evidence/routing/first_layer.py) ·
[Analysis](../../evidence/routing/analyze.py)

**Isolating the multiplications.** A second program uses the GGML `MUL_MAT_ID`
operator directly. The input is the FP32 activation taken from the Vulkan trace at
the token «ne», ID 808, position 38 counting from zero. The expert IDs are 155, 146,
236, 240, 251, 97, 93 and 129. Every execution receives the same bytes. To test
`down`, we rebuilt its activation from `gate` and `up` in FP64, rounded once to FP32
and distributed the same input to the executors. This check separates `down`'s own
error from the propagation of the two preceding projections' errors. The Vulkan
variant changes a single computation option,
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`.
[Input preparation](../../evidence/routing/expert_fixture.py) ·
[Isolated operator](../../evidence/routing/expert_op.cpp)

**Metric.** The relative percent error is **100 × ‖y − r‖₂ / ‖r‖₂**, where *y* is
the measured output and *r* the FP64 reference. For a single-operation test, the norm
is computed over the output values of all eight experts concatenated. The reference
measures fidelity to the weights stored in the GGUF. The deviation introduced in
producing that GGUF from the starting checkpoint is a different quantity.

## 3. Results

**Table 1. Relative percent error of the first-layer projections for «ne».** The
Vulkan columns correspond to the `int dot: 1` and `int dot: 0` values reported by
the runtime.

| Projection and weights | ROCm 7.2 | Vulkan, enabled | Vulkan, disabled |
|---|---:|---:|---:|
| gate · IQ4_XS | 0.544% | 67.72% | 0.0000114% |
| up · IQ4_XS | 0.605% | 71.67% | 0.0000126% |
| down · Q5_K | 0.946% | 0.0000205% | 0.0000205% |

With the integer path enabled, `gate`'s per-expert error ranges from 64.45% to
75.14% and `up`'s from 66.50% to 78.40%. With the path disabled, all eight outputs
of both projections return to within 0.000015% of their respective references.
`down` keeps the same error on both paths. The measurement isolates a problem in the
computation of these two IQ4_XS projections for the configuration observed. The
comparison does not localize the defect further among shader implementation, driver
compilation and hardware execution.
[Per-operation and per-expert values](../../evidence/routing/expert-op-comparison.json)

**Table 2. Relative percent error of the entire first-layer expert block.** Each row
uses the block's weights and the genuine activations of its respective sequence. The
English token is at position 39. The Vulkan column refers to the integer path
enabled.

| Observed token | CPU | ROCm 7.2 | Vulkan |
|---|---:|---:|---:|
| «ne» in «ne riacquista» | 1.90% | 0.70% | 58.19% |
| «back» in «buys back» | 0.84% | 0.48% | 39.69% |

In the first layer, on the token «ne», all three backends select the same eight
experts. In the second, ROCm and Vulkan share five. At every position and for each
of the 40 layers we verified that the best excluded candidate did not exceed the
worst of the eight included by more than 0.000001 points. Both on the backends' own
scores and on scores recomputed in FP64 from their own input, all backends pass this
check across the 1,920 Italian and 1,800 English decisions. The sets chosen by ROCm
and Vulkan coincide in 70 Italian decisions and 83 English ones. Set coincidence and
the correctness of the choice with respect to the scores therefore measure different
properties. The decisions belong to two single, related sequences.
[Traces and aggregate results](../../evidence/routing/comparison.json)

![Experts shared between ROCm and Vulkan on the token «ne» across the 40 layers](../../evidence/routing/routing-ne.png)

**Figure 1.** On the token «ne», ROCm and Vulkan share 8 experts of 8 at layer 0, 5
of 8 at layer 1 and none at layers 16, 20 and 21. The indices identify experts
within each layer. Their linguistic specialization remains undetermined.

### Verification on the complete answer

We replayed the failed 7 December case on Vulkan. The two requests are byte-identical,
with seed 42. The server arguments coincide, including microbatch 1, mapped FP16 KV,
native context, high thinking, temperature 1, top-k 20 and top-p 0.95. Among the
recorded environment variables only `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` changes.
Both generations end with `stop` and have 70 prompt tokens and zero tokens recovered
from cache.
[Original invocation](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/invocation.json) ·
[Invocation with the option enabled](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/invocation.json)

**Table 3. Generation on the historical case, one answer per configuration.** The
duration runs from sending the request to an already-loaded server. The rate
concerns output tokens, reasoning included.

| Measure | Vulkan, initial | Vulkan, integer path disabled |
|---|---:|---:|
| Closing stock, items | 243 | 278 |
| Movement attributed to the buy-back, items | 0 | +35 |
| Tokens generated | 2,820 | 976 |
| Decode, tokens/s | 34.96 | 37.98 |
| Request duration, s | 82.51 | 27.52 |

With the option enabled, the answer identifies the «Pezzi riacquistati (rientro in
magazzino)» — *repurchased items (returning to the warehouse)* — computes 243 + 35
and verifies 426 − 148 = 278. The text is readable Italian and does not show the
counterexample's obvious dialect forms. It does, however, write «dalla fine al
inizio» and justifies the reordering by claiming that «addition and subtraction are
commutative». The expression can be reordered by summing the quantities with their
signs. Subtraction in general is not commutative. In its closing note the model
likens the buy-back to a customer return and introduces the extraneous hypothesis of
a further outflow, giving 208. On this case the buy-back comprehension criterion is
satisfied, while errors of form and explanation remain. The shorter answer
contributes to the lower overall duration. The two rates describe different output
sequences.
[Complete answer after the change](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/screen-message.json) ·
[Timings before](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Timings after](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/result.json)

### Confirmation on the production gateway

We applied the option to Qwen4's Vulkan profile only and sent a request to the
gateway API serving OpenCode. The HTTP body reproduces byte for byte the neutral
request archived at the gateway's first error, with seed 42 and
`cache_prompt=false`. The actual process uses microbatch 32, mapped FP16 KV and the
integer path disabled. The call exercises the gateway API. How the OpenCode CLI
packages a new conversation remains outside the scope of this verification.
[Reproduction procedure](../../evidence/perf/verifica_gateway.py) ·
[Receipt and HTTP body hash](../../evidence/perf/receipt.json) ·
[Effective configuration](../../evidence/perf/runner-effective.json) ·
[Verification on the running process](../../evidence/perf/process-verification.json)

The original answer had assigned zero to the buy-back and reported 243 items. The
modified profile writes «ingresso per il riacquisto» (*inbound for the buy-back*)
and obtains **278 items** with two correct calculations. It processed 70 prompt
tokens with zero tokens recovered from cache and generated 1,248 at **36.65
tokens/s**, up to `stop`. The counterexample's dialect forms do not appear in the
text, but «Prova di parity (pari/dispari)» does. The wording «Prova di radice a 9
(dell'11 in base 9)» improperly describes the subsequent modulo-9 check. Even at
microbatch 32 the model understands the warehouse movement, while retaining
imperfections of language and terminology.
[Original answer](../../evidence/italian/direct-message.json) ·
[Answer after the change](../../evidence/perf/message.json) ·
[Gateway measurements](../../evidence/perf/result.json)

## 4. Interpretation and limitations

The selector works on scores that depend on all preceding computation. The matching
IDs in the first layer, the erroneous projections for those same IDs, and the
different sets in the next layer are consistent with a divergence propagating through
the activations. Attributing every subsequent change of experts to these projections
alone would require a selective intervention inside the model. The English control
also exhibits a numerical error, despite having different syntax. The two sentences
do not permit any estimate of the model's reliability in either language.

The token «ne» was chosen after observing the misunderstanding in the answer. In a
causal model, when that token is processed, the following words «riacquista 35» are
not yet present in the prefix. The numbers measure the execution of a multiplication
on a real activation. The complete answer allows the meaning attributed to the whole
sentence to be evaluated. Having the same weights available on all backends controls
for abliteration and quantization across executions. Their effect relative to the
original checkpoint remains open. Other users report foreign-language intrusions with
Qwen4 on different configurations as well.
[Discussion with independent evidence](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)

## 5. Materials for reproduction

To verify table 1 without reloading the model, from the experiment directory you can
compare the saved FP32 arrays against the already-archived reference. The procedure
below reads existing files and requires Python with NumPy.

```python
from pathlib import Path
import numpy as np

run = Path("evidence/routing")
with np.load(run / "expert-op-input/reference.npz") as reference:
    for mode in ("rocm", "vulkan", "vulkan-float"):
        for op in ("gate", "up", "down"):
            ref = reference[op]
            data = run / f"expert-op-{mode}/{op}.f32"
            out = np.fromfile(data, dtype="<f4").reshape(ref.shape)
            error = 100 * np.linalg.norm(out - ref) / np.linalg.norm(ref)
            print(mode, op, f"{error:.8f}%")
```

The input log includes the IDs and the provenance of the tensors. Each backend's
`index.tsv` files map tensor position, name and type to the corresponding portion of
`trace.bin`. The invocation manifests and SHA-256 hashes identify the executables and
libraries to use for a replication on the same platform.
[Input data](../../evidence/routing/expert-op-input/) ·
[Run parameters](../../evidence/routing/run.py) ·
[Hash manifest](../../evidence/routing/runtime.sha256)

**Contributions.** Lele reported the behaviour in Italian, proposed comparing expert
selection and defined the stop-at-first-counterexample rule. The instrumentation,
the numerical comparisons and the drafting were carried out with the assistance of
Codex.
