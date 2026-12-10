# Validation suite: numbers and meaning

🇮🇹 *Italiano: [LEGGIMI.md](LEGGIMI.md)* · The story behind it:
[Lesson](../../docs/en/LESSON.md)

This suite checks that a model served by a GPU **computes correctly** and
**answers with meaning**. Run it after every change in the stack: driver,
llama.cpp build, model, quantization or settings.

It comes from a real case. A Mesa RADV 24.2.8 bug made an IQ4_XS matrix
multiplication lose about half of its result. Instead of raising an error, the
model started writing Friulian and read the Italian partitive «ne» as a
negation.

## The two levels

| Level | What it does | What it finds | Limit |
|---|---|---|---|
| **1. Numeric** (optional) | llama.cpp's `test-backend-ops` computes the same operators (`MUL_MAT`, `MUL_MAT_ID`) on the GPU and on the CPU and compares them | the **cause**, independent of language | does not tell how much the error matters for the answers |
| **2. Meaning** | 6 questions with **exactly one** checkable answer (3 Italian ones built on the partitive «ne», each with an English control) and a ~29k-token **needle in a haystack** | the **damage**: wrong answer, dialect, foreign script, loops, echoing the question | a model can miscompute internally and still print the right number, which is why level 1 exists |

**How to read the results:**
- **both languages** fail → suspect the computation;
- **only Italian** fails → suspect language handling, but run level 1 before
  concluding.

The bug shows up in Italian before it shows up in English: a model that is
weaker in a language slides away from it as soon as the numbers get dirty.

## Usage

```bash
# 1) calibrate the detectors on real archived answers (no GPU, no server)
python3 calibrate.py                       # must print CALIBRATED (38 cases)

# 2) validate an OpenAI-compatible server (llama-server, a gateway...)
python3 validate.py --url http://127.0.0.1:18081 --label "mesa-26.3.2 int-dot off"

# 3) with the numeric level (needs a llama.cpp build with LLAMA_BUILD_TESTS=ON)
python3 validate.py --url http://127.0.0.1:18081 --label "mesa-26.3.2" \
    --backend-ops /path/build/bin/test-backend-ops --backend Vulkan0
```

**Output:**
- a report in `validation-report/<label>.md` and `.json`, with a
  **GREEN/RED** verdict, a hint on where to look, the answers (their last
  lines) and the speeds;
- exit code 0 only if the verdict is green.

**Defaults:** `temperature 0`, `seed 42`. At temperature zero the model always
picks the highest-scoring token. If that score is wrong, the error repeats
identically (Step 9), which is exactly what we want here: the defect has to
show up.

## Rules the suite enforces

1. **Calibrate first, trust second.**
   - `calibrate.py` replays 38 real answers: the Step 8 Friulian answer, the
     36 answers from Step 18, and a correct production answer that an earlier
     version of the suite flagged by mistake.
   - It fails if a detector misses a broken case or flags a healthy one.
   - A suite that cannot fail is not a suite.
2. **One checkable answer per question.** No style judgements; those need the
   blind evaluation of Step 12.
3. **Every Italian question has an English control**, to separate language
   from computation.
4. **Validate the configuration that actually answers.** The suite talks to
   the server as it is: point it at the production process or the Collaudo
   bench, not at a command rebuilt by hand.
5. **Compare against the case that already failed.** A fix is accepted only
   if it turns the same red case green.

## Calibration (10 December 2026, MI50, Qwen4)

| Level | Broken setup (Mesa 24.2.8, integer dot on) | Healthy setup (Mesa 26.3.2) |
|---|---|---|
| 1, `test-backend-ops` (IQ4_XS, IQ4_NL, Q5_K) | 🔴 148/259, 111 IQ4 failures | 🟢 259/259 |
| 2, live questions | 🔴 dialect on the warehouse; **apples 14 instead of 32** | 🟢 7/7 |
| 2, production after the update | — | 🟢 7/7 (after fixing a false alarm of the suite) |

Details and evidence: [Step 18, addendum 2](../../docs/en/18-driver-verification.md) ·
[`evidence/validation-2026-12-10/`](../../evidence/validation-2026-12-10/).

## Stated limits

- Calibration was done on **one** machine (MI50, gfx906) and **one** fault
  (the Mesa 24.2.8 IQ4 bug). Redo it on another GPU or for another fault.
- The dialect detectors know the forms **actually observed** (Friulian,
  Occitan, Ladin) and the spelling foreign to Italian: â, ê, î, ô, û, ç. A new
  kind of language failure might slip through.
- Six questions and one needle are not a quality evaluation of the model. They
  are an **alarm**, built to be sensitive to the failure already seen.
- At the production temperature (1.0) answers vary. For repeatable
  comparisons, also record concurrent load, cache state, backend and
  microbatch size (Step 9).
