# Passo 15 — La configurazione finale di produzione

Questo è il punto di arrivo: che cosa gira, con quali argomenti, con quale
ambiente, e come si verifica che sia davvero così.

## Il comando completo del runner

Registrato dal processo reale che ha superato la verifica del passo 11
(`config/runner-effective.json`):

```bash
/home/lele/ai-provider/runtimes/mi50-vulkan-mapped-kv/llama-server \
  --model   /mnt/raid0/llm/models/qwen4-35b-a3b-abliterated-sc117/UD-Q4_K_M/Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00001-of-00002.gguf \
  --mmproj  /mnt/raid0/llm/models/qwen4-35b-a3b-abliterated-sc117/mmproj-BF16.gguf \
  --alias   qwen4-35b-a3b-abliterated \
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
  --metrics --slots \
  --slot-save-path /mnt/raid0/llm/kv-cache/qwen4-35b-a3b-abliterated/mi50-vulkan-mapped-kv/f16/gpu
```

## L'ambiente

```bash
HSA_OVERRIDE_GFX_VERSION=9.0.6
HIP_VISIBLE_DEVICES=0
HSA_ENABLE_SDMA=0
LD_LIBRARY_PATH=/home/lele/ai-provider/runtimes/mi50-vulkan-mapped-kv
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json
GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1     # passo 11 — correttezza
GGML_VK_ALLOW_SYSMEM_FALLBACK=1           # passo 6  — evita la morte per OOM
GGML_VK_MAPPED_KV=1                       # passo 7  — velocità (11,2×)
```

**Le tre variabili `GGML_VK_*` fanno tre cose diverse e non sono
interscambiabili.** È la confusione più probabile per chi riproduce il lavoro:

| Variabile | A cosa serve | Se manca |
|---|---|---|
| `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` | **correttezza** dei prodotti IQ4_XS | il modello sbaglia il significato delle frasi |
| `GGML_VK_MAPPED_KV=1` | **velocità**: cache KV in RAM di sistema | ~3 token/s invece di ~37 |
| `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` | **sopravvivenza**: permette l'allocazione fuori VRAM | il processo muore per memoria esaurita |

## Perché ciascuno di questi argomenti

| Argomento | Motivo | Passo |
|---|---|---|
| `--ctx-size 0 --fit off` | prende il contesto nativo (1.048.576) e **non** lascia che il server lo riduca da solo per far entrare il modello | 0, 3 |
| `--cache-type-k f16 --cache-type-v f16` | nessun cambio di precisione silenzioso; la KV di Qwen4 resta FP16 | 0 |
| `--flash-attn on` | necessario per rendere trattabile la KV a contesto nativo | 3 |
| `--ubatch-size 32` | a microbatch 1 la risposta cambiava (e peggiorava) | 9 |
| `-ot per_layer_token_embd=CPU` | sposta ~10,73 GiB di tabella PLE fuori dalla VRAM | 3 |
| `--no-mmproj-offload` | il proiettore visivo BF16 non serve ai carichi testuali | 3 |
| `--predict -1 --timeout -1` | un modello non si valuta su una risposta troncata | 0, 1 |
| `--reasoning-effort high --reasoning-preserve` | livello richiesto, e il ragionamento resta nella cronologia | 0 |
| `--seed 42 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0` | ricetta *thinking* ufficiale di Qwen; seed fisso per confrontare le prove | 2, 9 |
| `--cache-prompt --cache-ram -1` | riuso del prefisso: è ciò che rende utilizzabili i prompt da 128k | 13 |
| `--slot-save-path …` | conserva gli slot fra scaricamenti del modello | — |
| `--no-context-shift` | non far scorrere il contesto a sorpresa | — |

## La voce di catalogo

```json
"serving": {
  "kv_profile": "f16",
  "kv_device": "gpu",
  "speculative": "none",
  "runtime": "mi50-vulkan-mapped-kv",
  "sampling": { "temperature": 1.0, "seed": 42 },
  "vulkan_integer_dot_product": false,
  "persist_slots": true
}
```

Il campo `vulkan_integer_dot_product: false` è ciò che il provider traduce in
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`. `speculative: "none"` tiene spenta la
testa MTP presente nel GGUF.

Campo di validità dichiarato nel catalogo:

> *Q4, contesto nativo configurato per intero; aritmetica, codice e recupero su
> 15.940 token sulla MI50. **Parte visiva non valutata**.*

[Voce di catalogo completa](../../config/qwen4-catalog-entry.json) ·
[Comando e ambiente effettivi](../../config/runner-effective.json)

## Le impronte da verificare

| Oggetto | SHA-256 |
|---|---|
| `libggml-vulkan.so.1.1.1` (runtime con KV mappata) | `7de04b1834eee0b4c80da5fc5edb5f13a8905e11ac244d7d6ff3d92c81446cbb` |
| GGUF shard 1 | `2289d497f1037acc3880248f80f426b38cbde6ffaac2a7ca833c2c031b4c053b` |
| GGUF shard 2 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `mmproj-BF16.gguf` | `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e` |

Il file modificato nel sorgente è
`ggml/src/ggml-vulkan/ggml-vulkan-buffers.cpp`. La build originale resta in
`build-74e7f44/vulkan/bin`, quella misurata in
`build-74e7f44/vulkan-mapped-kv/bin`.

## Le prestazioni finali, tutte insieme

| Carico | Prompt | Generati | Generazione | Lettura prompt | Primo testo |
|---|---:|---:|---:|---:|---:|
| Aritmetica (controllo rapido) | 70 | 927 | **37,59 token/s** | 59,0 token/s | 15,2 s |
| Aritmetica dal gateway, profilo corretto | 70 | 1.248 | **36,65 token/s** | — | — |
| Codice (cache LRU + test) | 77 | 6.124 | **33,33 token/s** | 63,1 token/s | 107,4 s |
| Recupero su testo lungo | 15.940 | 971 | **31,93 token/s** | 182,4 token/s | 110,4 s |
| Cinque consegne di italiano | — | 8.335 tot. | **35,7–38,8** (mediana 36,4) | — | — |
| Seguito con 32k in cache | 33.028 | 586 | **30,1 token/s** | 157,2 (a freddo) | — |
| Seguito con 64k in cache | 65.575+ | — | **27,5 token/s** | 122,4 (a freddo) | — |
| Seguito con 128k in cache | 131.334 | 675 | **23,3 token/s** | 92,0 (a freddo) | — |

Riferimento sulla stessa macchina (passo 1, Pippo38): 23,52 token/s sul codice e
21,45 sul testo lungo.

Tempi di caricamento del runner: **239,71 s** a freddo, **53,76 s** quando il
kernel ha ancora i file in page cache.

## Come ripetere una prova

Dalla cartella dell'esperimento, con il gateway in esecuzione e la MI50 libera:

```bash
cd /home/lele/ai-provider/experiments/qwen4-20261206
py=/home/lele/ai-provider/runtimes/api/bin/python
q4=(--quant UD-Q4_K_M --profile gpu --runtime mi50-vulkan
    --vk-system-memory --vk-mapped-kv --host-mmproj --ubatch 32)
GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 "$py" probe.py "${q4[@]}" --screen
```

Il comando apre `llama-server` su `127.0.0.1:18084`, aspetta che il modello
finisca la risposta e chiude il processo. Se il gateway segnala `production_busy`,
la GPU è già assegnata: si riprende quando è libera. Senza `--screen` esegue le
due consegne applicative (codice e testo lungo).

Ogni avvio crea una directory in `runs/` con parametri, richieste, stream
integrali, errori e tempi.

### Leggere i risultati

```bash
run=runs/20261206-142335-qwen4-UD-Q4_K_M-gpu

# attività, token prompt, token generati, token/s, secondi al primo testo, secondi totali
jq -r '.tests[] | [.task, .timings.prompt_n, .timings.predicted_n,
       .timings.predicted_per_second, .first_content_s, .elapsed_s] | @tsv' "$run/result.json"

# la libreria DEVE venire da vulkan-mapped-kv/bin
grep -o 'vulkan-mapped-kv/.*libggml-vulkan[^"]*' "$run/libraries.json"

# le due righe della KV mappata e l'inizializzazione degli slot
grep -E 'mapped KV in system RAM|KV buffer size|initializing, n_slots' "$run/server.log"

# contesto e tetto alla generazione effettivi
jq '.default_generation_settings | {n_ctx, n_predict: .params.n_predict}' "$run/props.json"
```

**Cosa deve risultare:** libreria da `vulkan-mapped-kv/bin`; nel log
`mapped KV in system RAM` con i due totali **20.480 e 5.120 MiB**; `n_ctx =
1048576` e `n_predict = -1`.

[Banco di prova](../../scripts/probe.py)
