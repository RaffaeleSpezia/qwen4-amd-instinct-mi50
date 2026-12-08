# Step 2 — Acquiring the model and verifying integrity

Before blaming a runtime you must know exactly *which bytes* you are executing.
This step is entirely verification work: it produces no speed and no answers, but
it is what later allowed step 10 to rule the weights out as the cause of the
language problem.

## The model

**`SC117/Qwen4-35B-A3B-abliterated-UD-GGUF`**, revision
`e37cb4dda0a125f1c3e62d882235c7513ee670f6`.

An *abliterated* (refusal-free) variant of Qwen4-35B-A3B quantized by Unsloth.
Choosing an abliterated variant was a usage decision, not a technical one, but it
has a methodological consequence that must be stated: **these are not the official
Qwen weights**, so a language defect cannot be attributed to the original model
without an explicit comparison (see step 16).

## What was downloaded and verified

**Two** quantization levels were downloaded so they could be compared:

| Package | Weight size | Outcome |
|---|---:|---|
| `UD-Q4_K_M` (2 shards) | 23.66 GB + 11.52 GB | complete, SHA-256 verified |
| `UD-Q5_K_XL` | 43.20 GB | complete, SHA-256 verified |
| `mmproj-BF16.gguf` (vision projector) | 0.90 GB | complete, SHA-256 verified |

For reference, `Q8` would have been 62.29 GB: out of the question on a 32 GiB card
at native context.

Hashes for the Q4 package, which became the production one:

| File | Bytes | SHA-256 |
|---|---:|---|
| `…UD-Q4_K_M-00001-of-00002.gguf` | 23,664,328,800 | `2289d497f1037acc3880248f80f426b38cbde6ffaac2a7ca833c2c031b4c053b` |
| `…UD-Q4_K_M-00002-of-00002.gguf` | 11,520,258,240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `mmproj-BF16.gguf` | 902,822,144 | `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e` |

The probe script **refuses to start** if the manifest is incomplete or if the
on-disk size does not match (`scripts/probe.py`, `else` branch): a guard that
prevents accidentally benchmarking an interrupted download.

[Q4 manifest](../../evidence/perf/download-UD-Q4_K_M.json) ·
[Q5 manifest](../../evidence/perf/download-UD-Q5_K_XL.json) ·
[Repository metadata](../../evidence/perf/source-metadata.json) ·
[Downloader](../../scripts/download.py)

## The architecture, read from the GGUF

Not from the model card: from the file actually being executed. These numbers are
required to understand step 3 (memory) and step 10 (where the error is).

| Key | Value |
|---|---|
| `general.architecture` | **`qwen4exp`** |
| `qwen4exp.block_count` | 41 (40 layers + 1 MTP head) |
| `qwen4exp.context_length` | **1,048,576** |
| `qwen4exp.embedding_length` | 2,048 |
| `qwen4exp.expert_count` | **256** |
| `qwen4exp.expert_used_count` | **8** |
| `qwen4exp.expert_feed_forward_length` | 512 (plus a 512 shared expert) |
| `qwen4exp.attention.head_count` / `head_count_kv` | 16 / 2 |
| `qwen4exp.attention.key_length` / `value_length` | 256 / 256 |
| `qwen4exp.attention.recurrent_layers` | alternating: 3 recurrent, 1 full attention |
| `qwen4exp.full_attention_interval` | 4 |
| `qwen4exp.attention.indexer.top_k` | 2,048 (indexed sparse attention) |
| `qwen4exp.ssm.*` | state 128, conv 4, 16 groups, inner 4,096 |
| `qwen4exp.hyper_connection.count` / `low_rank` | 4 / 256 |
| `qwen4exp.nextn_predict_layers` | **1** → the MTP head *exists* in the file |
| `general.sampling.temp` / `top_p` / `top_k` | 1.0 / 0.95 / 20 |

Three practical consequences:

1. **It is a MoE with 256 experts of which 8 are active**: ~3.4 B active
   parameters out of 35. This explains why it can be fast *if* the right weights
   are reachable, and why memory bandwidth matters more than compute.
2. **Hybrid recurrent + indexed attention**: the KV cache is not only keys and
   values, there is also an **index** that costs memory of its own (5 GiB of the
   25 total, see step 3).
3. **The MTP head is present in the file but kept off** by default
   (`speculative: none`): it must be measured separately before being trusted.

[Extracted metadata](../../config/qwen4-gguf-metadata.json)

## The identity checks, one by one

All performed on 7 December, when the language problem appeared, precisely to rule
out the files and the tokenizer.

| Check | Outcome |
|---|---|
| **Integrity** | SHA-256 recomputed on both Q4 shards and the vision projector. All three match the downloaded revision `e37cb4d` *and* the revision published on 7 December, `d6cec19`. No silent upstream change. |
| **PLE table and MTP** | Shard 2 contains `per_layer_token_embd.weight` in IQ4_NL and is **byte-identical to Unsloth's shard 2**. SC117's shard 1 has a **different** hash from Unsloth's and contains an MTP head. The production profile uses the PLE and generates with MTP disabled. |
| **Tokenizer and template** | IDs match the official Python encoder and vocabulary across 8 test texts. They also match whole prompts: the direct question (**70 tokens**) and the control OpenCode session (**10,668 tokens**, tool schemas included). |
| **Startup and reasoning** | The gateway serves the requested alias. The template opens `<think>` at level `high`. Temperature 1, top-p 0.95, top-k 20, min-p 0, presence penalty 0 and repetition penalty 1 match Qwen's published *thinking* recipe. |
| **Transport** | All **412 characters** of the visible OpenCode answer match the text sent by the backend. Reasoning arrives in a separate field — no text is lost or invented by the CLI. |
| **OpenCode instructions** | The first recorded request contained 23,284 characters of instructions and 12 tools. The `build` agent asks **twice** to stay under four lines. The main prompt contains **no preference for standard Italian**. |

That last row matters: part of the poor text observed in OpenCode is explained by a
repeated *brevity* request and by the absence of any language instruction, not by
a model defect. It is a confounder that must be isolated (step 9) before hunting
for a bug.

[GGUF hashes](../../evidence/italian/gguf-integrity.json) ·
[Tensors read from the files](../../evidence/italian/gguf-structure.json) ·
[Tokenizer ID comparison](../../evidence/italian/tokenizer-comparison.json) ·
[Effective process properties](../../evidence/italian/runtime-props.json) ·
[Transport verification](../../evidence/italian/historical-transport.json) ·
[Binary and library hashes](../../evidence/italian/runtime-integrity.json)
