# Step 11 — The fix and its verification

The fix is **one environment variable**:

```
GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1
```

Applied **only** to Qwen4's Vulkan profile, through the catalog:

```json
"serving": {
  "vulkan_integer_dot_product": false
}
```

The runner translates that field into the environment variable. No other model on
the machine is touched: the others do not use IQ4_XS weights on that path, and
disabling it has a performance cost there is no reason to pay elsewhere.

## Verification 1 — The already-failed case, in isolation

Per the rule from step 0, a fix must be verified **against the case that failed**,
not against a fresh one. The run replays the 243 execution exactly:

- **byte-identical** requests, seed 42;
- matching server arguments: microbatch 1, mapped FP16 KV, native context, high
  thinking, temperature 1, top-k 20, top-p 0.95;
- among the recorded environment variables **only**
  `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` **changes**;
- both generations finish with `stop`, 70 prompt tokens, zero tokens recovered
  from cache.

| Measure | Vulkan, original | **Vulkan, integer path disabled** |
|---|---:|---:|
| **Final stock** | **243** ✗ | **278** ✓ |
| Movement attributed to the buy-back | 0 | **+35** |
| Tokens generated | 2,820 | 976 |
| Decode | 34.96 tok/s | **37.98 tok/s** |
| Request duration | 82.51 s | **27.52 s** |

With the option on, the model writes «**Pezzi riacquistati (rientro in
magazzino)**» — *repurchased items (returning to the warehouse)* — computes
243 + 35 and verifies with 426 − 148 = 278. The text is readable Italian and
**shows none of the counterexample's obvious dialect forms**.

The 2,820 tokens of the first run against 976 of the second are themselves a
signal: the broken model reasoned three times longer to arrive at the wrong answer.

[Original invocation](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/invocation.json) ·
[Corrected invocation](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/invocation.json) ·
[Corrected answer](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/screen-message.json) ·
[Timings before](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Timings after](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/result.json)

### What the fix did **not** fix

This must be written down, because it is where it becomes easy to declare victory
too early. In the same corrected answer the model:

- writes «**dalla fine al inizio**» (should be *all'inizio*);
- justifies reordering the terms by claiming that «**addition and subtraction are
  commutative**». The expression can be reordered by summing the quantities **with
  their signs**; subtraction in general is **not** commutative;
- in its closing note likens the buy-back to a customer return and introduces an
  extraneous hypothesis of a further outflow, giving 208.

The buy-back comprehension criterion is satisfied. **The errors of form and
explanation remain.**

## Verification 2 — On the production gateway

The isolated test uses microbatch 1; production uses 32. A check on the real
configuration was needed.

- The option was applied **only to Qwen4's Vulkan profile** in the catalog.
- A request was sent to the gateway API whose HTTP body **reproduces byte for
  byte** the one archived at the first failure, with seed 42 and
  `cache_prompt=false`.
- Body hash, identical across both gateway audits:
  `8281e2d4bd5eb13205d939cbbc61c171eda5fc1ccbc3fa55506246bc83e181c5`.

| Measure | Value |
|---|---:|
| **Final stock** | **278** ✓ |
| Prompt tokens / from cache | 70 / 0 |
| Tokens generated | 1,248 |
| Decode | **36.65 tok/s** |
| Finish reason | `stop` |

The model writes «**ingresso per il riacquisto**» (*inbound for the buy-back*) and
reaches 278 with two correct calculations.

### Verifying the running process

It is not enough for the catalog to say the right thing: you must check that the
process actually answering really has that configuration. Read from `/proc`:

| Property | Verified value |
|---|---|
| Executable | `runtimes/mi50-vulkan-mapped-kv/llama-server` |
| `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` | `1` |
| `GGML_VK_MAPPED_KV` | `1` |
| `GGML_VK_ALLOW_SYSMEM_FALLBACK` | `1` |
| `n_ctx` | 1,048,576 |
| `n_predict` | −1 |
| `ubatch_size` | 32 |
| `reasoning_effort` / `reasoning_budget` | `high` / −1 |
| `inference_timeout` | −1 |
| `cache_k` / `cache_v` | `f16` / `f16` |

[Reproduction procedure](../../evidence/perf/verifica_gateway.py) ·
[Receipt and HTTP body hash](../../evidence/perf/receipt.json) ·
[Effective runner configuration](../../evidence/perf/runner-effective.json) ·
[Process verification](../../evidence/perf/process-verification.json) ·
[Production answer](../../evidence/perf/message.json)

### What remains here too

In the production text the anglicism «**Prova di parity** (pari/dispari)» appears,
and the wording «Prova di radice a 9 (dell'11 in base 9)» **improperly** describes
the subsequent modulo-9 check.

## The fix, summarized

| | Before | After |
|---|---|---|
| `gate` / `up` IQ4_XS error | 67.72% / 71.67% | **0.0000114% / 0.0000126%** |
| Warehouse answer | 243 ✗ | **278** ✓ |
| Partitive «ne» understood as | negation | **partitive** ✓ |
| Marked dialect forms | present | **absent** |
| Foreign-language intrusions | present | **still present** |
| Grammar and terminology errors | present | **still present** |
| Speed | 34.96 tok/s | **37.98 tok/s** (+8.6%) |

The fix resolved **the meaning defect** and removed the marked dialect. It did not
fix Italian in general. Step 12 measures what remains; step 14 proves that the
residue **is no longer a Vulkan problem**.

A note on speed: disabling the integer dot product did not cost performance on
this workload — it gained some, most likely because the correct answer is shorter.
This is not a kernel throughput measurement.
