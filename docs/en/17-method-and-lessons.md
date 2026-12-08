# Step 17 — Method and lessons

This page contains no measurements. It contains the way of working that made it
possible to go from "the model is talking nonsense" to "two IQ4_XS multiplications
are wrong by 68%" in a day, and it is the most reusable part of the whole project.

## The rules that worked

### 1. One counterexample is enough; one correct answer is not

> One wrong answer is enough to show that a configuration *can* fail that case. A
> correct answer attests the success of that single run.

The asymmetry is deliberate. With language models the temptation is to retry until
you get a good answer and then declare victory. The rule forbids it: at the first
error **retries stop**, the counterexample is preserved in full, and one of two
things must happen — **isolate a precise cause**, or **verify a concrete change
against the case that already failed**.

The practical effect: step 11's fix was not verified against a convenient new case,
but **against the same byte-identical request** that had failed.

### 2. Always separate comprehension from language

In step 8 the model had **two** defects: it spoke Friulian and got the arithmetic
wrong. Treating them as one defect ("it writes badly") would have led to prompt
engineering. Treating them as two led to asking why a model that *knows* what
«riacquistâ» means decides that «ne» is a negation.

Step 12's protocol made the separation a formal obligation: *"record comprehension
and language separately"*, with two distinct sheets.

### 3. An independent reference, not a second defendant

Comparing Vulkan against ROCm only says they differ. Step 10 works because there is
an **arbiter**: the FP64 recomputation from the GGUF's dequantized weights. Without
it you would have two backends disagreeing and no way to know which was wrong.

A corollary learned in earlier work on the same machine: *two arbiters that agree on
the total may agree on nothing else*. A 38% mean error across eight blocks turned
out to be a large error in a single block, where the two arbiters disagreed with
each other.

### 4. Compare the same computation on the same bytes

The token-fixed trace (step 10) is the technical core. Two sampled generations
diverge after three words and cannot be compared. By fixing the input IDs, zeroing
the state and proceeding one token at a time, you get a comparison that means
something.

Then you narrow further: from the whole model to one layer's block, from the block
to the single `MUL_MAT_ID` operation, called outside the model with **the same input
bytes** on every executor. At that point the error has nowhere left to hide.

The detail that makes the difference: to measure `down` without the echo of `gate`
and `up`'s errors, its activation was **rebuilt in FP64 and rounded exactly once**.
Without that precaution `down` would have looked broken by contagion, and three bugs
would have been hunted instead of one.

### 5. Verify the process, not the configuration

The catalog can say the right thing while the running process does something else.
In step 11 the verification reads the executable, the environment variables,
`n_ctx`, `n_predict`, `ubatch_size` and the cache precision straight from `/proc`.

The same applies to the harness: `scripts/probe.py` **refuses to start** if the
model manifest is incomplete or the on-disk sizes do not match, and the Vulkan build
script **verifies with `grep` that it modified the shader** instead of trusting the
`sed`.

### 6. Register first, measure second

- The **selection rule** for the temperature comparison was written *before* the
  answers (step 12). Otherwise you pick the temperature based on the result you
  like.
- The evaluation protocol, the per-case criteria and the style sheet were defined
  *before* administering the five items.
- **Blind evaluation** with opaque codes stops the annotator from knowing which
  configuration they are judging.

### 7. State limitations in the same place you state the number

This documentation is full of sentences like *"the test did not attribute execution
time per kernel"*, *"the IDs are reconstructed and matching counts alone do not
guarantee their identity"*, *"a single automated evaluator per answer with no human
review"*, *"vision not evaluated"*.

They are not excuses: they are what stops the reader — including tomorrow's author
— from using a number to answer a question that number does not answer.

## The traps encountered, to avoid

### A red test can be right about the fact and wrong about the culprit

A constant in this project:

- The Vulkan build failed because `rg` was missing, not because of a backend problem
  (step 4).
- The automated format check rejected answers at 32k and 128k: the answer really did
  contain prose after the JSON, but the object was readable (step 13).
- In earlier work on the same machine, a red "stream" test was not the template: the
  model had read "12 times 12" as a division.

### A green signal can mean nothing

Three concrete cases from this project:

- **`HTTP 200` with zero text**: the ROCm server had already died inside rocBLAS
  (step 14).
- **`offloaded 42/42 layers to GPU`**: appears identically in the 3.36 tokens/s
  configuration and the 37.59 one. It reports *logical* layer assignment.
- **`GGML_VK_ALLOW_SYSMEM_FALLBACK=1` present**: it was already active in the slow
  case. Seeing it does not prove the optimization is on.

To these add a project-specific trap: **`GGML_VK_MAPPED_KV=0` enables** the patch,
because the backend checks the variable's presence, not its value.

### A test that cannot fail is not a test

A lesson recorded in the machine's diary from parallel work: a property test with
ten thousand generated values, a recorded seed and a named tolerance — formally
perfect — that converted `m/s → SI → m/s`. An identity. Ten thousand iterations that
never apply a conversion factor and **cannot fail**.

> The right metric is the one that risks contradicting you. If it cannot contradict
> you, you are not measuring: you are decorating.

Applied here: the router check (step 10) **could** have failed — and the fact that
it passed 3,720 times out of 3,720 is informative precisely for that reason.

### Greedy decoding is not a safe harbour

Intuitively, temperature zero = deterministic = reliable. In practice (step 9):
temperature zero made the model oscillate between 243 and 278 **within the same
answer** and sent it into a cycle of 20 identical repetitions of a 460-chunk block,
never producing a final content. If the top score is wrong, greedy reproduces the
error **every time**.

### A fixed seed is not enough for repeatability

Two requests with the same seed 42 gave different answers, because concurrent runner
load differed. Record, beyond the seed: **concurrent load, cache state, backend and
microbatch size**.

## The lesson that generalizes

The defect presented itself as *"the model speaks a dialect and does not understand
Italian"*. It was a matrix multiplication losing half its magnitude.

The chain linking the two (step 10) runs through seven stages: a ~50% error in the
IQ4_XS projections → the expert block output wrong by 58% → distorted activations →
the router picks different experts → the next-token distribution diverges by 1.7 of
KL → the model misidentifies the input language → it reads the partitive as a
negation → it gets the arithmetic wrong.

None of these stages is surprising on its own. Together, they turn a numerical
defect into an apparently linguistic one, and that is why **anomalous linguistic
behaviour from a quantized LLM on unconventional hardware should first be treated as
a suspected numerical bug** — with an independent double-precision reference — and
only then as a model or prompting problem.

## Attribution

The original work on the server was carried out by Lele with the assistance of
Codex and Claude models. Lele defined the standard-Italian requirement and the
stop-at-first-error rule for a configuration, reported the Italian behaviour and
proposed comparing expert selection. Instrumentation, numerical comparisons and the
drafting of the two papers were assisted by Codex. This step-by-step documentation
was reconstructed from the evidence preserved on the server.
