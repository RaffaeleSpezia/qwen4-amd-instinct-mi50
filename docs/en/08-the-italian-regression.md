# Step 8 — Qwen4 in production, and the Italian problem appears

On 6 December, after step 7, the catalog was changed: Qwen4 became the MI50's
default model for OpenCode, on the `mi50-vulkan-mapped-kv` runtime. On the morning
of 7 December an ordinary question was asked in Italian, and the model **produced
garbled language and changed the meaning of the sentence**.

## The question

> *Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35.
> Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo.*
>
> (A warehouse receives 17 crates of 23 items. It sells 148 items and buys back 35
> **of them**. Compute the final stock, show the steps and verify with a second
> calculation.)

The expected answer is **278**: 17 × 23 = 391 items, minus 148 sold = 243, plus 35
bought back = 278. The Italian «ne» is a **partitive pronoun**: *ne riacquista 35*
means *buys back 35 of those items*.

## What came back: the CLI answer

From the OpenCode session, verbatim:

> **Giacenza finale: 243 pezzi**
>
> Passaçs:
> 1. **Magnazîn al ricev**: 17 casse × 23 pezzi = **391** pezzi
> 2. **Al ven**: **148** pezzi → 391 − 148 = **243**
> 3. "Ne riacquista 35" → **0 stâts dentri** → giacenza e reste **243**
>
> Verifiche (**secont ordin**): 243 + 148 = **391** ✓ — al è il stoc dal magnazîn.
>
> > Note: se "ne riacquista 35" al vegne dî "al riacquista 35" (nuove mercj), la
> > giacenza e sarès 391 + 35 − 148 = **278**.

Two **distinct** defects, and the distinction is the heart of everything that
follows:

1. **The language**: «Magnazîn al ricev», «al ven», «stâts dentri», «secont
   ordin», «al vegne dî», «nuove mercj» are not Italian. They are Friulian, or
   something resembling it.
2. **The meaning**: the model decided that «ne riacquista 35» amounts to **zero
   items** and closed the account at **243**. This is not an arithmetic error —
   every calculation it performs is exact — it is an error in **understanding the
   pronoun**.

The second is far more serious than the first. Dialect text is noticeable; a wrong
number with coherent steps is not.

## The same thing from the gateway, without OpenCode

To rule out the CLI, the question was re-sent directly to the gateway API. Same
outcome:

> **Ipotesi:** "ne riacquista 35" = il magazzino *non* effettua nuovi arrivi di 35
> pezzi (quindi arrivi totali = solo le 17 casse iniziali).
>
> **Passo 1 – Calcolà le arrivi totali** · 17 casse × 23 pezzi cadauna = **391**
> **Passo 2 – Sotrazione** · Venditi: **148** · Riacquisti (arrivi nouveau): **0**
> **Passo 3 – Giacenza finale** · 391 − 148 − 0 = **243 pezzi**
>
> **La giacenza finale est de 243 pezzi.**

It is not the CLI. It is the model.

[CLI answer](../../_materiale-155/qwen4-20261206/runs/20261207-opencode-italiano/opencode-events.jsonl) ·
[Direct gateway answer](../../evidence/italian/direct-message.json)

## The internal reasoning explains the error chain

This is the most valuable piece of evidence in the whole step, and it sits in the
`reasoning_content` field, separate from the visible text. The model reasons **in
English**, and writes:

> *"The user writes in a mix of Italian and Occitan (or a neologism)"*
>
> *"«ne riacquista» = doesn't restock"*

and in the OpenCode variant:

> *"The user is writing in what appears to be **Friulian** (a Romance language
> spoken in northeastern Italy)"*
>
> *"«riacquistâ» in Friulian means to buy back/restock. So «ne riacquista 35» =
> doesn't restock 35? … **«ne» is negation in Friulian («not»)**. Hmm."*

So the chain is:

1. The model **fails to recognize Italian** and classifies the input as Friulian
   or Occitan.
2. It therefore reads «ne» not as the **Italian partitive** but as the **Friulian
   negation particle**.
3. So «ne riacquista 35» becomes «does *not* buy back 35» → zero movement → 243.
4. And, having decided the user writes Friulian, **it answers in Friulian**.

The dialect and the wrong number are not two independent defects: they are **the
same defect seen from two sides**. Once the model has misidentified the language,
the semantic error follows necessarily. That makes the real question much more
interesting: *why* did it misidentify a perfectly ordinary Italian sentence?

Note that the model **is not ignorant**: it knows «riacquistâ» means to buy back,
it knows «ne» negates in Friulian, and in the visible text it spontaneously adds
the note «if it means *buys back*, then it is 278». It had the right knowledge and
made the wrong decision.

## What was already known, and what was new

From step 6 it was already known that on 6 December, on Vulkan with microbatch 32
and the short 70-token prompt, the model had answered **278** (correct) while
writing «Calcolo dla giacenza finale» (dialect). So:

| Date | Backend | Microbatch | Prompt | Result | Language |
|---|---|---:|---|---:|---|
| 6 Dec | ROCm 7.2, host KV | 1 | 70 tokens | **278** ✓ | **correct Italian** |
| 6 Dec | Vulkan, sysmem | 32 | 70 tokens | 278 ✓ | dialect |
| 6 Dec | Vulkan, mapped KV | 32 | 70 tokens | 278 ✓ | dialect |
| 7 Dec | Vulkan, production (gateway) | 32 | 10,667 tokens | **243** ✗ | dialect / Friulian |
| 7 Dec | Vulkan, mapped KV, isolated | 1 | 70 tokens | **243** ✗ | dialect + two Chinese characters |

Read it this way: **the language defect was there from the first Vulkan launch**;
the meaning error appeared when the configuration changed (long prompt, or
microbatch 1). And above all: **on ROCm, with the same weights on the same card,
there was neither.**

That table is what pointed the investigation at the **runtime** rather than the
weights.

## The rule that saved time

The evaluation rule from step 0 had a concrete effect here: at the first
counterexample, **identical retries stop**. No "let's try again and see if it goes
better". The counterexample is preserved in full — request, stream, reasoning,
timings — and the next step must do one of two things: isolate a precise cause, or
verify a concrete change against the case that already failed.

Step 9 does the first of those two, ruling out every easy explanation one at a
time.
