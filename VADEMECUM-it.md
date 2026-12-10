# Vademecum — Qwen4-35B-A3B su AMD Instinct MI50

**La procedura essenziale per un'installazione corretta**, senza la storia del
come ci si è arrivati. Per quella, vedi la [documentazione a
passi](docs/it/INDICE.md).

Risultato atteso al termine: **~37 token/s in generazione**, contesto configurato
di 1.048.576 token, risposte numericamente corrette.

---

## 0. Prerequisiti

| Requisito | Valore di riferimento | Nota |
|---|---|---|
| GPU | AMD Instinct MI50 32 GiB (Vega 20, `gfx906`) | Radeon Pro VII è la stessa scheda |
| RAM di sistema | **≥ 64 GiB** | la cache KV ci vive dentro (25 GiB a contesto nativo); il server di riferimento ne ha 168 |
| Driver | **Mesa RADV ≥ 25.2.8 consigliato** | **la 24.2.8 sbaglia IQ4_XS sul prodotto intero** (serve `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`); corretto dalla 25.2.8 — [Passo 18](docs/it/18-verifica-driver.md) |
| Vulkan SDK | 1.4.363.0 | serve solo per compilare (`glslc`) |
| Kernel | ≥ 6.11 | riferimento: 6.11.0-29 |
| Spazio su disco | ~40 GB | pesi Q4 + proiettore |

> ⚠️ **Se la tua CPU non ha AVX2** (es. Xeon E5 v2), **nessun binario
> precompilato di llama.cpp funzionerà**, compresi i fork per gfx906. Devi
> compilare con `-DGGML_AVX2=OFF -DGGML_FMA=OFF`.

---

## 1. Scaricare e verificare i pesi

```
SC117/Qwen4-35B-A3B-abliterated-UD-GGUF  @  e37cb4dda0a125f1c3e62d882235c7513ee670f6
```

File necessari (quantizzazione **`UD-Q4_K_M`**):

| File | Byte | SHA-256 |
|---|---:|---|
| `…UD-Q4_K_M-00001-of-00002.gguf` | 23.664.328.800 | `2289d497f1037acc3880248f80f426b38cbde6ffaac2a7ca833c2c031b4c053b` |
| `…UD-Q4_K_M-00002-of-00002.gguf` | 11.520.258.240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `mmproj-BF16.gguf` | 902.822.144 | `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e` |

**Verifica le impronte prima di proseguire.** Un download interrotto produce
sintomi identici a un bug.

> **Non usare il Q5.** Con 43,2 GB di soli pesi e 25 GiB di cache, su questa
> scheda non entra: nelle prove nessun profilo Q5 è arrivato alla fine.

---

## 2. Compilare llama.cpp con il backend Vulkan

Commit di riferimento: **`74e7f44`** (primo supporto `qwen4exp`).

### 2a. Applicare le patch per gfx906 — tutte e tre

In ordine, al sorgente pulito:

```bash
# 1. tabella MXFP4 in memoria condivisa a 32 bit (Vega/RADV perde le scritture a byte)
patch -p1 < patches/vulkan-mxfp4-vega-shared32.patch

# 2. stessa correzione per IQ4_NL/IQ4_XS — DOPO la precedente
patch -p1 < patches/vulkan-iq4nl-vega-shared32.patch

# 3. cache KV allocata in RAM di sistema indirizzabile dalla GPU
patch -p1 < patches/vulkan-mapped-kv.patch
```

Le prime due riguardano la **correttezza** dei kernel di dequantizzazione: senza
di esse il backend legge prompt corrotti (errore ≈ 1,0 per n > 8, cioè tutto il
prefill). La terza è l'**ottimizzazione** che porta da 3 a 37 token/s.

### 2b. Compilare

```bash
sdk=/percorso/al/VulkanSDK/1.4.363.0/x86_64
export VULKAN_SDK="$sdk" PATH="$sdk/bin:$PATH" LD_LIBRARY_PATH="$sdk/lib"

cmake -S . -B build-vulkan -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF \
  -DCMAKE_PREFIX_PATH="$sdk" \
  -DVulkan_GLSLC_EXECUTABLE="$sdk/bin/glslc" \
  -DVulkan_INCLUDE_DIR="$sdk/include" \
  -DVulkan_LIBRARY=/lib/x86_64-linux-gnu/libvulkan.so.1 \
  -DSPIRV-Headers_DIR="$sdk/share/cmake/SPIRV-Headers" \
  -DGGML_NATIVE=ON -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF

cmake --build build-vulkan --target llama-server -j12
```

Adatta `-DGGML_AVX2`/`-DGGML_FMA` alla tua CPU. Il `glslc` deve venire dall'SDK;
il loader a runtime resta quello di sistema.

### 2c. Verificare che il binario parta

```bash
build-vulkan/bin/llama-server --help > /dev/null && echo "build OK"
sha256sum build-vulkan/bin/libggml-vulkan.so.*
```

---

## 3. Avviare il server

```bash
export HSA_OVERRIDE_GFX_VERSION=9.0.6
export HIP_VISIBLE_DEVICES=0
export HSA_ENABLE_SDMA=0
# Mesa < 25: radeon_icd.x86_64.json — Mesa >= 25: radeon_icd.json (controllo: ls /usr/share/vulkan/icd.d/)
export VK_ICD_FILENAMES=$(ls /usr/share/vulkan/icd.d/radeon_icd*.json | head -1)

# le tre variabili che contano — fanno tre cose DIVERSE
export GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1   # correttezza con Mesa 24.x (senza: risposte sbagliate); facoltativa con Mesa >= 25.2.8
export GGML_VK_MAPPED_KV=1                     # velocità     (senza: ~3 token/s)
export GGML_VK_ALLOW_SYSMEM_FALLBACK=1         # sopravvivenza (senza: OOM)

llama-server \
  --model  /percorso/Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00001-of-00002.gguf \
  --mmproj /percorso/mmproj-BF16.gguf \
  --alias  qwen4-35b-a3b-abliterated \
  --host 127.0.0.1 --port 18081 \
  --device Vulkan0 \
  --n-gpu-layers all \
  --ctx-size 0 --fit off \
  --parallel -1 --kv-unified --cont-batching \
  --cache-prompt --cache-ram -1 \
  --cache-type-k f16 --cache-type-v f16 \
  --flash-attn on \
  --ubatch-size 32 \
  -ot per_layer_token_embd=CPU \
  --no-mmproj-offload \
  --jinja \
  --predict -1 --timeout -1 --no-context-shift \
  --reasoning auto --reasoning-effort high \
  --reasoning-budget -1 --reasoning-preserve \
  --seed 42 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 \
  --load-mode none --lazy-mode off \
  --metrics --slots
```

### Le tre variabili, in chiaro

| Variabile | Fa | Se manca |
|---|---|---|
| `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` | corregge i prodotti IQ4_XS, sbagliati del **68-72%** su gfx906 **con Mesa 24.2.8** (bug del driver, corretto da Mesa ≥ 25.2.8) | con Mesa 24.x il modello **cambia il significato delle frasi**; con Mesa ≥ 25.2.8 si può omettere (lettura del prompt più veloce) |
| `GGML_VK_MAPPED_KV=1` | mette la cache KV in RAM di sistema | **3,36 invece di 37,59 token/s** |
| `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` | permette allocazioni fuori dalla VRAM | il processo muore |

> ⚠️ `GGML_VK_MAPPED_KV` è controllata per **presenza**, non per valore: anche
> `=0` la **attiva**. Per disattivarla serve `unset`.

### Gli argomenti indispensabili, e perché

| Argomento | Perché |
|---|---|
| `-ot per_layer_token_embd=CPU` | sposta ~10,73 GiB di tabella PLE fuori dalla VRAM. **Senza questo non parte.** |
| `--ctx-size 0 --fit off` | contesto nativo, e il server non lo riduce da solo |
| `--flash-attn on` | rende trattabile la KV a contesto nativo |
| `--ubatch-size 32` | a microbatch 1 la risposta cambia in peggio |
| `--cache-type-k/v f16` | precisione dichiarata della cache |
| `--no-mmproj-offload` | il proiettore visivo non occupa VRAM |
| `--predict -1 --timeout -1` | niente risposte troncate |
| `--cache-prompt --cache-ram -1` | riuso del prefisso: indispensabile oltre i 32k token |

---

## 4. Verificare l'installazione — 4 controlli obbligatori

### 4.1 La cache KV è in RAM di sistema

Nel log d'avvio devono comparire **due** righe:

```
ggml_vulkan: mapped KV in system RAM: 20480.00 MiB
ggml_vulkan: mapped KV in system RAM:  5120.00 MiB
```

20.480 MiB = attenzione, 5.120 MiB = indice dell'attenzione sparsa di Qwen4.
**Se non le vedi entrambe, la patch non è attiva** e la velocità sarà ~3 token/s.

### 4.2 Contesto e tetto alla generazione

```bash
curl -s localhost:18081/props | jq '.default_generation_settings
  | {n_ctx, n_predict: .params.n_predict}'
# atteso: { "n_ctx": 1048576, "n_predict": -1 }
```

### 4.3 La correzione numerica è attiva nel processo

```bash
pid=$(pgrep -f 'llama-server.*qwen4')
tr '\0' '\n' < /proc/$pid/environ | grep GGML_VK
# devono esserci tutte e tre
```

### 4.4 La prova di correttezza — il test del magazzino

```bash
curl -s localhost:18081/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model":"qwen4-35b-a3b-abliterated","seed":42,"temperature":1.0,
  "messages":[{"role":"user","content":"Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35. Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo."}]
}' | jq -r '.choices[0].message.content'
```

| Risposta | Significato |
|---|---|
| **278** | ✅ Installazione corretta. |
| **243** | ❌ `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` non è attiva. Il modello sta leggendo il partitivo «ne» come una negazione. |
| testo in friulano/dialetto marcato | ❌ Stesso problema. |

Questo singolo test copre il bug più insidioso dell'installazione: un errore che
**non fa rumore** — i passaggi sono coerenti, il totale è sbagliato.

---

## 5. Prestazioni attese

| Carico | Prompt | Generazione |
|---|---:|---:|
| Aritmetica breve | 70 token | **37,6 token/s** |
| Generazione di codice | 77 token | **33,3 token/s** |
| Recupero su testo lungo | 15.940 token | **31,9 token/s** (lettura 182 token/s) |
| Seguito con 32k in cache | 33.028 token | **30,1 token/s** |
| Seguito con 64k in cache | 65.575 token | **27,5 token/s** |
| Seguito con 128k in cache | 131.334 token | **23,3 token/s** |

**Lettura a freddo** (il costo da pianificare):

| Token | Tempo | Velocità |
|---:|---:|---:|
| 32.768 | 3,47 min | 157,2 token/s |
| 65.536 | 8,92 min | 122,4 token/s |
| 131.072 | **23,75 min** | 92,0 token/s |

Il riuso del prefisso funziona: il secondo turno su un documento da 128k richiede
**88 token di nuovo prefill, 1,75 s**, non 24 minuti. Pagare una volta la lettura
e poi conversare è la modalità d'uso corretta.

Caricamento del runner: **~240 s** a freddo, **~54 s** con i file ancora in page
cache.

---

## 6. Diagnostica

| Sintomo | Causa probabile | Verifica |
|---|---|---|
| **~3 token/s** | `GGML_VK_MAPPED_KV` assente, o libreria sbagliata caricata | cerca le due righe `mapped KV in system RAM`; controlla da dove viene `libggml-vulkan.so` |
| **Risposta 243 invece di 278**, o italiano in dialetto | prodotto scalare intero attivo **con Mesa 24.x** | aggiornare a Mesa ≥ 25.2.8, oppure `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` |
| **`no devices` / `invalid device: Vulkan0`** dopo un aggiornamento di Mesa | `VK_ICD_FILENAMES` punta ancora a `radeon_icd.x86_64.json`, rinominato `radeon_icd.json` da Mesa 25 | puntarla al file esistente |
| **Testo in dialetto o parole straniere** | (a) prodotto intero attivo; (b) difetto noto del modello | prima verifica (a) col test del magazzino; se 278 è corretto, vedi [questioni aperte](docs/it/16-questioni-aperte.md) |
| **Muore al primo prefill** | memoria esaurita | serve `-ot per_layer_token_embd=CPU`, `--no-mmproj-offload`, `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` |
| **`failed to allocate compute pp buffers`** | microbatch troppo grande | usa 32, non 128 |
| **Prompt letti come spazzatura** | mancano le patch MXFP4/IQ4_NL | riapplica le patch del punto 2a |
| **HTTP 200 e zero testo** | il server è morto dopo l'intestazione | guarda il log del kernel: `segfault` |
| **Risposte diverse con lo stesso seed** | normale | il seed non basta: registra anche carico simultaneo, cache, backend, microbatch |

Messaggi che **non provano niente**:

- `offloaded 42/42 layers to GPU` — compare sia a 3 che a 37 token/s;
- `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` presente — era attiva anche nel caso lento;
- `GGML_VK_MAPPED_KV=0` — **attiva** la patch, non la disattiva.

---

## 7. Che cosa questa installazione **non** garantisce

Da sapere prima di metterla in produzione:

- **L'italiano non è perfetto.** Dopo la correzione restano intrusioni di altre
  lingue in 4 risposte su 5 su un campione di cinque consegne («lacapacity di
  deflusso», «la bozza describe», «receivedi»). È un **difetto noto di Qwen4**,
  documentato anche su RTX 5080, su checkpoint ufficiale BF16/FP8 e con decodifica
  greedy: non dipende dalla MI50. [Dettagli](docs/it/16-questioni-aperte.md)
- Può restare un **errore semantico** su riformulazioni delicate: nelle prove ha
  trasformato «non prima di venerdì» in «entro venerdì», invertendo il vincolo. La
  misura sulla testa finale dà quel token al **98,73%** di probabilità con
  aritmetica corretta a 10⁻⁶: non è un problema di runtime né di campionamento.
  [Dettagli](docs/it/14-testa-finale-e-controprova-rocm.md)
- **La parte visiva non è stata valutata.** Il proiettore è caricato ma non provato.
- **La finestra piena non è stata provata**: il massimo misurato è 131.072 token,
  circa il 12,5% del milione configurato.
- **La testa MTP è spenta** (`speculative: none`). È presente nel GGUF ma va
  misurata a parte.
- **Il codice generato va riletto**: nelle prove l'implementazione era corretta
  (3.000 operazioni di confronto superate) ma i **test scritti dal modello**
  contenevano un errore di sintassi e un'aspettativa incoerente.
- **ROCm non è un'alternativa pronta** su questo modello: nelle prove il profilo
  migliore faceva 0,66 token/s, e sul caso IT05 il server è morto con un
  `segfault` in `librocblas.so.5.2.70200`.
