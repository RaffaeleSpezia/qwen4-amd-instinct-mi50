# Step 13 — The KV cache under load: 32k, 64k and 128k tokens

Step 7 moved the KV cache into system RAM. What remained was to learn **what it
costs** when actually used — that is, with long prompts. This step measures cold
reading and generation at three depths, and verifies that prefix reuse works.

## The experiment design

- **Three synthetic documents**, with the entire first turn (template included) at
  **32,768**, **65,536** and **131,072 tokens**.
- Identical structure in all three: the *Ginestra* case file **at the start**, the
  transfer to *Isernia* **around the middle**, the buy-back **at the end**. The
  intervening records describe other materials — plausible filler. Placing the
  three facts at three different points stops the model from getting by on reading
  only the beginning or only the end.
- **First turn**: a simple question (identify the department). It pays the cost of
  the cold read.
- **Second turn, on the same slot**: it revisits the full history and asks for case
  file, city, stock and the referent of «ne». This measures generation **with the
  prefix already cached**.
- FP16 KV, microbatch 32, 1,048,576-token window, seed 42, `high` thinking.
- **All measurements are single runs**, on the same MI50, **with no concurrent
  inference**.

[Generator, criteria and reuse verification](../../evidence/italian/cache_study.py) ·
[Server configuration](../../evidence/kvcache/invocation.json)

## The numbers

| Initial tokens | Cold read | Read rate | Tokens reused | New tokens | Decode |
|---:|---:|---:|---:|---:|---:|
| 32,768 | **3.47 min** | 157.2 tok/s | 32,940 | 88 | **30.1 tok/s** |
| 65,536 | **8.92 min** | 122.4 tok/s | 65,575 | 88 | **27.5 tok/s** |
| 131,072 | **23.75 min** | 92.0 tok/s | 131,246 | 88 | **23.3 tok/s** |

![Cold read times and follow-up generation rates](../../evidence/italian/tempi-kv.png)

Three readings of these numbers:

**1. The cold read dominates and degrades worse than linearly.** From 32k to 128k
the tokens quadruple but the time multiplies by **6.8** (208 s → 1,425 s), because
the read rate falls from 157 to 92 tokens/s. On this machine **a 128k-token
document costs twenty minutes of waiting before the first word**. This is the most
important figure for anyone deciding whether an MI50 suits their use case.

**2. Generation degrades little.** From 30.1 to 23.3 tokens/s going from 32k to
128k of context: −23% for 4× the context. The KV cache in system RAM holds up well.

**3. Prefix reuse works exactly.** In each second turn the **server's two counters
agree** and **only 88 tokens** need a fresh prefill — those are the new question's
tokens. The reused tokens include the first answer's (32,940 against 32,768
initial: the difference is the first exchange). The second turn at 128k costs
**1.75 s of reading instead of 23.75 minutes**.

The third point is what makes this usable in practice: pay the document read once,
then the conversation proceeds at full speed.

[Full measurements and stream hashes](../../evidence/italian/misure.json) ·
[Per-depth results](../../evidence/kvcache/)

## Retrieval quality

**All three follow-ups retrieve Ginestra, Isernia and 35 stamps**, and compute the
movement as 46 − 19 + 8. The fact was found at all three depths, even buried among
131,072 tokens.

All openings correctly identify the bindery department.

Two limitations recorded precisely:

- The document text makes it possible to identify **the type** of stamps bought
  back, while **the physical identity of the individual items remains
  undetermined**: an answer asserting it would be inventing.
- At **32k and 128k** the model adds prose **after** the JSON block and therefore
  **fails the automated whole-response format check**. All three follow-ups still
  provide a readable object, extracted from the Markdown block.

## And the language intrusions? Still there

At all three depths:

| Depth | Observed intrusion |
|---:|---|
| 32k | «ne **consume**» |
| 64k | «li riacquista/**rientra in dotazione**» |
| 128k | «lo **confirmsma**», «riacquista **back**» |

Fact retrieval is solid; linguistic form is not. These are two independent axes, as
established in step 12, and must be reported separately.

«lo confirmsma» deserves a note: it is not an English word dropped into an Italian
sentence, it is a **hybrid formed mid-word** — *confirms* and *conferma* fused. It
is exactly the kind of artefact that suggests uncertainty in the step from internal
representation to vocabulary, and step 14 goes and measures that directly.
