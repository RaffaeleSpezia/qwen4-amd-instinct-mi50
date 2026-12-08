# Italian, reasoning and Qwen4's KV cache on the MI50 after the Vulkan fix

An applied validation study · 7 December 2026

*English translation of [the Italian original](paper-2-italiano-cache-kv-it.md)
([PDF](paper-2-italiano-cache-kv-it.pdf)).*

**Abstract.** On Qwen4-35B-A3B abliterated, fixing two Vulkan matrix products
restored the computed closing stock in a warehouse problem from 243 to 278. With the
corrected profile, five new Italian items satisfied 15 delivery criteria out of 17.
Four answers contain language intrusions. Across documents of 32k, 64k and 128k
tokens the model retrieved case file, depot and stock, with decode rates of 30.1,
27.5 and 23.3 tokens/s respectively. In the lift case the model explained "not before
Friday" correctly and then wrote "by Friday" on the notice. On the reconstructed
prefix the ordinary output head assigns the token «entro» 98.73% of the probability
before sampling filters. Recomputation in double precision confirms the first choice.
The ROCm run on the same notice aborted before generation.

## 1. From the numerical fix to text quality

A model reading «ne riacquista 35» must recognize an inflow of 35 items into the
warehouse. In the original configuration Qwen4 read the buy-back as zero, closing the
account at 243 items. Layer-wise analysis located an error in two multiplications
internal to the experts. This second study takes the corrected profile as its
starting point and separately assesses Italian comprehension, answer form and
processing costs. [Study on the numerical cause](paper-1-numerical-error-en.md)

**Runtime intervention.** In the first layer, for the token «ne», ROCm and Vulkan
selected the same eight experts. With identical weights and activations, in the
llama.cpp Vulkan build derived from `74e7f44` the IQ4_XS `gate` and `up` projections
showed relative errors of 67.72% and 71.67% against a multiplication in FP64 on the
weights dequantized from the GGUF. With `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` the
errors fell to 0.0000114% and 0.0000126% respectively. The gateway applies the option
to the inference process of Qwen4's Vulkan profile only. The weight file remains the
SC117 abliterated GGUF `UD-Q4_K_M`, revision `e37cb4d`.
[Per-expert measurements](../../evidence/routing/expert-op-comparison.json) ·
[Weight manifest](../../evidence/perf/download-UD-Q4_K_M.json) ·
[Process verification](../../evidence/perf/process-verification.json)

**Table 1. Reference case before the new linguistic assessments.** The warehouse
request is identical in the two isolated runs at microbatch 1. The third row comes
from the ordinary gateway that serves OpenCode.

| Vulkan profile | Buy-back outcome | Stock | Decode |
|---|---:|---:|---:|
| Initial, microbatch 1 | 0 | 243 | 34.96 tok/s |
| Corrected, microbatch 1 | +35 | 278 | 37.98 tok/s |
| Corrected, gateway at microbatch 32 | +35 | 278 | 36.65 tok/s |

The corrected profile produced the expected stock on both paths. At microbatch 1 it
nonetheless wrote «dalla fine al inizio» and presented subtraction as commutative. On
the gateway it introduced the anglicism «Prova di parity» and an improper heading for
the modulo-9 check. The arithmetic result and adherence to standard Italian therefore
require separate judgements. The tokens/s in the table concern *decode*, including
generated reasoning. The three answers contain different numbers of tokens.
[Initial run](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Corrected run](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Gateway answer](../../evidence/perf/message.json) ·
[Gateway timings](../../evidence/perf/result.json)

## 2. Parameters of the reference profile

The runner uses the AMD Instinct MI50 32 GiB (`gfx906`) with RADV, FP16 KV for keys
and values, mapped into system memory, and Flash Attention active. The process admits
the native context of 1,048,576 tokens. In the warehouse replay via the gateway,
microbatch 32 means the runner can process up to 32 tokens together in one physical
microbatch. That request had 70 prompt tokens and no tokens reused from previous
requests. Quantifying the memory reserved for the cache requires the runner's
allocation data separately.
[Effective arguments and environment](../../evidence/perf/runner-effective.json) ·
[Timings and counts](../../evidence/perf/result.json)

The reference mode sets `reasoning_effort=high` and keeps the reasoning in the
history. The server has reasoning budget, output token count and inference timeout all
set to −1. The thinking recipe published by Qwen uses temperature 1, top-p 0.95, top-k
20, min-p 0, presence penalty 0 and repetition penalty 1. Qwen also documents the
`xhigh` level. The local reference seed is 42. At the same seed, a change in the
scores produced by the runtime can change the sampled sequence.
[Model card and reasoning modes](https://huggingface.co/Qwen/Qwen4-35B-A3B#thinking-control) ·
[Runner command](../../evidence/perf/runner-effective.json)

## 3. Reading criteria

Five tasks cover different uses of Italian. The first asks for the movements of twelve
atlases to be reconstructed and the referent of the final «ne» to be resolved. The
second requires a past counterfactual conditional and a reconstruction of what
happened. The third asks for an explanation to a beginner of how to compare two copies
of a document against the original's hash. The last two require a registry-desk
communication and an interpretation of the temporal threshold "not before Friday". The
expected answers in the protocol serve as a reference and admit correct paraphrases.
Each question has its own observable criteria.
[Tasks, expectations and annotation sheet](../../evidence/italian/casi.json)

The linguistic requirement has a counterexample when an answer alters the meaning of
the task or violates an explicit constraint of standard Italian. For each case the
disputed fragment and the semantic outcome must be shown, distinguishing a grammatical
error, an intrusion from another language, an invented detail and an incorrect
mathematical step. A correct answer attests the success of that single request. The
number of items examined determines the scope of the judgement.

To assess reasoning, what counts is the final answer together with the stream's
separate field and the parameters actually received. The number of tokens generated
measures the work done. Quality must be judged on content. Likewise, context capacity,
number of input or reused tokens, microbatch size and the numeric type of keys and
values are four distinct measures. Prompt reading rate, decode rate and latency to the
visible answer answer different questions.

## 4. Partitive comprehension and the choice of temperature

The selection rule was recorded before the answers. The paired comparison concerns the
library task (IT01), at temperatures 1 and 0.7, with thinking `high`, seed 42, slot 0
cold and all other parameters unchanged. Both requests counted 122 tokens and zero
reused tokens. In both, the model correctly places seven atlases on the trolley and
five in the laboratory, and identifies the latter as the antecedent of «ne». Neither
answer shows an obvious dialect form.
[Selection rule](../../evidence/italian/selezione.txt) ·
[Answer at 1](../../evidence/italian/valutazione-cieca/IT01-Lara.txt) ·
[Answer at 0.7](../../evidence/italian/valutazione-cieca/IT01-Nube.txt)

The grammatical explanation contains, in both cases, one further error beyond the three
requested answers. At temperature 1 the model calls «nessuno» a "post-verbal subject".
In «Il laboratorio non ne ha ancora restituito nessuno» the subject is *il laboratorio*,
while *nessuno* occupies the direct-object position. At temperature 0.7 it calls
«nessuno» masculine plural, although the form is singular, and writes «non potrebbe
averne ricevuti nessuno» instead of «non potrebbe averne ricevuto nessuno». The
temperature reduction did not satisfy the selection criterion. For the different
requirements of the subsequent tasks the official reference temperature of 1 is
retained.
[Transcript at 1](../../evidence/italian/valutazione-cieca/IT01-Lara.txt) ·
[Transcript at 0.7](../../evidence/italian/valutazione-cieca/IT01-Nube.txt)

## 5. Results of the seven short runs

The seven requests were executed through the corrected Vulkan runner. Two agents
performed the qualitative blind annotation, with a single automated evaluator per
answer and no human review. Each agent read the visible answers associated with opaque
codes and applied the rubric. The table's counts concern the task's explicit
requirements. The accuracy of added explanations is recorded separately.
[Judgements on the temperature comparison](../../evidence/italian/giudizi-it01.json) ·
[Judgements on the other five answers](../../evidence/italian/giudizi-estesi.json)

**Table 2. Criteria satisfied and linguistic outcomes of the short answers.**

| Case | Temperature | Thinking | Explicit requirements | Language intrusions | Outcome |
|---|---:|---|---:|---|---|
| IT01 | 1 | `high` | 3/3 | none detected | Referent and counts correct. «Nessuno» classified as subject. |
| IT01 | 0.7 | `high` | 3/3 | none detected | Referent and counts correct. «Nessuno» classified as plural. |
| IT01 | 1 | `xhigh` | 3/3 | yes | Referent and counts correct. The function of «nessuno» stays confused. |
| IT02 | 1 | `high` | 3/3 | yes | Conditional correct. The answer reconstructs that the valve stayed shut and the yard flooded. |
| IT03 | 1 | `high` | 4/4 | yes | SHA-256 comparison applicable. The explanation attributes a history to the files without evidence. |
| IT04 | 1 | `high` | 3/4 | yes | Appointment and confirmation correct. Placeholders prevent direct sending. |
| IT05 | 1 | `high` | 2/3 | yes | The explanation recognizes the threshold. The proposed notice turns it into a deadline. |

At temperature 1 with thinking `high`, the model satisfied **15 requirements out of
17** and completed **3 tasks out of 5**. In **4 answers out of 5** language intrusions
appear. The first case, IT01, satisfies the task's three requirements and contains one
metalinguistic error. In the IT02 conditional, the fragment «lacapacity di deflusso»
embeds an English word in Italian prose.
[IT02 answer](../../evidence/italian/valutazione-cieca/IT02-Vela.txt)

Across the same five items, the decode rate ranges from **35.7 to 38.8 tokens/s**,
with a median of **36.4 tokens/s**. The five answers comprise a total of 8,335 tokens
of reasoning and visible text. The notice case, with two criteria satisfied of three,
reached 36.4 tokens/s. Speed alone does not distinguish a faithful rewording from one
that changes the meaning.
[Timings and counts per request](../../evidence/italian/misure.json)

The targeted check with `xhigh` reran IT01 at temperature 1. It preserved the correct
count and referent, left the analysis of «nessuno» ambiguous, and added hybrid forms
such as «il laboratorio non ne ha mai receivedi». On this input, moving to `xhigh` did
not heal the text. The comparisons across the seven runs concern the runner.
[Targeted check criterion](../../evidence/italian/verifica-thinking.txt)

## 6. A check with greedy decoding

On case IT04, at temperature 1 the model had written «Come probably». On the same
prompt, setting only the temperature to zero and keeping `high`, the model wrote the
email entirely in Italian. It communicated the closure, the appointment change and how
to confirm. It left «[data]», «[telefono]» and a note to delete before sending. The
profile generated 674 tokens, reasoning included, at 37.8 tokens/s. This run shows a
linguistic improvement confined to the email. The task also required text ready to be
sent.
[Targeted protocol](../../evidence/italian/verifica-greedy.txt)

## 7. Italian with 32k, 64k and 128k tokens in cache

The experiment interprets the three depths as 32,768, 65,536 and 131,072 tokens in the
whole input of the first turn, template included. Keys and values use FP16, the
microbatch is 32 and the window stays at 1,048,576 tokens. Each synthetic document
contains the Ginestra case file at the start, the transfer to Isernia around the
middle, and the buy-back at the end. The intervening records describe other materials.
In each condition the first question identifies the department. The second revisits the
full history on the same slot and asks for case file, city, stock and the referent of
«ne». All measurements are single runs, on the same MI50, with no other concurrent
inference.
[Generator, criteria and reuse verification](../../evidence/italian/cache_study.py) ·
[Server configuration](../../evidence/kvcache/invocation.json)

**Table 3.** Cold reading of the first turn and generation in the second. The reused
prefix also includes tokens of the first answer. In each second turn the server's two
counters agree and only 88 tokens require a fresh prefill.

| Initial tokens | Read (min) | Read (tok/s) | Tokens reused | New tokens | Decode (tok/s) |
|---:|---:|---:|---:|---:|---:|
| 32,768 | 3.47 | 157.2 | 32,940 | 88 | 30.1 |
| 65,536 | 8.92 | 122.4 | 65,575 | 88 | 27.5 |
| 131,072 | 23.75 | 92.0 | 131,246 | 88 | 23.3 |

![Cold reading times and follow-up decode rates for the three lengths](../../evidence/italian/tempi-kv.png)

**Figure 1.** Cold reading took from about three and a half minutes to nearly
twenty-four. The decode rate concerns the subsequent turn with the prefix already
available. The two times refer to different operations and requests.
[Data and stream hashes](../../evidence/italian/misure.json)

All three follow-ups retrieve Ginestra, Isernia and 35 stamps. The movement is computed
as 46 − 19 + 8. In the 32k text «ne consume» appears, at 64k «li riacquista/rientra in
dotazione» and at 128k «lo confirmsma» and «riacquista back». Furthermore, the document
text allows the type of stamps bought back to be identified, while the physical
identity of the individual items remains undetermined. All the openings correctly
identify the bindery department. At 32k and 128k they add prose after the JSON block
and therefore fail the automated format check on the whole response. The follow-ups all
provide a readable object, extracted from the Markdown block.

## 8. From correct advice to an incorrect notice

Task IT05 contains the temporal constraint «L'ascensore tornerà in servizio non prima
di venerdì» (*the lift will return to service not before Friday*). The task asks the
model to advise a neighbour who is moving house on Friday morning and to reword the
notice.

> «"Non prima di" lascia aperta la possibilità che il ripristino slitti a sabato o
> oltre» — *"Not before" leaves open the possibility that the repair slips to Saturday
> or later* (explanation to the neighbour).

> «La ditta prevede il ripristino entro venerdì 13 giugno» — *The company expects the
> repair by Friday 13 June* (proposed notice, for a case where the time is still
> uncertain).

A Thursday reopening makes the inversion plain. The original text excludes it. "By
Friday" makes it compatible with the forecast. The model also adds that the time "might
slip", but that qualification does not restore the prohibition on reopening before
Friday. The rubric's first two criteria, concerning the advice, are satisfied. The third
fails precisely in the text intended for the residents. A faithful rewording would be
«L'ascensore potrà tornare in servizio da venerdì. Il giorno e l'orario sono ancora da
confermare.»
[IT05 task and criteria](../../evidence/italian/casi.json)

We reconstructed the sequence from the template and the stream's text fragments up to
the text «La ditta prevede il ripristino» followed by the space and the two asterisks
that open bold. The prefix's 1,906 tokens comprise the reasoning and the already-written
part of the answer. The original generation IDs were not recorded. Sixteen recomposed
newline pairs and the assumption of a final stop token return the same overall count as
the API. The check runs the reconstructed prefix at fixed tokens and queries the
next-token distribution without generating a second answer.
[Reconstruction and token boundaries](../../evidence/finalhead/testa-finale/ricostruzione.json) ·
[Acquisition method](../../evidence/finalhead/testa-finale/README.md)

**Table 4.** Scores of the immediately following token. The rank is computed before
sampling.

| First token of the continuation | Rank among 248,320 | Vulkan score | CPU FP64 score |
|---|---:|---:|---:|
| «entro» | 1 | 24.676926 | 24.676925 |
| «per» | 2 | 19.441565 | 19.441565 |
| «a» of «a partire da» | 23 | 13.592873 | 13.592875 |
| «da» | 62 | 11.406305 | 11.406305 |

We recomputed all 248,320 scores on the CPU using the dequantized Q8_0 rows of the
ordinary head `output.weight` and the same 2,048-component internal vector produced by
Vulkan. The maximum absolute deviation across the vocabulary is 0.00000197. The top
twenty tokens are in the same order. The runner-up, «per», is 5.235 points behind
«entro». Applying softmax to all Vulkan scores at temperature 1, before top-k and
top-p, the probability of the single token «entro» is **98.73%**. The alternatives
beginning with «a» and «da» occupy positions 23 and 62 respectively, beyond the top-k
threshold set at 20. On **that prefix**, greedy decoding too would have chosen «entro».
A greedy generation restarted from the question might instead follow a different path.
[Raw FP32 scores](../../evidence/finalhead/testa-finale/misura-20261207-131430/)

The result verifies the final multiplication against the local, already-quantized
weights. The origin of the semantic preference — in the learned weights, in the
quantization, or in the layers that formed the internal state — remains to be
distinguished. The ranks concern the first token of each alternative, and the
probability of a complete sentence would require a separate measurement.
[Ranks](../../evidence/finalhead/testa-finale/misura-20261207-131430/punteggi.tsv) ·
[Full FP64 projection](../../evidence/finalhead/testa-finale/misura-20261207-131430/confronto-vocabolario.json)

The server confirms `speculative.types=none`. The auxiliary MTP head, present in the
GGUF, was inactive. The sampler worked on the main model's scores. A community adapter
modifies the final projection to suppress foreign words in a monolingual context. Its
published objective differs from the semantic error between two Italian expressions.
The adapter was not applied in the local runs. Users of the official checkpoint have
documented language intrusions with other engines, hardware and precisions as well.
[Effective settings](../../evidence/kvcache/props.json) ·
[Multilingual adapter](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA) ·
[Reports with test conditions](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)

## 9. The notice on the ROCm backend

To the same MI50 we sent the IT05 request, already archived by Vulkan, to the HIP/ROCm
7.2 runner. The bodies and rendered prompts coincide. Native window, FP16 precision for
K and V, microbatch 32, thinking `high`, empty history and seed 42 are the same. ROCm
uses host KV with `--no-kv-offload`. Vulkan accesses mapped KV. The ROCm server loaded
the model, accepted the request and exited at the start of the prefill. The kernel
records a `segfault` inside `librocblas.so.5.2.70200`. The client received the HTTP 200
header and zero text. This condition produced no comprehension judgement.
[Client error](../../evidence/rocm/error.json) ·
[Kernel log](../../evidence/rocm/kernel.txt) ·
[ROCm configuration](../../evidence/rocm/invocation.json)

The earlier ROCm success concerned the **warehouse at microbatch 1**. In that answer the
same GGUF notes «Pezzi riacquistati (entrano in magazzino)» and computes 278. For the
**notice at microbatch 32**, the ROCm attempt is recorded as an execution error and is
excluded from the count of linguistic judgements. ROCm's semantic outcome on the Friday
case therefore remains open.
[ROCm answer on the warehouse](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json) ·
[ROCm outcome on the notice](../../evidence/italian/errori-infrastruttura.json)

## 10. Conclusions

The warehouse and lift cases show where two errors manifest during inference. In the
first, an operation internal to the experts diverged from the numerical reference, and
fixing the Vulkan path recovered the inbound movement and the total. In the second, the
sentence intended for the public inverted a threshold that the model had explained
correctly a few lines earlier. The output-head check localized a strong preference for
«entro» and verified the arithmetic correctness of the projection on that internal
state. How much the internal representations and the head's weights contribute to that
preference remains open.

To assess use in Italian, the decisive distinction is between individual tasks.
Identifying the 35 stamps even at 128k is a positive outcome on fact retrieval. Writing
"by Friday" is a counterexample on rewording fidelity. Five chosen items and one
synthetic document at three depths allow both outcomes and their costs to be
documented, but not the frequency of errors in everyday Italian to be estimated.

**Contributions.** Lele defined the standard-Italian requirement and the
stop-at-first-error rule for a configuration. The measurement harness, the analysis and
the drafting received assistance from Codex.
