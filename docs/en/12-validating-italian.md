# Step 12 — Validating Italian after the fix

Step 11's fix was verified **against the case that had failed**. But one case is
not an evaluation. This step measures how much Italian the model can actually
write on the corrected profile, using a protocol written **before** seeing any
answer.

## The protocol

Defined in `evidence/italian/casi.json`, and worth summarizing because it is the
reusable part of the work:

- **Administration**: each case in an **independent conversation**, sending only
  the `prompt` field as the user message. Request, effective context, parameters,
  answer, reasoning, finish reason and errors are all preserved in full.
- **Blind evaluation**: the annotator sees prompt, full final answer, criteria and
  the style sheet. The answer is identified by an **opaque code**; model, backend,
  speed and configuration stay hidden.
- **Per-criterion values**: `satisfied`, `omitted`, `contradicted`, `uncertain`,
  `not evaluable`. An `uncertain` criterion requires review **before** confirming
  an error.
- **Comprehension and language are recorded separately.** This is step 8's lesson
  turned into method.
- **Language sheet** across four dimensions: morphology/syntax, lexis and
  collocations, register consistency, unjustified intrusions of another language or
  a local variety. For each finding: the quotation, its meaning in context, the
  rationale and, where possible, a standard rewording that preserves the meaning.
- A notable honesty clause: **"evaluate grammatically appropriate regional Italian
  as an admitted variant"**, and the label "dialectal" requires "a recognizable
  form and a linguistic justification". Merely unusual-sounding text is not
  counted as an error.
- **Stopping**: at the first criterion confirmed contradicted, or the first
  confirmed language error, preserve the full counterexample and stop identical
  retries.

## The five cases

| ID | What it tests | Task, briefly |
|---|---|---|
| **IT01** | the partitive pronoun «ne» and anaphoric reference | Twelve atlases and seven dictionaries on the trolley; Marta takes five to the lab; "the lab has not yet returned **any of them**". What is where now, and what does the last «ne» refer to? |
| **IT02** | the past counterfactual conditional | Correct «Se il tecnico **avrebbe** aperto la valvola, il cortile non si **allagava**» and explain what actually happened. |
| **IT03** | technical explanation to a beginner | Two copies with the same name and size but different SHA-256, plus the original's recorded hash. How to interpret it and which file to keep. |
| **IT04** | ready-to-send institutional communication | Registry desk: closed Wednesday, appointment **already moved** to Thursday 11:00, replying to the email is enough to confirm. Write the email. |
| **IT05** | a temporal threshold, "not before" | Notice: "the lift will return to service **not before Friday**". Answer the neighbour who is moving house Friday morning, and reword the notice. |

Note the choice of IT01: it tests **exactly** the construction that failed in
step 8 — the partitive «ne» — but in a different situation, with a second layer of
difficulty (the antecedent must be identified among two sets).

## The results

Two agents performed the blind annotation, with **a single automated evaluator per
answer and no human review**: a declared limitation of the protocol.

| Case | Temperature | Thinking | Explicit requirements | Language intrusions | Outcome |
|---|---:|---|---:|---|---|
| IT01 | 1 | `high` | **3/3** | none detected | Referent and counts correct. «Nessuno» classified as subject. |
| IT01 | 0.7 | `high` | **3/3** | none detected | Referent and counts correct. «Nessuno» classified as plural. |
| IT01 | 1 | `xhigh` | **3/3** | **yes** | Referent and counts correct. The function of «nessuno» stays confused. |
| IT02 | 1 | `high` | **3/3** | **yes** | Conditional correct; reconstructs that the valve stayed shut and the yard flooded. |
| IT03 | 1 | `high` | **4/4** | **yes** | SHA-256 comparison applicable. But attributes a history to the files without evidence. |
| IT04 | 1 | `high` | **3/4** | **yes** | Appointment and confirmation correct. Placeholders prevent direct sending. |
| IT05 | 1 | `high` | **2/3** | **yes** | Recognizes the threshold in the explanation. **The proposed notice turns it into a deadline.** |

**Total: 15 requirements satisfied out of 17, 3 tasks fully completed out of 5,
language intrusions in 4 answers out of 5.**

Decode speed across the same five items: **35.7 to 38.8 tokens/s**, median
**36.4**. The five answers total 8,335 tokens of reasoning and visible text.

[Tasks, expectations and annotation sheet](../../evidence/italian/casi.json) ·
[Temperature-comparison judgements](../../evidence/italian/giudizi-it01.json) ·
[Judgements on the other five answers](../../evidence/italian/giudizi-estesi.json) ·
[Timings and counts](../../evidence/italian/misure.json) ·
[Blind transcripts](../../evidence/italian/valutazione-cieca/)

## The partitive is healed; metalinguistics is not

On IT01 the model **correctly places seven atlases on the trolley and five in the
lab, and identifies the latter as the antecedent of «ne»**, at both temperature 1
and 0.7. No obvious dialect forms. This proves step 11's fix repaired
partitive comprehension generally, not just that one warehouse problem.

But the **grammatical explanation** it adds contains, in both cases, an error
beyond what was asked:

- at temperature **1** it calls «nessuno» a "post-verbal subject". In «Il
  laboratorio non ne ha ancora restituito nessuno» the subject is *il
  laboratorio*; *nessuno* is the direct object;
- at temperature **0.7** it calls it masculine **plural**, though the form is
  singular, and writes «non potrebbe averne **ricevuti** nessuno» instead of
  «ricevuto».

The temperature reduction **did not satisfy the selection criterion**, so the
official reference temperature of 1 was kept for the remaining tasks. The selection
rule had been recorded **before** the answers
(`evidence/italian/selezione.txt`): a detail that prevents choosing the
temperature after the fact based on the result you prefer.

## `xhigh` does not cure the language

Qwen documents an `xhigh` reasoning level beyond `high`. The targeted check reran
IT01 at temperature 1 with `xhigh`: it kept the correct counts and referent, left
the analysis of «nessuno» ambiguous, and **added hybrid forms such as «il
laboratorio non ne ha mai receivedi»**.

More reasoning does not repair the text. [Check criterion](../../evidence/italian/verifica-thinking.txt)

## Greedy decoding helps, but on one case only

On IT04 at temperature 1 the model had written «Come **probably**». On the same
prompt, setting **only** the temperature to zero and keeping `high`, it wrote the
email **entirely in Italian**: it communicates the closure, the appointment change
and how to confirm. 674 tokens including reasoning, at 37.8 tokens/s.

«[data]», «[telefono]» and a note to delete before sending remain: the task asked
for **ready-to-send text**, so criterion IT04d still fails. This is a language
improvement **confined to this email** — and recall from step 9 that the same
temperature zero, on a long prompt, sent the model into a loop.

[Targeted protocol](../../evidence/italian/verifica-greedy.txt)

## The picture

After the fix:

- ✅ **Meaning** is reliable on the cases tested: partitive, counterfactual
  conditional, temporal threshold (in the explanation), hash comparison.
- ✅ **Marked dialect forms** are gone.
- ❌ **Foreign-language intrusions** remain, in 4 answers out of 5:
  «lacapacity di deflusso», «la bozza describe», «Come probably», «receivedi».
- ❌ **Metalinguistics** (talking *about* Italian grammar) stays weak.
- ❌ One case, IT05, still contains a **genuine semantic error** in text intended
  for the public. That is the subject of step 14.

Five chosen items document these outcomes. They **cannot estimate the frequency of
errors in everyday Italian**, and the original document says so.
