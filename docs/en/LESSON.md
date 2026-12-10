# Lesson — "The model speaks Friulian": how to find, verify and fix a computation error in an AI model

*A lesson in computer science applied to AI, built on a real case (December
2026) and on the model's actual answers.*

🇮🇹 *Italiano: [../it/LEZIONE.md](../it/LEZIONE.md)* · Technical diary index:
[INDEX.md](INDEX.md) · The suite that came out of it:
[scripts/validation](../../scripts/validation/README.md)

---

## What you will learn

- Why an **arithmetic error** inside a graphics card can show up as a
  **language error**.
- How to get from a vague symptom ("the model talks strangely") to one
  specific matrix multiplication that is wrong by 68%.
- What a **counterexample**, an **independent reference**, a **token-fixed
  trace** and a **calibrated test bench** are, and why each is needed.
- Why a problem has to be verified **on two levels**, numerical and semantic,
  and why neither is enough on its own.

No maths beyond percentages is required. Technical concepts are explained in
the boxes.

---

## 1. The few concepts you need

> **A language model is a chain of multiplications.**
> Each word becomes a list of numbers. The model passes it through dozens of
> *layers*. In each layer it multiplies those numbers by large tables of
> *weights* (matrices). At the end it gets a score for every possible word
> and picks the next one. For the machine, understanding a sentence means
> doing billions of correct multiplications.

> **Quantization.** The original weights are numbers with many digits. To
> fit them on a 32 GB card they are compressed to a few bits: `IQ4_XS` uses
> about 4 bits per weight, `Q5_K` about 5. It is like rounding: some
> precision is lost, in a controlled way.

> **Backend and driver.** The same program (llama.cpp) can compute on the
> **CPU**, on the AMD card through **ROCm**, or through **Vulkan**, a
> language common to all graphics cards. Under Vulkan sits the **driver**
> (here *Mesa RADV*), which translates instructions into the card's machine
> code. Every level of that stack can be wrong.

> **Experts and router (MoE).** Qwen4-35B-A3B does not use all its weights
> for every word. It has 256 "experts", small networks, and for each word a
> **router** picks 8 of them. If the information reaching the router is
> dirty, it picks different experts, and the error spreads.

> **Integer dot product (int-dot).** A shortcut. Instead of multiplying
> decimal numbers, the card multiplies small integers, which is much faster,
> and rescales the result. If the shortcut is written or translated wrongly,
> the result is wrong **silently**.

---

## 2. The symptom: a trivial question, an answer in Friulian

On 7 December the model, just put into production, was asked this question in
Italian:

> *Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi **e ne
> riacquista 35**. Calcola la giacenza finale, mostra i passaggi e verifica
> con un secondo calcolo.*
>
> (A warehouse receives 17 crates of 23 items. It sells 148 items **and buys
> back 35 of them**. Compute the final stock, show the steps and verify with
> a second calculation.)

The right answer is **278**: 17 × 23 = 391, minus 148 = 243, plus 35 = 278.
The Italian «ne» is a **partitive pronoun**: *ne riacquista 35* means *buys
back 35 of those items*.

The model answered (verbatim):

> **Giacenza finale: 243 pezzi**
> Passaçs:
> 1. **Magnazîn al ricev**: 17 casse × 23 pezzi = **391** pezzi
> 2. **Al ven**: **148** pezzi → 391 − 148 = **243**
> 3. "Ne riacquista 35" → **0 stâts dentri** → giacenza e reste **243**

Two defects, which must be **kept apart**:

1. **language**: «Magnazîn», «al ven», «stâts dentri» are not Italian. They
   are Friulian, or something resembling it;
2. **meaning**: the model decided that «ne riacquista 35» is worth **zero**
   and closed at **243**. Every calculation it does is exact: what is wrong
   is the **understanding**.

The hidden reasoning field, where the model "thinks" in English before
answering, shows how the two are connected:

> *"The user is writing in what appears to be **Friulian**…"*
> *"**«ne» is negation in Friulian («not»)**. Hmm."*

The model **fails to recognize Italian** and takes it for Friulian. It reads
«ne» as the Friulian negation, so it understands "does *not* buy back 35".
And since it believes the user writes Friulian, it answers in Friulian.

> **Lesson 1 — A language symptom is not a language cause.** The defect
> presents itself as "the model does not understand Italian". The temptation
> is to fix it with words in the prompt. We will see it was a
> multiplication.

> **Lesson 2 — Keep the counterexample; do not retry.** At the first error,
> stop asking again in the hope of a better answer. Save the request, the
> answer, the reasoning and the timings. One wrong answer is enough to show
> the system *can* fail. A right answer only shows that it went well that
> time.

---

## 3. Ruling out the easy causes, one at a time

Before suspecting the driver of a graphics card, the more likely explanations
must be eliminated. Each test removes one suspect (Step 9):

| Suspect | Test | Outcome |
|---|---|---|
| corrupted file | SHA-256 of the weights | identical to the original → **ruled out** |
| tokenizer, chat template, transport | comparison of IDs and of the 412 visible characters | identical → **ruled out** |
| **the weights themselves** | **same file, same card, but on ROCm** | **«Pezzi riacquistati», 278, correct Italian** → **ruled out** |
| the prompt | four different language instructions | partial improvements, no fix → *reduced*, not eliminated |
| temperature | temperature zero | **worse**: the model oscillates between 243 and 278 *within the same answer* and loops (20 repeats of a 460-chunk block) |
| microbatch | only `--ubatch-size` changed, 32 → 1 | the number flips from 278 to **243** → **a clue** |

The last two rows teach the most.

- **The microbatch** is how many tokens the card processes together.
  Mathematically it should change nothing. If it changes the answer, some
  computation depends on **how** numbers are grouped. That is no longer
  language: it is arithmetic.
- **Temperature zero** is not "safer". It always picks the highest-scoring
  token, so if that score is wrong, the error repeats identically every
  time. It is an amplifier.

Two facts remain: **the same file answers well on ROCm and badly on Vulkan**,
and on Vulkan **the answer depends on how the computation is grouped**. Both
point the same way: a computation error on the Vulkan path.

> **Lesson 3 — Change one thing at a time.** The microbatch 32 vs 1
> comparison is valuable because **everything else** (program, environment,
> request) was identical. Change two things, and you cannot tell which one
> mattered.

---

## 4. Going numeric: verification at the level of numbers

### Why you do not compare answers

Two generated answers diverge after three words, because each chosen word
changes all the following ones. Comparing them does not tell you where the
difference starts. You must compare **the same computation on the same
data**.

### The token-fixed trace

A recorder was built (Step 10) that:
- feeds **the same token IDs** to CPU, ROCm and Vulkan;
- advances **one token at a time**, resetting state for each text;
- records, for every position and each of the 40 layers, the chosen
  experts, the intermediate tensors and the final scores.

Before trusting the recorder, it was checked: on every backend, the same 16
initial tokens produce **bit-identical** scores. The recorder is
deterministic.

### The independent reference

Comparing Vulkan with ROCm only tells you they differ, not which one is
wrong. You need an **arbiter**. The first layer's expert block was
recomputed **in double precision (FP64)**, directly from the file's weights,
by a separate program. The measure is the **relative error**:

> error % = 100 × ‖result − reference‖ / ‖reference‖

One decisive methodological detail: each backend is compared with a
reference computed **on its own input**. That way an error accumulated
*before* the block does not contaminate the measurement *inside* it. One
thing is measured at a time.

### What the numbers say

**The router is innocent.** Across 1,920 Italian and 1,800 English decisions,
on all three backends, the router always picks the right 8 experts for the
input it receives. Its matrix error is 4 × 10⁻⁸: its weights are FP32, not
compressed, and never travel the shortcut.

**Where it blows up.** Along the first layer, compared with the CPU:

| Point in the computation | CPU ↔ ROCm | CPU ↔ Vulkan |
|---|---:|---:|
| input | 0% | 0% |
| attention output | 0.014% | 1.57% |
| router input | 0.088% | 1.62% |
| **expert block output** | **0.97%** | **42.29%** |

Up to the router everything is nearly identical; then the expert output jumps
to 42%. The fault is **inside** the expert block.

**The isolated operation.** The `MUL_MAT_ID` operation (the expert
multiplication) was called on its own, outside the model, with **the same
input bytes** taken from the token «ne». In the Vulkan runs **one single
option** changes: the integer shortcut on or off.

| Projection | Weights | ROCm | **Vulkan** | Vulkan, shortcut off |
|---|---|---:|---:|---:|
| `gate` | IQ4_XS | 0.544% | **67.72%** | 0.0000114% |
| `up` | IQ4_XS | 0.605% | **71.67%** | 0.0000126% |
| `down` | Q5_K | 0.946% | 0.0000205% | 0.0000205% |

And the ratio between the result's magnitude and the correct one:

| | `gate` | `up` | `down` |
|---|---:|---:|---:|
| Vulkan | **0.497** | **0.487** | 1.000 |

**The result has about half the magnitude it should have.** This is not
noise. It is a systematic loss of half the amplitude, only for IQ4_XS weights
and only on the integer path.

> **Lesson 4 — Narrow down until the error has nowhere to hide.** From the
> whole model to one layer, to one block, to one operation with identical
> bytes. To measure `down` without the echo of `gate`'s and `up`'s errors,
> its input was **rebuilt in FP64 and rounded exactly once**. Without that
> precaution `down` would have looked broken too, and we would have hunted
> three bugs instead of one.

---

## 5. From a multiplication to a language: the full chain

1. The IQ4_XS `gate` and `up` projections lose about half their magnitude.
2. The first layer's expert block output is wrong by 58% on the token «ne».
3. From the second layer, the router receives dirty numbers and picks
   different experts. At some layers ROCm and Vulkan share **no** expert at
   all.
4. The next-token distribution diverges. Symmetric KL divergence, which
   measures how far apart two probability distributions are, is **1.7**,
   against **0.06** between CPU and ROCm.
5. The model **no longer recognizes Italian** and classifies it as Friulian.
6. It reads the partitive «ne» as a **negation**.
7. It answers **243 instead of 278**, in Friulian.

An error in one multiplication becomes, seven steps later, a failure to
understand a language.

> **Why Italian?** The error was there in English too: on the word «back» in
> «buys back», the output was 40% off. But the model is stronger in English.
> With slightly dirty numbers it holds in English, while in Italian it slides
> towards neighbouring languages: Friulian, Occitan, dialects. **Italian is
> the more sensitive detector.** For anyone working with models in a
> less-dominant language, that is an advantage: you notice faults earlier.

---

## 6. The fix and how it was verified

The fix is one environment variable,
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`, which turns the shortcut off. It was
applied **only** to the affected model (Step 11).

How it was verified:
- **Against the case that already failed**, not a convenient new one: a
  **byte-identical** request with the same seed, where only that variable
  changes. Result: **278**, «Pezzi riacquistati (rientro in magazzino)»
  (*items bought back, returning to the warehouse*), readable Italian. The
  broken model had generated 2,820 tokens to get it wrong; the fixed one
  uses 976 to get it right.
- **On the process that actually answers.** It is not enough for the catalog
  to say the right thing: the environment of the running program is read
  from `/proc` to check that the variable is there.
- **Writing down what it did *not* fix.** Form errors remained («dalla fine
  al inizio»), as did a wrong explanation ("addition and subtraction are
  commutative"). The comprehension defect was fixed; perfect Italian was
  not. Saying so prevents declaring victory too early.

---

## 7. The real culprit: the driver, and the test bench

The variable worked around the problem, but **whose fault was it**:
llama.cpp, the file, the card?

The problem was reported to llama.cpp (issue #34142). Another user reproduced
it on a Radeon Pro VII, which has the same chip. The Vulkan maintainer, on
the same card with a much newer driver (Mesa 27.0-dev), **could not**. That
left two hypotheses: our specific file, or a driver bug already fixed.

To decide without touching production, **Collaudo** was built: a Docker test
bench that
- **rebuilds the production build byte-for-byte from source**;
- changes **only the Mesa driver**;
- runs on the same card and the same kernel.

**Before using the bench, it was calibrated.** The variant with the
production driver (24.2.8) had to reproduce the bug **exactly**, and it did.
With the shortcut on, the warehouse question on the host had come back as
"278" but in dialect:

> *«Al invece di separare le **operaziuni**, calcolauni in **manera** netta dei
> moviménti… Pezzi netti **usciuti** dal magazzino… (**corrispònduni** a circa
> 12,09 casse)»*

Inside the container, the `controllo` variant produced the same forms
(«usciuti», «corrispònduni», «doi calcoli»). Only then do the results of the
other variants mean anything.

| Mesa driver | SC117 model, shortcut on | Original Unsloth model, shortcut on |
|---|---|---|
| **24.2.8** (production) | number right, **Italian in dialect** | **broken**: loops on *"The user's request is a complex task involving a specific calculation…"* and, on the English question, **echoes the question** instead of answering |
| 25.2.8 | ✅ 278, clean Italian | ✅ |
| 26.3.1 | ✅ | ✅ |
| 26.3.2 (built from official sources) | ✅, including the full production configuration (1M context, 29,000-token prompt) | ✅ |

Conclusions:
- **Not the file.** Unsloth's original breaks even worse.
- **Not llama.cpp.** The same sources are correct with the newer driver.
- **It is Mesa 24.2.8**, fixed from 25.2.8 onwards. The maintainer was
  right.

The **English** control also confirmed Step 10: with the broken driver,
Unsloth's model failed the English question too. The fault is in the
numbers, not in the language.

> **Lesson 5 — The bug may live in the lowest layer of the stack.** Between
> the question and the answer sit the model, the program, the backend, the
> driver and the card. The defect was in the driver, the layer farthest from
> the symptom. Finding it took a bench where **one layer at a time** could be
> changed, after calibrating it on the known case.

> **Lesson 6 — A test bench must be calibrated like a measuring
> instrument.** Had the production-identical variant not reproduced the bug,
> the "green" results of the other variants would have proved nothing.

---

## 8. Two levels of verification, and why you need both

| | **Numerical** level | **Meaning** level |
|---|---|---|
| Question | are the computations right? | do the answers still make sense? |
| Tools | FP64 reference, isolated operation, `test-backend-ops` | questions with one checkable answer, language, needle in a haystack, loops |
| Finds | the **cause** | the **damage** |
| Weak spot | does not tell how much the error matters for answers | the model can be wrong inside and still print the right number (278 in dialect) |

The SC117 case with the shortcut on shows this well: the number is right, the
language is broken, the internal numbers are 70% off. A purely numerical
check would not have told how serious the damage was. A check of the final
numbers alone would have said "all fine".

---

## 9. The method, in eight rules

1. **Keep the counterexample** and stop retrying.
2. **Separate comprehension from language.** Two defects count as two.
3. **Rule out easy causes one at a time**, changing one thing per test.
4. **Compare the same computation on the same bytes**, not two generated
   answers.
5. **Use an independent reference** (FP64), not a second defendant.
6. **Verify the fix against the case that already failed**, on the process
   that actually answers.
7. **Calibrate every instrument**: the recorder, the test bench, the
   detectors. A test that cannot fail is not a test.
8. **State limitations** next to the numbers.

These rules became code in the
[validation suite](../../scripts/validation/README.md). It sends the
partitive-«ne» questions with their English controls, looks for dialect,
loops and echoed questions, and can add the numerical comparison through
`test-backend-ops`. First of all, it calibrates itself on these same real
answers: it must flag the 7 December Friulian answer and the Mesa 24.2.8
answers as broken, and every other answer as healthy.

**How the calibration went (10 December).**
- **Numeric level.** `test-backend-ops` finds 111 IQ4 failures with driver
  24.2.8 and none with 26.3.2.
- **Meaning level, live.** With the broken driver the verdict is red. On a
  **new** question, *«Ho 40 mele. Ne mangio 5, ne regalo 12… e poi ne compro
  altre 9»* ("I have 40 apples, I eat 5 of them, give away 12 of them… then
  buy 9 more"), the model answers **14 instead of 32** and explains: *«"Ne"
  pareci esser "minus" (töj) in li calcol»*. It is the same error, reproduced
  on a sentence it had never seen. With the new driver the verdict is green.
- **In production the first run came back red, and the suite was wrong.**
  The answer was a correct 278, followed by a note with the alternative
  reading "243 − 35 = 208", and the "known wrong answer" rule fired on that
  243. The rule was fixed, and that answer joined the calibration as a case
  that must pass. Second run: green, 7 / 7.

Verification tools make mistakes too. That is why they are calibrated and
checked again, exactly like the model.

---

## 10. Questions to check your understanding

1. Why was changing the microbatch, which mathematically should change
   nothing, such a decisive clue?
2. Why was comparing Vulkan with ROCm not enough, and what did the FP64
   recomputation add?
3. The router picked different experts on Vulkan. Why was it innocent
   anyway?
4. Why was `down`'s input rebuilt in FP64 and rounded exactly once before
   measuring it?
5. Why *had* the production-identical variant of the bench to fail?
6. The SC117 model with the broken driver answered 278. Why was that not
   enough to say it worked?

<details>
<summary>Answers</summary>

1. Because it reveals a dependency on **how** the computation is grouped: an
   arithmetic symptom, not a linguistic one.
2. Two disagreeing backends only show that they differ. The FP64 reference,
   computed independently from the weights, shows **which** one is wrong and
   by how much.
3. Because for its input it always picked the right 8 experts (0 violations
   in 3,720 decisions). It picked different experts because it **received a
   dirty input** from the earlier layers.
4. To separate `down`'s own error from the error inherited from `gate` and
   `up`. That showed `down` was healthy.
5. To calibrate the bench: if it does not reproduce the known fault, its
   green results prove nothing.
6. Because the language was broken and the internal numbers were wrong. The
   right number was a lucky coincidence, not proof of correctness. That is
   why both levels of verification are needed.

</details>

---

*Sources: Steps 8–12 and 18 of this repository, with the evidence in
`evidence/`; issue
[ggml-org/llama.cpp#34142](https://github.com/ggml-org/llama.cpp/issues/34142).*
