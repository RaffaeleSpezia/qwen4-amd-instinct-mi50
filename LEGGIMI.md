![Qwen4-35B-A3B su AMD Instinct MI50 — esperti in comune nei 40 strati: CPU e ROCm restano insieme, Vulkan si stacca dal secondo strato](art/cover-it.svg)

<sub>La copertina è il grafico di misure reali contenute in questo repository: media degli esperti in comune, sugli 8 scelti fra 256, lungo tutti i 40 strati — [`evidence/routing/comparison.json`](evidence/routing/comparison.json), ridisegnato da [`art/make_cover.py`](art/make_cover.py).</sub>

# Qwen4-35B-A3B su AMD Instinct MI50

**Resoconto di lavoro e guida all'installazione per far girare un MoE da 35 miliardi
di parametri con un contesto di 1.048.576 token su una Vega 20 da 32 GiB — compreso
il bug Vulkan che gli faceva cambiare il significato delle frasi, e come è stato
trovato.**

🇬🇧 *English version: [README.md](README.md)*

**[Ottimizzazione autonoma guidata dalle misure](docs/agent-optimization/LEGGIMI.md)** · [Scheda di prova](docs/agent-optimization/experiment.json)

[Caso Colibrì](docs/colibri/CASO.md) · Qwen3.8-Flash-Next su hardware di recupero · 15,09 → **16,05 token visibili/s** (mediana su cinque prompt, 4/5 fedeli). [Registro](docs/colibri/README.md)

[Avvio, utilizzo e arresto dei due profili](docs/colibri/MANUALE-OPERATIVO.md)


**S.T.R.O.N.Z.O. / STR:** [Specialista Temporaneo Reversibile, Orientato alle Necessità, Zero Oblio](docs/str/README.md) — nuovo progetto sperimentale, da avviare dopo aver concluso Colibrì; nessun risultato STR ancora disponibile. [English version](docs/str/README.en.md).

---

## Cos'è successo, in una riga

> ⚠️ **Aggiornamento del 10 dicembre 2026 — era il driver.** L'errore IQ4_XS è
> un bug di **Mesa RADV 24.2.8** su gfx906, corretto da **Mesa 25.2.8 in poi**
> (verificato su 25.2.8 e 26.3.1, stessa build di llama.cpp: risposte corrette
> con il prodotto intero **acceso**). **Usate Mesa ≥ 25.2.8.** Tenete
> `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` solo se siete bloccati su Mesa 24.x.
> → [Passo 18](docs/it/18-verifica-driver.md)

> **0,66 token/s su ROCm → 3,36 su Vulkan → 37,59 con la cache KV mappata in RAM di
> sistema → risposta sbagliata in friulano → due moltiplicazioni IQ4_XS sbagliate
> del 68% → una variabile d'ambiente → risposta corretta a 36,65 token/s.**

## Due risultati che valgono il tempo di lettura

### 1. Un guadagno di 11,2× scegliendo *cosa* esce dalla VRAM

Un MoE da 35B con finestra nativa da un milione di token chiede ~49 GiB: pesi
(21,15 GiB), cache KV FP16 (25 GiB, di cui 5 per l'indice dell'attenzione sparsa di
Qwen4), stato ricorrente e buffer di calcolo. La scheda ne ha 32.

Lasciare che il driver Vulkan sposti in RAM quello che vuole
(`GGML_VK_ALLOW_SYSMEM_FALLBACK=1`) dà **3,36 token/s**: la VRAM si satura a 31,43
GiB mentre il bus PCIe trasporta appena 35 MB/s. La GPU aspetta, perché il driver
sfratta anche i **pesi**, che vengono riletti a ogni token.

Una patch di una cinquantina di righe a `ggml-vulkan-buffers.cpp` sposta quella
decisione dentro llama.cpp: **la cache KV, e solo la cache KV**, viene allocata in
memoria visibile all'host e non locale alla scheda, continuando però a essere
presentata allo scheduler come un normale buffer Vulkan — così l'attenzione resta
sulla GPU.

| | VRAM (mediana) | GTT (mediana) | PCIe | Generazione |
|---|---:|---:|---:|---:|
| Fallback del driver | 31,43 GiB | 18,16 GiB | 0,035 GB/s | 3,36 token/s |
| **Cache KV mappata** | **24,06 GiB** | **25,53 GiB** | **0,379 GB/s** | **37,59 token/s** |

Risposta identica byte per byte, stesso seed, stesso prompt, stessi 927 token —
SHA-256 `4870119b…`. → [Passo 7](docs/it/07-ottimizzazione-kv-mappata.md) ·
[la patch](patches/vulkan-mapped-kv.patch)

### 2. «Il modello straparla» era una moltiplicazione che perdeva metà della sua grandezza

A una normale domanda di aritmetica in italiano il modello ha risposto **243 invece
di 278**, scrivendo in qualcosa che somiglia al friulano. Il suo stesso ragionamento
interno ha svelato il meccanismo:

> *"The user is writing in what appears to be **Friulian** … **«ne» is negation in
> Friulian («not»)**"*

Aveva sbagliato a identificare la lingua dell'input, quindi ha letto il pronome
partitivo «ne» come una particella di negazione — e *«ne riacquista 35»* è diventato
*«non riacquista 35»*.

La traccia a token fissati su CPU, ROCm e Vulkan, confrontata con un riferimento
indipendente ricalcolato in FP64 dai pesi dequantizzati del GGUF, ha localizzato il
guasto:

| Proiezione del primo strato | Pesi | ROCm 7.2 | **Vulkan** | Vulkan, intero off |
|---|---|---:|---:|---:|
| `gate` | IQ4_XS | 0,544% | **67,72%** | 0,0000114% |
| `up` | IQ4_XS | 0,605% | **71,67%** | 0,0000126% |
| `down` | Q5_K | 0,946% | 0,0000205% | 0,0000205% |

La grandezza dell'uscita era **0,497 volte** quella del riferimento: una perdita
sistematica di circa il 50%, non rumore. Il router era innocente: zero violazioni
del top-8 su 3.720 decisioni, e la sua matrice FP32 precisa a 4 × 10⁻⁸.

La correzione è una variabile d'ambiente — `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` —
e la richiesta identica byte per byte restituisce **278**.
→ [Passo 10](docs/it/10-causa-numerica.md) ·
[Passo 11](docs/it/11-correzione-e-verifiche.md)

---

## Da dove iniziare

| Se vuoi… | Vai a |
|---|---|
| **Installarlo e farlo bene** | [**VADEMECUM-it.md**](VADEMECUM-it.md) — prerequisiti, patch, build, riga di comando completa, 4 controlli obbligatori, tabella di diagnostica |
| **Seguire tutta l'indagine** | [**docs/it/INDICE.md**](docs/it/INDICE.md) — 18 passi, con tutti i tentativi falliti |
| **Leggere i paper** | [studio della causa numerica](docs/papers/paper-1-errore-numerico-it.md) · [validazione applicativa](docs/papers/paper-2-italiano-cache-kv-it.md) |
| **Capire come è stato trovato il bug** | [**Lezione**](docs/it/LEZIONE.md) — da «il modello parla friulano» a una moltiplicazione che perde metà del risultato, con le risposte vere del modello |
| **Riusare il metodo** | [Passo 17 — metodo e lezioni](docs/it/17-metodo-e-lezioni.md) |
| **Validare la propria installazione** | [**Suite di validazione**](scripts/validation/LEGGIMI.md) — numeri e senso, tarata sulle risposte vere |
| *Altri modelli su una MI50 (appendice separata)* | [Appendice — MI50 e driver Mesa](docs/it/APPENDICE-MI50-ALTRI-MODELLI.md) — quali formati di quantizzazione Mesa 24.x calcola male, come usare un Mesa recente senza aggiornare il sistema |

## Prestazioni finali

Misurate su 2× Xeon E5-2620 v2 (senza AVX2), 168 GiB di RAM, una MI50 da 32 GiB,
PCIe 3.0 ×16, Ubuntu 24.10, Mesa RADV 24.2.8 (prodotto intero spento; per Mesa più recenti vedi il Passo 18).

| Carico | Prompt | Generazione |
|---|---:|---:|
| Aritmetica breve | 70 | **37,6 token/s** |
| Generazione di codice (6.124 token in uscita) | 77 | **33,3 token/s** |
| Recupero in un documento lungo | 15.940 | **31,9 token/s** (lettura 182 token/s) |
| Seguito, 32k in cache | 33.028 | **30,1 token/s** |
| Seguito, 128k in cache | 131.334 | **23,3 token/s** |

La lettura a freddo del prompt è il costo da pianificare: **3,5 minuti a 32k, 23,75
minuti a 128k**. Il riuso del prefisso fa poi costare il secondo turno 88 token e
1,75 s invece di 24 minuti. → [Passo 13](docs/it/13-cache-kv-lunga.md)

## Cosa questo lavoro **non** sostiene

È un resoconto di lavoro, non una suite di benchmark. Detto chiaramente:

- **L'italiano resta imperfetto.** Dopo la correzione, 15 criteri su 17 soddisfatti
  su cinque consegne, ma restano intrusioni di altre lingue in 4 risposte su 5. È un
  **difetto noto di Qwen4**, documentato in modo indipendente su RTX 5080, sul
  checkpoint ufficiale BF16/FP8 e con decodifica greedy: non dipende dalla MI50.
- **Un errore semantico è sopravvissuto alla correzione e non è colpa del
  runtime.** Il modello ha trasformato «non prima di venerdì» in «entro venerdì».
  Riproducendo l'esatto prefisso di 1.906 token e ricalcolando tutti i 248.320
  logit in FP64, quel token risulta al **98,73% di probabilità con l'aritmetica
  corretta a 1,97 × 10⁻⁶**. La preferenza sta nel modello.
  → [Passo 14](docs/it/14-testa-finale-e-controprova-rocm.md)
- Una esecuzione per carico; parte visiva mai valutata; finestra da 1 M mai
  esercitata per intero (massimo 12,5%); nessun confronto Q4/Q5; testa MTP spenta.
- I pesi sono una quantizzazione comunitaria **abliterata** (SC117), non il
  checkpoint ufficiale Qwen: per conclusioni sul modello serve il confronto descritto
  nel [passo 16](docs/it/16-questioni-aperte.md).

## Com'è organizzato il repository

```
VADEMECUM.md / VADEMECUM-it.md   guida all'installazione (EN / IT)
README.md    / LEGGIMI.md        questa pagina (EN / IT)
docs/en/     docs/it/            18 documenti a passi per lingua
docs/papers/                     i due paper: originali italiani + PDF + traduzioni inglesi
patches/                         le tre patch Vulkan per gfx906
config/                          voce di catalogo di produzione, comando effettivo, metadati GGUF
scripts/                         banco di prova (probe.py), scaricatore, strumenti di confronto
evidence/                        le misure dietro ogni numero di queste pagine
  ├── build/                     script di compilazione, log, impronte dei binari
  ├── perf/                      risultati per esecuzione, invocazioni, risposte, campioni PCIe/VRAM
  ├── routing/                   traccia degli esperti, riferimento FP64, MUL_MAT_ID isolato
  ├── italian/                   le cinque consegne, protocollo, trascrizioni cieche, giudizi
  ├── kvcache/                   studio di profondità 32k / 64k / 128k
  ├── finalhead/                 replay della testa finale, proiezione FP64 di tutto il vocabolario
  └── rocm/                      il crash di rocBLAS
```

Ogni numero nella documentazione rimanda al file da cui proviene.

## Crediti e licenza

Lavoro originale di **Raffaele Spezia (Lele)** sul proprio hardware, con
l'assistenza di modelli Codex e Claude. Lele ha definito il requisito di italiano
standard e il criterio di arresto al primo controesempio, ha segnalato il
comportamento in italiano e ha proposto di confrontare la selezione degli esperti.

Documentazione, patch, script e copertina sono rilasciati con **licenza MIT** —
vedi [LICENSE](LICENSE), e [NOTICE.md](NOTICE.md) per cosa la licenza copre e cosa
no. Il repository è citabile tramite [CITATION.cff](CITATION.cff).
