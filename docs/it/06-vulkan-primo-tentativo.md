# Passo 6 — Il primo passaggio a Vulkan: 3,36 token/s, ancora inservibile

Dopo lo screening ROCm, la decisione delle 14:10 era «mantenere Pippo38». Restava
una strada non provata: il backend **Vulkan**, con la build C del passo 4.

## Il profilo

```
--profile gpu --runtime mi50-vulkan --vk-system-memory --host-mmproj --ubatch 32
```

Tre differenze rispetto a tutti i profili ROCm:

- `--profile gpu`: **nessuno** `--cpu-moe`, nessuno `--n-cpu-moe`. Gli esperti
  restano sulla GPU. Solo la PLE va in CPU (`-ot per_layer_token_embd=CPU`) e il
  proiettore visivo resta host (`--no-mmproj-offload`).
- `--vk-system-memory` → imposta `GGML_VK_ALLOW_SYSMEM_FALLBACK=1`: quando la
  VRAM finisce, il driver può allocare in RAM di sistema invece di fallire.
- `--ubatch 32` invece di 128 o 1.

L'ambiente completo del runner Vulkan:

```
HSA_OVERRIDE_GFX_VERSION=9.0.6
HIP_VISIBLE_DEVICES=0
HSA_ENABLE_SDMA=0
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json
GGML_VK_ALLOW_SYSMEM_FALLBACK=1
```

con `--device Vulkan0` sulla riga di comando.

## Il risultato

| Misura | Valore |
|---|---:|
| Token di prompt | 70 |
| Token generati | 927 |
| **Generazione** | **3,36 token/s** |
| Lettura del prompt | 6,29 token/s |
| Primo testo visibile | 168,6 s |
| Durata totale | 286,9 s |
| Terminazione | `stop` |
| **Risposta** | **278 — corretta** |

**Cinque volte più veloce di ROCm, e ancora tre volte sotto la soglia minima.**
Annotazione registrata nello stesso momento:

> Vulkan ha girato senza la contesa del compilatore, ha risposto 278 due volte ed
> è scivolato nel dialetto.

Due informazioni in una riga: la velocità non era penalizzata da carichi esterni,
e **il difetto linguistico era già visibile il 6 dicembre**, prima di qualunque
ottimizzazione. Il testo diceva «Calcolo dla giacenza finale» pur arrivando al
risultato giusto. Questo colloca il problema della lingua *prima* della modifica
alla cache: non è stata l'ottimizzazione a introdurlo.

[Misure e comando](../../evidence/perf/20261206-140332-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Risposta integrale](../../evidence/perf/20261206-140332-qwen4-UD-Q4_K_M-gpu/screen-message.json)

## Dove andava il tempo: la misura che ha indicato la strada

Alle 14:13 è stata lanciata un'esecuzione dedicata al profilo dei trasferimenti,
che campiona ogni secondo i contatori `pcie_bw` di `amdgpu` insieme a VRAM e GTT
occupate. Ventiquattro campioni durante la generazione:

| | VRAM (mediana) | GTT (mediana) | Banda PCIe (stima superiore) |
|---|---:|---:|---:|
| Profilo `--vk-system-memory` | **31,43 GiB** | 18,16 GiB | 0,035 GB/s |

La VRAM è **satura**: 31,43 GiB su 32. E la banda PCIe usata è ridicola — 35
MB/s su un collegamento da 8 GT/s ×16. Il collegamento non era il collo di
bottiglia: **la GPU stava aspettando**.

La lettura che ne è stata data: con il semplice *fallback* di sistema, è il driver
a decidere cosa finisce in RAM, e sceglie male. Riempie la VRAM e poi mette fuori
*quello che capita* — compresi pesi che vengono riletti a ogni token. Il risultato
è un continuo rimpallo di dati piccoli e imprevedibili, che non satura mai il bus
ma costa latenza a ogni passo.

> `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` **non è l'ottimizzazione**. È ciò che impedisce
> al processo di morire, ed era già attivo nell'esecuzione da 3,36 token/s. Chi
> cerca il guadagno del passo 7 in questa variabile non lo troverà.

[Campioni PCIe, VRAM e GTT prima della modifica](../../evidence/perf/20261206-141309-qwen4-UD-Q4_K_M-gpu/pcie-decode.json)

Da qui nasce l'idea del passo 7: **non lasciare scegliere al driver**. Decidere
noi quale tensore va in RAM di sistema — e scegliere la cache KV.
