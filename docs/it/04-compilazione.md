# Passo 4 — Compilare llama.cpp: tre build, due fallimenti

Il supporto a Qwen4 (`qwen4exp`) è recente, quindi serviva un sorgente nuovo.
Tutte le build partono dallo **stesso** commit, `74e7f44`, archiviato come
`source.tar.gz` con la sua SHA-256: senza questo, un confronto tra backend non
significa niente.

Il commit corrisponde al primo supporto Qwen4 di llama.cpp
([PR 33626](https://github.com/ggml-org/llama.cpp/pull/33626)); una correzione
successiva riguarda il calcolo della testa MTP
([PR 33778](https://github.com/ggml-org/llama.cpp/pull/33778)), che qui resta
spenta in produzione.

## Build A — HIP su ROCm 7.2 (in container)

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/src:/src:ro" -v "$PWD/hip:/build" local/rocm72-gfx906:1 bash -ec '
  cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release -DGGML_HIP=ON \
    -DGPU_TARGETS=gfx906 -DAMDGPU_TARGETS=gfx906 \
    -DGGML_HIP_NO_VMM=ON -DGGML_HIP_GRAPHS=ON \
    -DCMAKE_PREFIX_PATH=/opt/rocm -DCMAKE_HIP_COMPILER=/opt/rocm/llvm/bin/clang++ \
    -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF \
    -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
  cmake --build /build --target llama-server -j12'
```

Dettagli che contano:

- `--network none`: la compilazione non deve poter scaricare niente. Se serve
  rete, il sorgente non è completo e va saputo.
- `-DGGML_HIP_NO_VMM=ON`: necessario su gfx906.
- L'immagine `local/rocm72-gfx906:1` è l'immagine ufficiale AMD **più** i kernel
  rocBLAS per gfx906 estratti dal pacchetto ufficiale 6.3.3 — ROCm 7.2 da sola
  non porta più i kernel per Vega 20.

Esito: **riuscita**. `hip.ready`, impronte in `evidence/build/hip-sha256.txt`.

[Script](../../evidence/build/build-hip.sh)

## Build B — HIP su ROCm 6.3.3 (in container, secondo tentativo)

Costruita per avere un secondo punto di confronto HIP. Il primo tentativo è
fallito (`hip633.failed`), il secondo è andato a buon fine (`hip633.ready`, 14:13).

La differenza importante rispetto alla build A è che questa **si porta dietro il
proprio runtime**: lo script copia dentro `runtime/` ogni libreria `/opt/rocm` a
cui `libggml-hip.so` è collegata, più i kernel `*gfx906*` di rocBLAS, più il file
di versione:

```bash
ldd /build/bin/libggml-hip.so > /build/runtime/linked.txt
awk "/=> \/opt\/rocm/{print \$3}" /build/runtime/linked.txt | while read -r lib; do
    cp -L "$lib" "/build/runtime/$(basename "$lib")"
done
cp /opt/rocm/lib/rocblas/library/*gfx906* /build/runtime/rocblas/library/
cp /opt/rocm/.info/version /build/runtime/ROCM_VERSION
```

È il modo di rendere un runtime riproducibile senza installare nulla sull'host, e
la ragione per cui l'host è rimasto su ROCm 6.1 per tutto il lavoro.

[Script](../../evidence/build/build-hip633.sh)

## Build C — Vulkan: il fallimento banale e la correzione dello shader

Il **primo tentativo è fallito per un motivo che non ha niente a che fare con
Qwen4**, e vale la pena conservarlo perché è il tipo di errore che fa perdere
un'ora:

```
build-vulkan.sh: line 8: rg: command not found
build-vulkan.sh: line 9: rg: command not found
```

Lo script usava `rg` (ripgrep), non installato. `set -eu` ha fatto il resto e
`vulkan-attempt1.failed` è stato creato. Lo script corretto usa `grep -qxF`.

> Lezione, ricorrente in tutto questo progetto: *un passo rosso non dice ancora
> chi è il colpevole*. Qui il colpevole era lo script, non il backend.

[Log del primo tentativo](../../evidence/build/vulkan-attempt1.log)

### La modifica allo shader per gfx906

Lo script, prima di compilare, **modifica il sorgente dello shader**:

```bash
shader=src-vulkan/ggml/src/ggml-vulkan/vulkan-shaders/types.glsl
if grep -qxF 'shared int8_t kvalues_mxfp4[16];' "$shader"; then
  sed -i 's/^shared int8_t kvalues_mxfp4\[16\];/shared int kvalues_mxfp4[16];/' "$shader"
fi
grep -qxF 'shared int kvalues_mxfp4[16];' "$shader"   # verifica, non speranza
```

È la patch MXFP4 descritta al passo 0, applicata in linea. Notare la riga di
verifica subito dopo il `sed`: lo script **controlla** di aver modificato il file
invece di dare per scontato che il `sed` sia andato a segno. Senza questa patch il
backend Vulkan su Vega/RADV sbaglia i numeri.

### Il comando

```bash
sdk=/mnt/lab/ai-provider-build/1.4.363.0/x86_64
export VULKAN_SDK="$sdk" PATH="$sdk/bin:$PATH" LD_LIBRARY_PATH="$sdk/lib"
cmake -S src-vulkan -B vulkan -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF \
  -DCMAKE_PREFIX_PATH="$sdk" \
  -DVulkan_GLSLC_EXECUTABLE="$sdk/bin/glslc" \
  -DVulkan_INCLUDE_DIR="$sdk/include" \
  -DVulkan_LIBRARY=/lib/x86_64-linux-gnu/libvulkan.so.1 \
  -DSPIRV-Headers_DIR="$sdk/share/cmake/SPIRV-Headers" \
  -DGGML_NATIVE=ON -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON \
  -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
cmake --build vulkan --target llama-server -j12
```

Da notare:

- Il **compilatore degli shader** viene dall'SDK 1.4.363.0, mentre il **loader a
  runtime** è quello di sistema (`libvulkan.so.1`, 1.3.290.0). È voluto: serve un
  `glslc` nuovo per compilare, e il driver di sistema per eseguire.
- `-DGGML_AVX2=OFF -DGGML_FMA=OFF`: obbligatorio su questi Xeon (passo 0).
- La prima cosa fatta dopo la build è eseguire `llama-server --help` e salvarne
  l'uscita (`vulkan-help.txt`, 64 KB): verifica che il binario *parta* e registra
  esattamente quali opzioni accetta quella build.

Esito: **riuscita**. `vulkan.ready`, impronte in
`evidence/build/vulkan-sha256.txt`.

[Script](../../evidence/build/build-vulkan.sh)

## Riepilogo delle build

| Build | Backend | Esito | Dove |
|---|---|---|---|
| A | HIP / ROCm 7.2 (container) | riuscita | `build-74e7f44/hip/bin` |
| B | HIP / ROCm 6.3.3 (container) | riuscita al secondo tentativo | `build-74e7f44/hip633/bin` |
| C₁ | Vulkan | **fallita** — `rg` mancante nello script | — |
| C₂ | Vulkan + patch MXFP4 | riuscita | `build-74e7f44/vulkan/bin` |
| D | Vulkan + KV mappata | riuscita (passo 7) | `build-74e7f44/vulkan-mapped-kv/bin` |

La build D è la variante che nasce al passo 7 e che finisce in produzione.
