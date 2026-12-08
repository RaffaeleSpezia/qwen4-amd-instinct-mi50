# Step 9 — Ruling out the easy explanations, one at a time

Before going hunting for a numerical error inside a graphics backend, every more
likely cause must be eliminated. This step consists entirely of **negative
results**: none of these checks fixed the problem, and each one removed a suspect.

## 1. Files, tokenizer, template, transport — all clean

Already described in step 2, performed on 7 December for exactly this purpose:

- SHA-256 of both Q4 shards and the projector match `e37cb4d` **and** the revision
  published on 7 December, `d6cec19`.
- Tokenizer IDs match the official encoder across 8 texts and on whole prompts
  (70 and 10,668 tokens).
- The template opens `<think>` at level `high`; the sampler matches Qwen's
  *thinking* recipe.
- All 412 visible characters in OpenCode match what the backend sent.

**Suspect eliminated:** not a corrupted file, not a tokenization error, not a CLI
mangling the text.

## 2. The same weights on ROCm give the right answer in correct Italian

6 December, HIP/ROCm 7.2 backend, microbatch 1, KV cache in host RAM, same GGUF,
same prompt: the model writes **«Pezzi riacquistati (entrano in magazzino)»** and
computes **278**.

**Suspect eliminated:** not the weights, and not the abliteration. The same bytes,
on the same card, already answered correctly.

[ROCm answer](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json)

## 3. The prompt: four language instructions, none sufficient

All on copies of the recorded request, seed 42:

| Intervention | Outcome |
|---|---|
| Full OpenCode prompt, no language instruction | «**Gjacence** finale» |
| + added multilingual rule | «Carichi **reçevù**» |
| + standard Italian as default language, with an example | Correct title, but «**Merci receipts**» appears in the body |
| French, with the same it-IT preference | Body understandable, but the closing **mixes several languages** |
| Removing only the brevity instructions | The run ends on the first turn with a tool call and **no evaluable final text** |

**Partially effective, and worth knowing:** prefixing the question with
`Rispondi in italiano standard (it-IT).` produced readable Italian **and the
correct total of 278**:

> **Calcolo della giacenza finale**
> 1. Magazzino iniziale: 0
> 2. Carico: 17 casse × 23 pezzi = 391
> 3. Vendite: −148
> 4. **Resi: +35**
> 5. **Giacenza finale: 391 − 148 + 35 = 278 pezzi**

One terminology error remains: it called the *repurchased* items «**Resi**»
(customer returns). The arithmetic is right, the story is not.

**Suspect reduced, not eliminated:** a language instruction helps, but a positive
result on one question says nothing about the others. And above all: **a bug is
not closed with a prompt.**

[Answer with explicit it-IT](../../evidence/italian/explicit-user-it-message.json)

An important finding here: OpenCode's system prompt contains 23,284 characters of
instructions, the `build` agent asks **twice** to stay under four lines, and there
is **no language guidance at all**. Part of the poor text quality in OpenCode is
attributable to that, not to the model.

## 4. Sampling: temperature zero makes it **worse**

Recorded run on the warehouse question replayed in OpenCode, 10,667 input tokens,
temperature zero:

- The model treated «ne» **also as a negation**, oscillating between 243 and 278
  *within the same generation*.
- The stream went into a **cycle**: 20,969 chunks scanned, a block of **460 chunks
  repeated identically 20 times**, for a periodic span of 9,470 consecutive
  chunks, starting at chunk 11,499.
- **No final content ever arrived.**

In this llama.cpp version temperature zero always selects the highest-scoring
token: if that score is wrong, **the error reproduces identically every time** and
the model can loop. Greedy decoding is not a safe harbour: it is an amplifier.

[Cycle measurement](../../evidence/italian/greedy-cycle.json)

Intermediate-temperature runs, on the bilingual item «Se lo avrei saputo, sarei
venuta» (expected forms: «Se l'avessi saputo, sarei venuta» / «Si je l'avais su,
je serais venue»), via direct API with seed 42 and prompt caching disabled:

| Temperature | Outcome |
|---|---|
| 1.0 | **Gets both sentences wrong** and changes the grammatical person |
| 0.7 — first answer | Fixes the Italian; **wrong French conditional** after *si* |
| 0.7 — second answer | Proposes «fossi venuta» in the main clause; same French error |
| 0.3 — first answer | Fixes the Italian; in French writes «**Si l'avais su**», dropping *je* |

The two answers at 0.7, **at the same seed**, differ: concurrent runner load was
different between the two requests. This is a documented practical limitation of a
fixed seed on this machine:

> Repeatability comparisons must also record concurrent load, cache state, backend
> and microbatch size.

**Suspect eliminated:** this is not a temperature issue. Lowering it changes the
phrasing without fixing anything, and at zero it gets worse.

## 5. Microbatch: it changes the output, but it is not the cause

A clean comparison: the 7 December Vulkan command differs from the 6 December one
**only in the value of `--ubatch-size`**. Environment, executable and request are
identical.

| Microbatch | Decode | Answer | Language |
|---:|---:|---:|---|
| 32 | — | **278** ✓ | dialect |
| 1 | 34.96 tok/s | **243** ✗ | dialect + two Chinese characters |

Reducing the microbatch **on its own** changed the numeric answer and left the
language defect intact. Production keeps microbatch 32.

**Eliminated as a cause, confirmed as a symptom:** if changing how many tokens are
processed together changes the answer, then somewhere in the computation there is a
**numerical dependency on grouping**. This is the first strong hint that the
problem is arithmetic, not linguistic.

[Answer at microbatch 1](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/screen-message.json) ·
[Measurement and command](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json)

## 6. The MTP head was off

The server confirms `speculative.types=none`. The MTP head present in the GGUF
(step 2) was **not active**: the sampler worked on the main model's scores.

**Suspect eliminated:** not speculative decoding.

## Where that leaves us

Eliminated: files, tokenizer, template, transport, weights, abliteration, prompt,
temperature, seed, MTP. Two facts left standing:

- The same GGUF answers well on **ROCm** and badly on **Vulkan**.
- On Vulkan, **changing the microbatch changes the answer**.

Both point in the same direction: **a computation error in the Vulkan backend**.
Step 10 goes looking for it.
