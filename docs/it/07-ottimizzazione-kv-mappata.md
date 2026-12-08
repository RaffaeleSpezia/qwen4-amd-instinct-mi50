# Passo 7 — L'ottimizzazione: la cache KV mappata in RAM di sistema

**Da 3,36 a 37,59 token/s: 11,2 volte, a parità di pesi, prompt, impostazioni e
seed, con una risposta identica byte per byte.** Questo è il passo che ha
trasformato Qwen4 da curiosità a modello di produzione, e si riduce a una patch di
una cinquantina di righe più una variabile d'ambiente.

## L'idea

Al passo 6 il problema non era la banda PCIe (35 MB/s usati su un ×16): era *quali*
dati finivano fuori dalla VRAM. Il fallback di sistema lascia scegliere al driver,
e il driver sfratta anche i pesi.

La patch sposta la decisione dentro llama.cpp: **la cache KV — e solo la cache KV —
viene allocata in memoria di sistema indirizzabile dalla GPU**, mentre pesi e
buffer di calcolo seguono l'allocazione Vulkan ordinaria e restano in VRAM.

Il punto non ovvio, e la ragione per cui la cosa funziona: i buffer mappati
vengono **presentati allo scheduler come normali buffer Vulkan**. Lo scheduler non
sa che la memoria è in RAM, quindi **continua a far girare l'attenzione sulla
MI50**. Non c'è nessuno spostamento di calcolo sulla CPU.

## La patch

File modificato: `ggml/src/ggml-vulkan/ggml-vulkan-buffers.cpp`
(`patches/vulkan-mapped-kv.patch`). Tre interventi:

**1. Si attiva solo su richiesta.** L'interfaccia del tipo di buffer riceve una
funzione di allocazione *per gruppi di tensori*, ma solo se la variabile
d'ambiente è presente:

```c
/* .alloc_buffer_n */ std::getenv("GGML_VK_MAPPED_KV") ? allocate_tensor_group : nullptr,
```

> Attenzione a un dettaglio operativo: il backend controlla la **presenza** della
> variabile, non il valore. Anche `GGML_VK_MAPPED_KV=0` la **attiva**. Per
> tornare al comportamento originale bisogna rimuoverla (`unset`).

**2. Si può pretendere un heap non locale alla scheda.** `ggml_vk_create_buffer`
guadagna un parametro `require_system_heap`: quando è vero, salta ogni tipo di
memoria il cui heap ha il flag `eDeviceLocal`. Senza questo, il driver
restituirebbe volentieri memoria in VRAM e la patch non farebbe niente.

```c
const auto heap = mem_props.memoryTypes[*mtype_it].heapIndex;
if (require_system_heap && (mem_props.memoryHeaps[heap].flags & vk::MemoryHeapFlagBits::eDeviceLocal)) {
    continue;
}
```

**3. Si riconoscono i tensori della cache per nome.** Un gruppo di tensori viene
trattato come cache KV solo se **tutti** i suoi membri da allocare hanno un nome
che inizia per `cache_k_l`, `cache_v_l` o `cache_idx_k_l`:

```c
kv = std::strncmp(t->name, "cache_k_l", 9) == 0 ||
     std::strncmp(t->name, "cache_v_l", 9) == 0 ||
     std::strncmp(t->name, "cache_idx_k_l", 13) == 0;
if (!kv) break;
```

Notare `cache_idx_k_l`: è l'indice dell'attenzione sparsa di Qwen4 (passo 2), i
5 GiB che un approccio ingenuo si dimenticherebbe.

I gruppi riconosciuti usano memoria `eHostVisible | eHostCoherent` da heap non
locale; tutti gli altri gruppi passano all'allocatore Vulkan normale. L'allocazione
emette una riga di log che serve da verifica:

```
ggml_vulkan: mapped KV in system RAM: 20480.00 MiB
ggml_vulkan: mapped KV in system RAM: 5120.00 MiB
```

**Due righe, 20.480 e 5.120 MiB**: attenzione e indice. Se non si vedono entrambe,
la patch non è attiva e la velocità tornerà a ~3 token/s.

## Il risultato, a confronto diretto

Stesso prompt, stesso seed 42, stesso binario a meno della libreria Vulkan:

| Misura | `--vk-system-memory` | **+ `--vk-mapped-kv`** |
|---|---:|---:|
| Token generati | 927 | 927 |
| **Generazione** | 3,36 token/s | **37,59 token/s** |
| Lettura del prompt | 6,29 token/s | 59,03 token/s |
| Primo testo visibile | 168,6 s | **15,15 s** |
| Durata totale | 286,9 s | **25,83 s** |
| Risposta | 278 | 278 |

Il controllo decisivo: **il messaggio prodotto è identico byte per byte**,
ragionamento compreso — SHA-256 `4870119bd7a282d660c9d1709315cd98a327918b1c4c6e01994d2d8bbe65ec7b`.
Non è un'ottimizzazione che cambia l'uscita: è la stessa risposta, 11,2 volte più
in fretta.

## La prova del meccanismo

Gli stessi 24 campioni al secondo del passo 6, rifatti dopo la modifica:

| | VRAM (mediana) | GTT (mediana) | Banda PCIe (stima superiore) |
|---|---:|---:|---:|
| Prima (`sysmem fallback`) | 31,43 GiB | 18,16 GiB | 0,035 GB/s |
| **Dopo (`mapped KV`)** | **24,06 GiB** | **25,53 GiB** | **0,379 GB/s** |

Si legge esattamente come previsto:

- **7,4 GiB di VRAM liberati**, passati alla memoria GTT (RAM mappata per la GPU).
- Il traffico PCIe **sale di 10,7 volte**: ora la cache KV viaggia davvero sul
  bus. Ed è il comportamento desiderato — 0,379 GB/s è ancora una frazione
  minuscola di un PCIe 3.0 ×16.
- Lo spazio liberato in VRAM ospita i dati letti di frequente, cioè i pesi degli
  esperti. **Il guadagno è stato ottenuto sullo stesso collegamento PCIe**: non si
  è cambiato hardware, si è cambiato *chi* lo usa.

I valori di banda sono dichiarati come **stima superiore** (pacchetti RX/TX al
secondo × payload massimo), non come misura esatta.

[Campioni prima](../../evidence/perf/20261206-141309-qwen4-UD-Q4_K_M-gpu/pcie-decode.json) ·
[Campioni dopo](../../evidence/perf/20261206-141838-qwen4-UD-Q4_K_M-gpu/pcie-decode.json) ·
[Misure dopo](../../evidence/perf/20261206-141838-qwen4-UD-Q4_K_M-gpu/result.json)

## La verifica sui carichi reali

Il problema di magazzino è un controllo rapido, non un collaudo. Alle 14:23 è
partita un'esecuzione completa con le altre due consegne del passo 1:

| Consegna | Prompt | Generati | Generazione | Lettura prompt | Primo testo | Durata |
|---|---:|---:|---:|---:|---:|---:|
| Codice (cache LRU) | 77 | 6.124 | **33,33 token/s** | 63,14 token/s | 107,41 s | 184,95 s |
| Testo lungo | 15.940 | 971 | **31,93 token/s** | 182,36 token/s | 110,41 s | 118,44 s |

Confronto col riferimento del passo 1 (Pippo38: 23,52 e 21,45 token/s): **Qwen4 è
più veloce su entrambe le consegne**, con un contesto configurato quattro volte
più grande. I due modelli tokenizzano in modo diverso, quindi il confronto è
indicativo e non una proporzione esatta.

Sul testo lungo il modello ha ritrovato **la nota esatta con il codice
`VERDE-4721`** su 15.940 token.

Tempi di avvio del runner modificato, nei due lanci registrati: **239,71 s** e
**53,76 s**. La prima carica è sempre lenta (19 GB da disco); le successive nella
stessa sessione sono rapide perché il kernel tiene i file in page cache.

## La qualità, detta per intero

Il codice generato **non era perfetto**, e va scritto:

- L'implementazione della cache LRU ha superato **3.000 operazioni di confronto**
  contro `OrderedDict` (capacità 1, 2 e 7, seed 286). Corretta.
- **I test scritti dal modello contengono due difetti**: un errore di sintassi
  alla riga 78 (`def test_puts Ripetuti_stessa_chiave():`, atteso `(`) e
  un'aspettativa incompatibile — `test_chiavi_hashable_tuple_string_int` si
  aspetta quattro chiavi conservate con capacità tre.
- L'originale **non è stato corretto**: il difetto è registrato, non nascosto.

Stato finale registrato: `throughput_validated_generated_test_suite_defective`.
La velocità è validata; la suite di test generata va rivista prima dell'uso.

[Qualità del codice](../../evidence/perf/20261206-142335-qwen4-UD-Q4_K_M-gpu/coding-quality.json) ·
[Misure complete](../../evidence/perf/20261206-142335-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Risposta sul testo lungo](../../evidence/perf/20261206-142335-qwen4-UD-Q4_K_M-gpu/long-context-message.json)

## Diagnostica: cosa guardare se la velocità torna a ~3 token/s

In ordine, perché due di questi messaggi **ingannano**:

1. **La libreria caricata.** Deve venire da `vulkan-mapped-kv/bin`. Verificare in
   `libraries.json` dell'esecuzione, non nel comando.
   SHA-256 attesa di `libggml-vulkan.so.1.1.1`:
   `7de04b1834eee0b4c80da5fc5edb5f13a8905e11ac244d7d6ff3d92c81446cbb`.
2. **Le due righe `mapped KV in system RAM`** nel log, con i totali 20.480 e
   5.120 MiB.
3. ⚠️ **`GGML_VK_ALLOW_SYSMEM_FALLBACK=1` non prova niente**: era già attivo
   nell'esecuzione da 3,36 token/s.
4. ⚠️ **`offloaded 42/42 layers to GPU` non prova niente**: indica l'assegnazione
   *logica* degli strati e compare in entrambi i casi.
5. Ricordare che **`GGML_VK_MAPPED_KV=0` attiva** la patch (conta la presenza).

[Comandi di compilazione della variante](../../evidence/build/vulkan-mapped-kv-commands.json) ·
[La patch](../../patches/vulkan-mapped-kv.patch)
