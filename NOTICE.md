# Scope of the licence

The [MIT licence](LICENSE) covers the documentation, patches, scripts, cover
artwork and measurement data in this repository.

It does **not** cover:

| Material | Licence | Where |
|---|---|---|
| Qwen4-35B-A3B model weights | Apache-2.0 | [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) |
| The SC117 abliterated GGUF quantization | Apache-2.0 | [repository](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF) |
| llama.cpp, from which the patches in `patches/` derive | MIT | [upstream project](https://github.com/ggml-org/llama.cpp) |
| Any third-party material linked from these pages | as stated at the source | — |

The patches in `patches/` are diffs against llama.cpp at commit `74e7f44` and
are offered under the same MIT terms as the upstream project, so they can be
submitted or adapted without friction.

"AMD", "Instinct" and "Radeon" are trademarks of Advanced Micro Devices, Inc.
This project is not affiliated with or endorsed by AMD, by Alibaba Cloud / Qwen,
or by the llama.cpp project. The hardware illustration in `art/` is an original
drawing, not a product photograph.
