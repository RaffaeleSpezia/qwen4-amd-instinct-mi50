# Evidence — other models on the MI50 (appendix, not part of the Qwen4 story)

See [Appendix — MI50 and the Mesa driver](../../docs/en/APPENDIX-MI50-OTHER-MODELS.md).

| File | What |
|---|---|
| `prova-host-vulkan-26.3.2.out` | gemma-4-31B Q5_K_M and Inkling-2-Mini IQ4_NL on the host, production binaries (llama.cpp `8d60873`), system Mesa 24.2.8 vs private Mesa 26.3.2: answers to the warehouse and store questions, loaded driver path |
| `bench-host-vulkan-26.3.2.out` | `llama-bench` pp512 / tg128, 3 repetitions, both drivers |
| `production-after-update-bench-*.json` | the same benchmark repeated after installing the private 26.3.2 driver in production |
