# Step 16 — Open questions and external corroboration

The work stopped with a model that is numerically correct, fast, and whose Italian
is **still imperfect**. This page lists what remains to be done, and reports the
evidence gathered **outside** this machine, which places the language problem
beyond the MI50.

## Independent corroboration: this is not an MI50 problem

On 7 December a user published an Italian-specific comparison on completely
different hardware and engine: **RTX 5080**, **Strata** engine, Unsloth Qwen4
**UD-Q8_K_XL**, thinking on, temperature 1, top-p 0.95, top-k 20.

- Across six Italian tasks, Asian characters appeared in the final answer in **6
  of 30 cases** with no language instruction, and in **10 of 30** when Italian was
  explicitly requested. The difference between the two groups is **consistent with
  chance** — that is, asking for Italian did not demonstrably help.
- In a run at temperature 0.5, the phrase «l'厚度 cresce» contains the Chinese word
  for "thickness".

In the same discussion, users testing Japanese and Chinese report intrusions
**even with the official BF16 checkpoint and with greedy decoding**. Moving the PLE
table between RAM and GPU, or changing the MTP state, leaves the problem observable
in the configurations compared.

On the base Qwen4, foreign-word insertions have also been reported in **German**
answers, across multiple engines and precisions up to FP8.

An independent experiment reports, on a group covering Italian and seven other
European languages, **5 answers with intrusions out of 13** with the base model and
**0 out of 14** with a multilingual adapter.

**Conclusion:** Qwen4's language intrusions are documented on different hardware,
different engines, different precisions (up to BF16 and FP8) and with greedy
decoding. **They are not a defect of the MI50, nor of the Vulkan backend, nor of
the SC117 abliteration.** The numerical error of step 10 was a *second*,
superimposed problem that aggravated a pre-existing model defect.

What remains open is the specific cause of the **Friulian forms** observed here,
which is a more particular phenomenon than generic English or Chinese intrusions.

- [Italian comparison on the Qwen model page](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)
- [Report on the Qwen_AI forum](https://www.reddit.com/r/Qwen_AI/comments/1ydgqw3/qwen38_27b_qwen4_35b_glitches_in_nonenglish/)
- [Independent measurements in the Qwen repository](https://github.com/QwenLM/Qwen4/issues/15)

## A possible remedy, untested here: an output-head adapter

A community LoRA adapter exists that **modifies the final vocabulary projection**
(`lm_head`) to suppress foreign words in a monolingual context.

- In its authors' published comparison on a different runtime (Basalt NVFP4),
  Italian answers with English intrusions went from **5/33 to 2/33** and Chinese
  characters from **17 to zero**.
- In the European group cited above: from 5/13 to 0/14.

**It was not applied in the local tests.** And there are two explicit reservations:

1. The adapter's published objective is **reducing foreign-word intrusions**, which
   is a **different** problem from the semantic error between two Italian
   expressions ("by Friday" versus "not before Friday"). The metric its authors use
   counts intrusions and **leaves sentence comprehension open**.
2. It is an experimental fix on a different runtime.

It would nonetheless be an interesting separate test on SC117.

- [Multilingual adapter](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA)
- [Italian comparison for adapter v3.0](https://huggingface.co/pierpaolo/Qwen4-35B-A3B-NVFP4-mlfix-v3.0-Basalt)

## Checks still to be done

### 1. Separate the weights' contribution from the runtime's

Compare **SC117** in isolation against the **Unsloth Q4** derived from the original
Qwen checkpoint, with the same backend, microbatch, prompt and sampler.

Shard 2 and the vision projector **already match** (step 2). The full comparison
needs Unsloth's first shard, about **23.66 GB**.

This comparison makes sense because, **after** verifying the Vulkan fix, a language
error remains to be explained — and step 14 proved it is no longer the runtime. It
is the check that would distinguish *abliteration/quantization* from *original
model*.

[Unsloth Q4 files](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c/UD-Q4_K_M)

### 2. Runtime sensitivity to microbatch, on long workloads

Completed: the microbatch-1 comparison on the same tokens, and the warehouse check
on the corrected profile at microbatch 32.

**Open:** the effect of `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` on **long-workload
performance**. Disabling the integer path has a cost that did not show on a short
answer (it was in fact faster), but on a 128k-token prefill it might weigh.

Note: there is a public report on microbatch sensitivity that includes Vulkan
observations on hardware other than the MI50.

[Microbatch report](https://github.com/ggml-org/llama.cpp/issues/33751) ·
[Initial Qwen4 support](https://github.com/ggml-org/llama.cpp/pull/33626) ·
[MTP fix](https://github.com/ggml-org/llama.cpp/pull/33778)

### 3. Multilingual behaviour inside OpenCode

Repeat in fresh sessions with Italian requests, spontaneous language switches and
explicit translations. Accepting a change requires observing **together** linguistic
correctness, meaning and tool usage.

The token correspondence verified in step 2 covers **text-only** requests and a
first turn with tool schemas. Conversations with **images** and **several turns of
real tool calls** remain to be verified.

### 4. Q4 versus Q5

Q5 was downloaded and verified, but the Q5 runs stopped before completing a
generation (step 5). **There is therefore no Q4/Q5 speed or quality comparison at
equal configuration.**

One partial data point exists: on Q5 the **router** weights of layers 8, 20 and 33
turned out **byte-identical** to the reference version. Whether abliterating *other*
weights changes which experts get selected on a real prompt remains open.

### 5. Vision

Never evaluated. The `mmproj-BF16.gguf` projector is downloaded and verified, and
kept host-side. The catalog states it: *"Vision not evaluated"*.

### 6. ROCm's semantic outcome on IT05

The attempt died with a rocBLAS segfault (step 14). Whether the HIP backend would
have written "by Friday" or the correct wording remains open.

### 7. The full window

The million tokens is the **configured** window, not a measured one. The longest
prompt tested (131,072 tokens) used about **12.5%** of it; step 7's (15,940 tokens)
about **1.5%**. The full window, tool calls and image inference remain unmeasured.

## A speed comparison to take with a pinch of salt

Unsloth publishes **95 tokens/s of generation with 8 GB of VRAM and the MoE expert
GPU cache**, against 53 in the same table with ordinary decoding. The table
**specifies neither the GPU model nor the quantization** of that measurement. The
170.6 tokens/s Q3 figure in the same document is on an **NVIDIA B200**.

On the MI50 what was measured is Q4 weights, the Vulkan backend and a configured
context of 1,048,576 tokens. **These are not comparable numbers.**

[Unsloth benchmarks](https://unsloth.ai/docs/models/qwen4)
