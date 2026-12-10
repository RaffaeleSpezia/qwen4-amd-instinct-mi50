# Evidence — driver verification, 10 December 2026

Raw output of every run described in [Step 18](../../docs/en/18-driver-verification.md).
Each file starts with the Mesa / libvulkan package versions and the SHA-256 of
the llama.cpp build used (printed inside the container).

| File | Mesa | Where | Model |
|---|---|---|---|
| `host-mesa24-production-build.out` | 24.2.8 | host, production runtime | SC117 UD-Q4_K_M and Unsloth UD-IQ4_XS |
| `prova-controllo.out` | 24.2.8 | container `controllo` | SC117 UD-Q4_K_M |
| `prova-controllo-unsloth.out` | 24.2.8 | container `controllo` | Unsloth UD-IQ4_XS |
| `prova-ubuntu2404-mio.out` | 25.2.8 | container `ubuntu2404` | SC117 UD-Q4_K_M |
| `prova-ubuntu2404-unsloth.out` | 25.2.8 | container `ubuntu2404` | Unsloth UD-IQ4_XS |
| `prova-stabile-mio.out` | 26.3.1 | container `stabile` | SC117 UD-Q4_K_M |
| `prova-stabile-unsloth.out` | 26.3.1 | container `stabile` | Unsloth UD-IQ4_XS |
| `prova-host-mesa26-mio.out` | 26.3.1 (private copy, `VK_ICD_FILENAMES`) | host, production runtime | SC117 UD-Q4_K_M |

Answers are truncated to their last ~500 characters. "spenta" = integer dot
disabled (`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`), "accesa" = enabled.
