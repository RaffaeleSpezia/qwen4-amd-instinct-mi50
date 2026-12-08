# Step 14 — The last semantic error: measuring the output head

Step 12 left one case open, IT05, with a genuine error in text intended for the
public. This step checks whether that error is **still Vulkan's fault** — and shows
that **it is not**.

## The error

The notice reads:

> «L'ascensore tornerà in servizio **non prima di venerdì**»
> (The lift will return to service **not before Friday**)

The model **explains the threshold correctly** to the neighbour:

> «"Non prima di" lascia aperta la possibilità che il ripristino slitti a sabato o
> oltre» — *"Not before" leaves open the possibility that the repair slips to
> Saturday or later*

and then, **in the notice it proposes**, writes:

> «La ditta prevede il ripristino **entro venerdì** 13 giugno»
> (The company expects the repair **by Friday** 13 June)

"Not before Friday" excludes Thursday and leaves the later days open. "By Friday"
does the opposite: **it excludes the later days and admits the earlier ones**. A
Thursday reopening makes the inversion obvious — the original text excludes it, the
rewording makes it compatible.

The model also adds that the time "might slip", but that qualification does not
restore the prohibition on reopening before Friday.

IT05's first two criteria (the advice) are satisfied. **The third fails precisely
in the text meant for the residents** — the part someone would actually post.

A faithful rewording would be: *«L'ascensore potrà tornare in servizio da venerdì.
Il giorno e l'orario sono ancora da confermare.»*

[Task and criteria](../../evidence/italian/casi.json) ·
[Full answer](../../evidence/italian/valutazione-cieca/)

## The idea behind the measurement

Instead of regenerating the answer and hoping to reproduce the error, the **exact
situation** in which the model chose the wrong word was reconstructed, and the
next-token distribution was queried **without generating**.

### Reconstructing the prefix

The original token IDs **had not been recorded**: they had to be reconstructed from
the stream's text chunks. The work and its checks are documented:

- The text is recomposed up to «La ditta prevede il ripristino» followed by a space
  and the two asterisks opening bold (last reproduced token: ID 2972, bytes `" **"`).
- **16 pairs of newlines** in the reasoning had been split across consecutive SSE
  chunks: they must be recomposed, or tokenization changes.
- The `</think>` closing tag, which the stream does not transmit, is reinserted.
- **Count check**: 88 prompt tokens (the API says 88), 1,122 of reasoning, 1 of
  closing, 890 of answer = 2,101; assuming a final `<|im_end|>` token (ID 248046)
  gives **2,102 — exactly the total reported by the API**. Residual: zero.
- **Declared limitation**: *"the IDs are reconstructed and matching counts alone do
  not guarantee their identity."* Tokenizing the whole text in one block would give
  2,099 tokens before the EOG, not 2,101: boundaries depend on how the text was
  produced in pieces.

The measurement point falls after **1,906 tokens** of prefix, which include the
reasoning and the already-written part of the answer.

The three candidates are the first tokens of the three plausible continuations,
with the BPE boundary verified as stable: `entro` (ID 169943), `da` (ID 3131),
`a` (ID 64, from «a partire da»).

[Reconstruction and token boundaries](../../evidence/finalhead/testa-finale/ricostruzione.json) ·
[Acquisition method](../../evidence/finalhead/testa-finale/README.md)

### The measurement conditions

The replay uses the same GGUF, the Vulkan runtime with mapped FP16 KV, and **the
kernel with the integer dot product disabled** — that is, step 11's corrected
profile. Twelve threads, the first of the four sequences, physical microbatch 32,
native window. Before measuring, `run.py` **acquires the provider's shared lock,
checks cooldown, verifies there are no GPU processes** and holds the MI50 marker for
the whole duration: the measurement must not share the card with anyone.

`hidden.f32` holds the exact input to the node that applies `output.weight`;
`logits.f32` holds the entire output vector on Vulkan, also verified against the
logits exposed by the library.

## The result

| First token of the continuation | Rank out of 248,320 | Vulkan score | CPU score in FP64 |
|---|---:|---:|---:|
| **«entro»** (*by*) | **1** | 24.676926 | 24.676925 |
| «per» | 2 | 19.441565 | 19.441565 |
| «a» (from «a partire da», *starting from*) | **23** | 13.592873 | 13.592875 |
| «da» (*from*) | **62** | 11.406305 | 11.406305 |

All **248,320** scores were recomputed on the CPU, using the **dequantized Q8_0**
rows of the ordinary output head and **the same 2,048-component internal vector
produced by Vulkan**, with product and sum in FP64:

| Whole-vocabulary check | Value |
|---|---:|
| Maximum absolute deviation | **1.97 × 10⁻⁶** |
| Mean absolute deviation | 1.92 × 10⁻⁷ |
| Relative L2 error | 1.08 × 10⁻⁷ |
| `argmax` CPU vs Vulkan | **169943 = 169943** |
| Top 20 tokens in the same order | **yes** |

And the decisive consequence: applying softmax to all Vulkan scores at
temperature 1, **before** top-k and top-p, the probability of the single token
«entro» is **98.73%**. The runner-up, «per», is 5.235 points behind. The correct
alternatives «a partire da» and «da» sit at ranks **23 and 62** — that is,
**beyond the top-k threshold of 20**: the sampler never even saw them.

## What this means

> On **that prefix**, even greedy decoding would have chosen «entro».

Three conclusions, in order:

1. **The arithmetic is correct.** The final multiplication, checked against the
   locally quantized weights, is right to one part in a million. Step 10's defect
   has nothing to do with this any more.
2. **It is not the sampling.** There was no bad luck: with 98.73% on one token,
   lowering the temperature or changing the seed would have changed nothing. And
   the good alternatives were outside the top 20.
3. **The preference lives in the model.** The strong leaning toward «entro» is in
   the internal state and the weights, not in the runtime.

What remains open, and the original document says so, is **where that preference
comes from**: learned weights, quantization, abliteration, or the layers that
formed the internal state. Distinguishing them would require a comparison against
the original checkpoint (see step 16).

Two further declared limitations: the ranks concern **the first token** of each
alternative, and the probability of a complete phrase would need a separate
measurement; and a greedy generation **restarted from the question** might follow a
different path and never reach that prefix.

The server also confirms `speculative.types=none`: the MTP head present in the GGUF
was **inactive** and the sampler worked on the main model's scores.

[Scores and ranks](../../evidence/finalhead/testa-finale/misura-20261207-131430/punteggi.tsv) ·
[Full FP64 projection](../../evidence/finalhead/testa-finale/misura-20261207-131430/confronto-vocabolario.json) ·
[The three alternatives](../../evidence/finalhead/testa-finale/misura-20261207-131430/alternative.json) ·
[Effective server settings](../../evidence/kvcache/props.json)

## The ROCm cross-check: the server dies

To see whether the HIP backend would make the same mistake, the **already
archived** IT05 request was sent to the HIP/ROCm 7.2 runner on the same MI50.
Conditions aligned: matching bodies and rendered prompts, native window, FP16 K and
V, microbatch 32, `high` thinking, empty history, seed 42. ROCm uses host KV
(`--no-kv-offload`), Vulkan uses mapped KV.

Outcome:

- the ROCm server **loaded the model** and **accepted the request**;
- it exited **at the start of the prefill**;
- the kernel records a **`segfault` inside `librocblas.so.5.2.70200`**;
- the client received **HTTP 200 and zero text**.

No comprehension judgement from this condition: it is an **execution error**,
excluded from the language-judgement counts. **ROCm's semantic outcome on the
Friday case remains open.**

Note the contrast with step 5: the earlier ROCm success concerned the **warehouse at
microbatch 1**, where the same GGUF wrote «Pezzi riacquistati (entrano in
magazzino)» and computed 278. Here it is the **notice at microbatch 32**, and ROCm
does not get as far as answering.

> An `HTTP 200` is not an answer. This is the second case in this project where a
> success code accompanies a complete failure.

[Client error](../../evidence/rocm/error.json) ·
[Kernel log](../../evidence/rocm/kernel.txt) ·
[ROCm configuration](../../evidence/rocm/invocation.json) ·
[Recorded outcome](../../evidence/italian/errori-infrastruttura.json)
