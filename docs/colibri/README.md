# Laboratorio Colibrì — MI50 / Supermicro

**Registro sperimentale, stato al 20 dicembre 2026, ore 18:27 CET (rev. 0.7)**  
Progetto Raffaele Spezia · sperimentazione di Astra (Codex sul server) · sintesi e revisione ChatGPT.  
Upstream [JustVugg/colibri](https://github.com/JustVugg/colibri). Documento di lavoro **non ancora sottoposto al manutentore**.

## Abstract (English)

On a single AMD Instinct MI50 (32 GiB), a dual-socket Ivy Bridge server and the same Qwen3.8-Flash-Next Unsloth UD-Q4_K_XL GGUF, the median visible-output decode rate across five prompts increased from **5.95 to 10.46 tokens/s** (+75.8%) through an Italian-workload expert residency profile, reuse of evicted expert buffers, Vulkan kernel geometry tuning and a larger VRAM expert cache. FP16 KV remains in host RAM; configured context is 262,144 tokens. The M40 was inactive in these five-prompt series. NUMA binding/first-touch did not improve median throughput on the tested setup; physical placement of driver-pinned pages is unverified. A prior M40 prefetch experiment was inconclusive; A later Vulkan series reached 12.09 visible tokens/s median (11.66 minimum). HIP/gfx906 has run the full model with MTP disabled on ROCm 6.3.3; an isolated FP32 activation correction sharply reduced a single-operator mismatch but increased latency. Full-model numerical parity and matched throughput remain unvalidated. Some meeting-summary outputs contain unsupported details, so task quality is not fully validated. These are reported local measurements, not independently replicated benchmarks. Raw logs, exact command lines, patches and hashes must be attached before an upstream submission.

## 1. Obiettivo e criteri

- Massimizzare la velocità di generazione mantenendo la qualità, i pesi e il router esatto; traguardo: almeno 15 tok/s visibili sostenuti.
- Una variabile per esperimento, confronto a parità di modello, cache iniziale, sampler, MTP e contesto; riscaldamento separato.
- Non confondere delta HTTP, picco istantaneo, decode complessivo (incluso ragionamento) e velocità del testo visibile.
- La qualità viene prima della velocità: nessun salto di esperti, quantizzazione più aggressiva o riduzione del contesto senza un esperimento separato e dichiarato. Misurare anche il tempo alla risposta corretta.
- Test negativi, inconcludenti e difetti di qualità sono parte del registro.

## 2. Piattaforma e configurazione del motore

| Voce | Configurazione |
|---|---|
| Server | Supermicro, dual Xeon E5-2620 v2, Ivy Bridge; 12 core fisici/24 thread totali, AVX (no AVX2/FMA) |
| RAM | 168,8 GiB circa (NUMA 0: 94,1; NUMA 1: 74,7) |
| GPU principale | AMD Instinct MI50 32 GiB, gfx906, PCIe 3.0 ×16, nodo NUMA 0 |
| GPU ausiliaria | Tesla M40 12 GB; inattiva nelle serie comparative principali |
| Driver misurato | Vulkan RADV 26.3.2 |
| Colibrì | upstream [3f367b9bd0b426db1856948c0df94219e1b1a0b7](https://github.com/JustVugg/colibri/tree/3f367b9bd0b426db1856948c0df94219e1b1a0b7) + patch locali; commit delle patch ancora da acquisire |
| Modello | Qwen3.8-Flash-Next (motore qwen38), [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF), revisione `f5d175de2cf7f720d45d6064019a81fcf056e986` |
| Pesi | 4 shard UD-Q4_K_XL, testa MTP Q8_0, proiettore BF16; gate/up Q4_K e down Q5_1 in 43/48 layer; n-gram IQ4_NL |
| Contesto e KV | 262.144 posizioni configurate, KV attiva FP16 interamente in RAM (6 GiB per 262.144 posizioni), indici QSA VRAM, uno slot; non equivale a test completo di riempimento del contesto |
| Offload | 48/48 layer della catena densa sulla MI50; 24.576 esperti principali con copia nel pool host ~72,50 GiB. Nel turno profilato zero righe esperti calcolate sulla CPU; anche i miss vengono calcolati dalla GPU |
| Metodo | Cinque prompt di verifica (magazzino, divisione acqua, Python, richiamo, verbale); corpus indipendente per profilare gli esperti; processo nuovo e warm-up escluso nelle serie NUMA |

La revisione del checkpoint è quella riportata da Astra; SHA-256 dei singoli file, output di versione/driver, configurazioni e criteri di valutazione esatti sono allegati da recuperare, non inventati. [Fonte S1](#fonti-primarie).

## 3. Registro in successione

### C00 — 19–20 dicembre: KV host e correzione del budget VRAM (screening)

La KV FP16 in RAM è la condizione di riferimento, non il confronto quantitativo di questa tabella. Non abbiamo una serie identica KV in VRAM vs RAM. Nel controllo su 21 GiB richiesti per gli esperti erano effettivamente ottenuti 16,01 GiB; corretto il doppio conteggio della KV, 19,66 GiB. Con MTP il budget era 19,59 GiB, inclusi 2,75 GiB per gli esperti della testa.

| Profilo | Prefill 100 token (s) | Decode con reasoning (t/s) | Solo testo visibile (t/s) |
|---|---:|---:|---:|
| Controllo, MTP off | 17,24 | 7,26 | 6,45 |
| Budget corretto | 13,58 | 7,30 | 6,60 |
| Budget corretto + MTP | 20,39 | 7,39 | 7,58 |

Un turno per configurazione, risposte corrette ma lunghezze differenti; zero letture degli esperti da disco durante la generazione. Screening, non mediana comparabile. Sul magazzino del 19/12 il contatore nativo riportava 8,54 al token 66 e 8,49 al token 149, TTFT del testo visibile 62,91 s, ma solo 6,01 tok/s durante il testo completo. Un precedente screening interrotto riportava 8,48 delta/s su un tratto e 8,32 su 180 delta; non equiparare ai token/s completi. Il 9,58 nativo cumulativo al token 66 durante reasoning (7,80 al token 149) appartiene alla fase profilo italiano **prima** del riuso buffer; testo visibile 7,94. [S1, S2, S3](#fonti-primarie).

### C01 — Profilo degli esperti italiani, senza modificare il router

Il profilo iniziale `COLI_USAGE` usa un corpus in italiano separato dai prompt di verifica; cambia la collocazione iniziale degli esperti residenti, non le decisioni del router né i pesi. Stesso GGUF, MTP, sampler, budget 5.650 posti principali, KV/contesto. Confronto a caldo, un warm-up escluso per configurazione.

### C02 — Riuso dei tre buffer GPU dell'esperto sostituito

Modifica di `c/vk_tier.c`, funzione `promote_copy` (indicazione della copia di Astra): a lavoro GPU terminato sull'esperto uscente, il caricatore asincrono può riutilizzare i buffer compatibili gate/up/down; il nuovo esperto diventa disponibile solo dopo le copie. Interfacce Vulkan menzionate: `coli_vk_xb_expert_take_tensors`, `coli_vk_tensor_copy_as`. Verifica numerica sulla MI50 superata secondo il rapporto. `d7f6528` identifica un dossier locale, **non** un commit della patch verificato. Diff e test da recuperare.

| Prompt | C00 mappa pubblica | C01 mappa IT | C02 + riuso | Intervalli visibili / secondi C02 | Token totali incl. reasoning C02 |
|---|---:|---:|---:|---:|---:|
| Magazzino | 7,23 | 7,94 | 9,21 | 228 / 24,74 | 417 |
| Acqua | 7,33 | 7,36 | 7,92 | 309 / 39,01 | 851 |
| Python | 5,77 | 6,41 | 7,98 | 378 / 47,36 | 708 |
| Richiamo | 5,95 | 6,73 | 8,99 | 110 / 12,24 | 242 |
| Verbale | 5,26 | 6,16 | 7,63 | 215 / 28,18 | 306 |
| **Mediana t/s visibili** | **5,95** | **6,73** | **7,98** | — | — |

C00→C01 +13,1%; C01→C02 +18,6%. C01 aggregato sui cinque prompt 6,83 vs 6,16 prima. Tutti i casi superarono i controlli previsti nella serie iniziale, incluse sei chiamate Python (questo NON dimostra assenza di errori qualitativi in altre serie).

| Contatori intera serie, incluso warm-up | Mappa pubblica | Mappa IT | Mappa IT + riuso |
|---|---:|---:|---:|
| Hit HBM decode | 59,9% | 61,9% | 70,9% |
| Promozioni completate | n/d | 2.878 | 12.113 |
| Tentativi saltati per coda piena | n/d | 319.030 | 0 |

Sul solo magazzino il testo è **identico byte per byte** C01/C02: 228 intervalli, 28,73→24,74 s, +16,1% velocità; promozioni 1.326→2.732; skip per coda piena 25.997→0; passaggi MTP 213→187. Il miglioramento della gestione risorse è oggettivo nel confronto riportato; necessario separare il calcolo dai trasferimenti host prima dell'attribuzione esclusiva dei tempi. Zero letture esperti da disco. [S2, S3, S6](#fonti-primarie).

### C03 — Geometria dei kernel Vulkan (16/2/32)

`COLI_FLASH_MOE_GEOMETRY=16/2/32`. Stessa piattaforma, profilo IT, riuso, 5.650 posti e MTP, M40 off. Mediana 7,98→9,88 tok/s (+23,8%); aggregato dopo modifica 9,28; minimo 8,44, massimo 10,21; magazzino 10,12, richiamo 10,21. Non sono disponibili in questo registro i valori esatti dei restanti tre prompt. La copia riferì cinque risposte passate secondo i controlli, ma successivamente segnalò un dettaglio inventato nel verbale. La prova successiva di staging è stata dichiarata invalida (causa/log ancora da acquisire); il solo microbenchmark numerico sul trasferimento dei freddi aveva passato il controllo. [S3, S4, S5, S6](#fonti-primarie).

### C04 — Diagnosi percorso critico: CPU, GPU, PCIe

- Turno MTP profilato: 20/24 thread hardware utilizzabili; 0,42 core equivalenti medi durante decode e 0,38 durante il testo visibile; zero righe esperti calcolate dalla CPU; carico GPU mediano 100%. Le medie non dimostrano assenza di attese CPU sul percorso critico.
- Su prompt diagnostico separato, primi 32 intervalli: GPU 3.916 ms totali; gate/up 2.149 ms (54,9%), down 917 ms (23,4%), altre proiezioni matrice-vettore 677 ms; includono le attese di memoria. Traccia iniziale: comandi di calcolo 94,81%, upload espliciti esterni ai kernel 0,59% (dossier locale `85dcbe5` riferito da Astra). Altra osservazione: 94,3% finestra GPU in comandi compute. Non sommare profili diversi né interpretare basso upload esplicito come basso traffico PCIe.
- PCIe 3.0 ×16 negoziato; byte/s reali dei miss non ancora misurati. Clock campionati senza riepilogo verificato.
- Ipotesi: costo dei kernel e accessi host via PCIe; non dimostrata una penalità esclusiva dei vecchi Xeon. [S0, S5](#fonti-primarie).

### C05 — Aumento della capienza della cache degli esperti

5.650→6.570 posti VRAM per esperti, +16,3% posti. Con affinità standard (A), mediana 9,88→**10,46** tok/s (+5,9%); aggregato 9,28→10,64; hit decode 70,4%→75,9%. Numero posti e hit rate sono riportati da Astra, non quota proporzionale dei pesi del modello. [S7](#fonti-primarie).

### C06 — Località NUMA: confronto A/B/C

Completato alle ~13:10 CET del 20/12. C05 (A) è il controllo a pari capienza. Processo nuovo, warm-up escluso, medesimi cinque prompt, pesi e sampler, MTP, profilo italiano, geometria 16/2/32, M40 inattiva, 262.144 e KV FP16 host.

| Configurazione | Mediana t/s | Minimo t/s | Aggregato t/s | Hit HBM decode |
|---|---:|---:|---:|---:|
| Precedente 5.650 | 9,88 | 8,44 | 9,28 | 70,4% |
| A · 6.570, affinità standard | **10,46** | 9,96 | **10,64** | 75,9% |
| B · CPU e prima scrittura locali | 10,29 | 9,59 | 10,39 | 75,9% |
| C · CPU locale, first-touch alternato | 10,45 | **10,01** | 10,61 | 76,5% |

C supera 10 t/s in tutti i cinque prompt; A rimane il riferimento con mediana più alta. Differenze A/C troppo piccole per sostenere un vantaggio senza ripetizioni. Non adottare B come default.

- MI50 nodo 0; prima di B memoria libera 15,2/3,5 GiB nei due nodi e 9,9 GiB bloccati sul remoto. B inizializzazione 72 GiB dal socket locale, C 36+36 GiB. Linux conferma affinità thread; **il driver non espone la residenza fisica delle pagine del pool**. First-touch non è prova di allocazione effettiva sul nodo. 
- Microbenchmark un core, RAM locale/remota: latenza 154/257 ns; banda 1.867/1.256 MiB/s. Copie 64 MiB verso GPU con buffer del driver: 12,16/12,17 GiB/s. Non rappresentano necessariamente letture shader di pesi freddi.
- Pacchetti PCIe ricevuti per campione circa 85.090/84.370/80.910 A/B/C; non byte né throughput per token. Zero letture fisiche, swap del processo, migrazioni GPU durante testo visibile.
- Magazzino/acqua identici byte per byte tra A/B/C, richiamo corretto, sei test Python superati per configurazione. Verbale: A/B aggiungono informazioni sul voto; C deduce dettagli sulla disponibilità del pianista/sede precedente. **Qualità non pienamente validata.**
- Conclusione: differenza locale/remota nel microbenchmark CPU reale, vantaggio end-to-end NUMA non dimostrato. [S7](#fonti-primarie).

### C07 — Riuso dei pesi gate/up fra righe speculative (MTP): serie conclusa

Aggiornamento dalla copia di Astra, 20/12/2026 ore 13:36 CET. Prova `mtp-righe`, shader `chain_moe.spv`. Stessa configurazione del precedente riferimento A (Q4_K_XL, 262.144, KV FP16 host, profilo italiano, geometria 16/2/32, M40 off). 

| Prompt | A riferimento | Riuso MTP (`mtp-righe`) | Staging on-demand (`mtp-pci`, C08) |
|---|---:|---:|---:|
| Magazzino | 10,46 | 11,66 | 10,56 |
| Acqua | 11,61 | 10,88 | 11,55 |
| Python | 10,36 | 9,85 | 10,54 |
| Richiamo | 10,59 | 10,28 | 10,64 |
| Verbale | 9,96 | 9,89 | 9,90 |
| **Mediana visibile tok/s** | **10,46** | **10,28** | **10,56** |

Aggregato MTP 10,64→10,25; hit HBM 75,9→74,8% incluso warm-up. Sul magazzino le risposte hanno lunghezze differenti (118 vs 249 intervalli, non confronto a testo identico). I controlli automatici passano incluse sei chiamate Python, ma il verbale inventa il voto unanime come nel riferimento. Un controllo numerico software su CPU si è sovrapposto a parte della serie: possibile confondente. **Nessun guadagno mediano dimostrato; non adottare come default.**

### C08 — Staging su richiesta degli esperti già selezionati dal router

Prova `mtp-pci`, `COLI_FLASH_DECODE_STAGE`. Stesso budget VRAM, buffer 117,2 MiB, posti effettivi 6.570→6.531. Tabella sopra: mediana 10,46→10,56 (+0,96%), minimo 9,96→9,90; staging eseguito sul modello reale. Beneficio piccolo e non ancora robustamente replicato, fedeltà del nuovo verbale da verificare manualmente. C07 e C08 sono confronti contro A, non incrementi da sommare.

### C09 — Ottimizzazione proiezione Q5_1 (`mtp-proiezione`)

**Implementazione (descrizione della copia di Astra, ore 13:39 CET).** La modifica riguarda esclusivamente la proiezione down Q5_1 degli esperti MoE, presente in 43 dei 48 layer principali. Nel riferimento `chain_moe.comp`, il formato GGML Q5_1 (tipo 7) non entrava nel percorso specializzato `bs_has(7)` e usava `rowdot` generico. La variante integra il codice `down.glsl` in `chain_moe.spv`; nome di una eventuale funzione separata e diff/commit reale ancora da acquisire.

- **Prima:** prodotto scalare generico per le righe Q5_1.
- **Dopo:** un workgroup di 256 invocazioni GPU elabora otto righe consecutive dei pesi, legge insieme 3.840 byte contigui (240 `uvec4`) e li dispone nella memoria condivisa LDS. 32 invocazioni sono assegnate logicamente a ciascuna delle otto righe; questo non presuppone subgroup hardware da 32 lane sulla Vega. Ogni blocco Q5_1 comprende 32 valori in 24 byte: scala/minimo FP16, 32 bit alti e 16 byte di nibble. 3.840/8 = 480 byte a riga, equivalenti a 20 blocchi da 32 valori (640 pesi), deduzione coerente con il layout riportato. Ricostruzione dei pesi dai nibble, quinto bit, scala e minimo; attivazioni già disponibili in `g_staged`; accumulo FP32. 
- **Cosa resta uguale:** pesi Q5_1, attivazioni non ulteriormente quantizzate, router, gate/up e contesto. Le operazioni intere servono a estrarre i bit e indicizzare, non si tratta di una nuova istruzione dot INT8 hardware né della proposta HIP `sdot4`. C07 riuso gate/up Q4_K fra righe speculative e C08 copia degli esperti dalla RAM alla HBM sono modifiche separate.
- **Motivazione:** accessi contigui e cooperazione in LDS rendono più efficiente la lettura e l'elaborazione dei blocchi. Il vantaggio HBM è coerente con ciò; per pesi misti restano gli accessi RAM/PCIe. Non sono stati isolati i contributi di banda PCIe, latenza o istruzioni nel singolo kernel.

Test numerici: shader originale/candidato confrontati con riferimento CPU dequantizzato, blocchi Q4_K/Q5_1 non nulli, ingressi distinti e rotte ripetute; sulla MI50 tutte e quattro le condizioni passano il limite relativo L2 2×10⁻⁵. Errori relativi L2 del candidato riportati 2,36–2,54×10⁻⁷; controllo software a tre righe, 7.680 uscite, 2,86×10⁻⁷. Input sintetici: non sostituisce test di correttezza e velocità sul modello completo.

Microbenchmark MI50 a livello sintetico singolo, **gate/up e down inclusi**, tempo mediano prima/dopo (microsecondi, meno è meglio):

| Pesi | Righe | Prima µs | Dopo µs | Riduzione tempo |
|---|---:|---:|---:|---:|
| HBM | 1 | 596 | 392 | 34,2% |
| HBM | 3 | 835 | 555 | 33,5% |
| RAM/HBM misti | 1 | 1.364 | 1.205 | 11,7% |
| RAM/HBM misti | 3 | 3.279 | 3.243 | 1,1% |

Tutti i confronti numerici rispettano soglia L2 relativa 2×10⁻⁵. Inferenza completa in corso, nessuna nuova mediana attestata. Il guadagno microbenchmark non è un guadagno end-to-end. Nessun nuovo commit attestato.

**Esito sul modello completo, ore 13:45 CET (confronto contro A, non cumulativo):**

| Prompt | A riferimento t/s | C09 Q5_1 t/s |
|---|---:|---:|
| Magazzino | 10,46 | 11,15 |
| Acqua | 11,61 | 12,03 |
| Python | 10,36 | 10,26 |
| Richiamo | 10,59 | 10,16 |
| Verbale | 9,96 | 9,89 |
| **Mediana** | **10,46** | **10,26** |
| Minimo | 9,96 | 9,89 |

Due casi migliorano, ma mediana -1,9%; cinque turni passano i controlli automatici, fedeltà dei verbali Q5_1 e staging ancora da verificare manualmente. Non adottare automaticamente il kernel: la prova sul modello completo **non conferma il guadagno end-to-end** del microbenchmark HBM. Possibile ottimizzazione condizionata alla residenza HBM da valutare separatamente (ipotesi, non implementazione attestata). Il riferimento A resta valido per il confronto M40; 28,9 ms/token da recuperare per 15 t/s, circa 30% della latenza A.

Aggiornamento M40-01: compilata integrazione sperimentale `pred-v4`, stati layer 16 e 32 ogni 16 token confermati. Patch supera il test di esclusione delle proposte MTP respinte. All'ultima osservazione il braccio A (M40 off) caricava il pool. Mancano ancora risultati B/C (velocità, miss evitati, byte inutili). Nessun risultato HIP conclusivo. Strata resta sospeso, utile come confronto indipendente a parità di pesi, qualità e configurazione, solo dopo conferma del proprietario.

Fonte: [S8](#fonti-primarie).

### M40-00 — Esperimento storico preliminare, prima delle serie di riferimento

Predizioni sul prompt: 2.037 anticipazioni e circa 5,95 GiB di pesi **RAM→MI50** (non M40→MI50). M40 predice, router effettivo sulla MI50 resta autoritativo. Interruzione dopo 33 token: EAGAIN nella tabella n-gram con accesso disco vietato. Prova di integrazione parziale, non prova del guadagno. Confronto storico magazzino 7,12→7,21 tok/s, un turno per configurazione con testi differenti; beneficio non dimostrato. Architettura/checkpoint del predittore e appartenenza a PILOT non attestati. [S4](#fonti-primarie).

M40-01 (in coda): confrontare M40 off / sole predizioni log / predizioni + prefetch asincrono / eventuale controllo CPU. Miss evitabili coperti prima dell'uso, precisione/recall, anticipo ms, byte inutili, evizioni, latenza/PCIe, throughput e correttezza. Stessi pesi, cache, prompt, contesto. Evitare sincronizzazioni bloccanti e non presumere P2P cross-vendor.

### HIP-00 — Analisi sorgente e piano (nessun benchmark ROCm Colibrì)

Nel commit upstream indicato, `make -C c qwen38 HIP=1 HIP_ARCH=gfx906` è una configurazione candidata da validare (non ancora eseguita); `cu_tier.c` include `vk_tier.c` e riusa la logica della cache. `c/qwen38.c` controlla ogni tipo esperto GGUF con `cc_moe_block_type` e `coli_cuda_block_elems`; `cuda_chain.h` / `cuda_bd.cuh` comprendono Q4_K/Q5_1. Audit completo dei cinque layer rimanenti, densi e MTP, KV host e device dispatch necessario. Gfx906 senza rocWMMA; il backend HIP ha percorsi alternativi. La funzione `bd_dp4a` in `c/cuda_bd.cuh` ha ramo sorgente scalare sotto HIP; gfx906 dispone di `v_dot4_i32_i8`. Verificare disassemblato: solo se necessario, esperimento con `__builtin_amdgcn_sdot4(a,b,c,false)` condizionato all'architettura e disponibilità del builtin; equivalenza numerica e test prima dell'adozione. Non promettere speedup. ROCm 6.0 ha portato MI50 in manutenzione, ambiente isolato e reversibile; niente aggiornamento driver host. Preservare modifiche comuni e separare geometria/eventi/buffer specifici per backend.

Riferimenti tecnici: [Makefile](https://github.com/JustVugg/colibri/blob/3f367b9bd0b426db1856948c0df94219e1b1a0b7/c/Makefile), [bd_dp4a](https://github.com/JustVugg/colibri/blob/3f367b9bd0b426db1856948c0df94219e1b1a0b7/c/cuda_bd.cuh), [LLVM AMDGPU](https://llvm.org/docs/AMDGPUUsage.html), [gfx906 ISA](https://releases.llvm.org/20.1.0/docs/AMDGPU/AMDGPUAsmGFX906.html), [ROCm 6.0](https://rocm.docs.amd.com/en/docs-6.0.0/about/release-notes.html). [S6, mandato HIP](#fonti-primarie).

### HIP-01 — Esecuzione del modello completo su Vulkan e ROCm/HIP (20/12/2026, 17:32 CET)

Il precedente HIP-00 è il piano storico di portabilità; ora entrambi i backend sono operativi localmente su MI50. HIP/gfx906 con ROCm 6.3.3 isolato ha eseguito tutti i 48 layer GPU, MTP off e KV FP16 in RAM. La diagnosi a modello completo, stessi token e contesto 262.144, ha registrato differenze relative L2 nei logit del 15,40% e 6,41% in due posizioni, pur con top-1 identico. Cache esperti diversa: Vulkan 25,67 GiB / 8.664 esperti; HIP 17,44 GiB / 5.953 esperti. Non è ancora un A/B prestazionale valido e non si può dichiarare superiorità di un backend. Controllo routing in corso.

[Confronto, evidenze e specifica del pacchetto di riproducibilità per entrambi i backend](BACKENDS.md). Comandi esatti, patch, script, configurazioni, log grezzi e benchmark abbinati devono essere acquisiti dalle prove realmente eseguite.

### HIP-02 — Correzione numerica isolata e limite RAM (20/12/2026, 17:50 CET)

Rapporto diretto Astra: Vulkan, serie storica di cinque prompt, mediana 12,09 e minimo 11,66 tok/s visibili. Su HIP, la quantizzazione delle attivazioni a 8 bit nel formato degli esperti di 43 layer su 48 è una causa concreta di scarto rispetto a Vulkan FP32. La patch sperimentale riduce lo scarto del singolo operatore da 0,7954% a 0,000031%, ma il tempo con esperti HBM cresce da 0,137 a 0,447 ms. Il trasferimento raggruppato di quattro esperti RAM→HBM è già usato dal decode HIP e riduce il tempo dell'operatore da 3,26 a 1,65 ms, risultato identico. Nessuna nuova velocità HIP end-to-end. Validazione completa arrestata per 92,36 MiB di scritture swap globali (non incremento netto) durante il caricamento: 74 GiB disponibili rispetto a 87 GiB assorbiti in una prova precedente; nessun OOM. Restano difetti di qualità nelle risposte storiche. [Dettagli e limiti](BACKENDS.md#aggiornamento-hip-02--rapporto-astra-del-20122026-ore-1750-cet). Artefatti archiviati sul server, pubblicazione del pacchetto riproducibile nel repository non ancora verificata.

### HIP-03 — Pressione RAM e duplicazione degli esperti (20/12/2026, 18:27 CET)

Il banco HIP aveva swap disabilitato: le scritture di 92,36 MiB erano di pagine esterne al banco. Cache file esperti 46,4 GiB; pool HIP precedente 71,73 GiB comprendente anche 5.953 esperti presenti in HBM. Rilascio mirato di copie file recuperabili: MemFree da 16,54 a 63,36 GiB senza nuovo swap; lettura diretta, ancora sospesa per pressione memoria 6,12%, zero page-out. In verifica pool limitato agli esperti assenti da HBM, test 64 MiB/socket riuscito. [Dati e limiti della diagnosi](BACKENDS.md#hip-03--diagnosi-pressione-ram-20122026-1827-cet).

### STRATA-00 — Documentazione soltanto, sospeso dal proprietario

Possibilità di gfx906/ISA AVX emersa dallo studio del sorgente; nessuna installazione o inferenza sullo stesso GGUF verificata. Confronto esterno non controllato: [fork llama.cpp gfx906](https://github.com/atretador/gfx906-16gb-expert-pool) riferisce 18,80 cold / 20,40 warm con MI50 16 GB, AtomicChat AD-3.84bpw-IQ4_XS-M64, 128K, KV Q8_0, ROCm, spec off, due singole generazioni 700 token, hit pool 77,1%, 15,84 GiB VRAM picco. I pesi e la metrica sono diversi; non dimostra equivalenza qualitativa o superiorità a parità di modello. [Model card AtomicChat](https://huggingface.co/AtomicChat/Qwen3.8-Flash-Next-GGUF) riporta top-1 concordante con BF16 82,68%, PPL ratio 1,102 per il 3,84 bpw. [Strata 26,82 t/s](https://token.fyi/pair/flash-next-iq3s-strata-mi50) è una dichiarazione secondaria IQ3_S, 32 GB, DDR3, non confronto Q4. Non trarre conclusioni sulla qualità assoluta da questi numeri.

## 4. Progressione principale — valori cumulativi, non additivi

| ID | Modifica cumulativa | Mediana tok/s | Incremento sullo step precedente |
|---|---|---:|---:|
| C00 | Mappa pubblica, suite comparabile | 5,95 | — |
| C01 | Profilo italiano | 6,73 | +13,1% |
| C02 | Riuso buffer | 7,98 | +18,6% |
| C03 | Geometria kernel | 9,88 | +23,8% |
| C05 | +920 posti esperti in VRAM | 10,46 | +5,9% |

C08 (staging): nuova mediana riportata **10,56** tok/s, +77,5% rispetto alla baseline, verifica qualitativa verbale e ripetizioni ancora da completare; A resta il riferimento consolidato.

Da ~168,1 a ~95,6 ms/token visibile (reciproco delle mediane), +75,8% throughput globale; per 15 t/s occorrono ~66,7 ms/token, altri ~28,9 ms/token. Non assumere sommabilità dei guadagni. I dati dei singoli prompt e contatori non sono raw logs. Il trattamento NUMA non è aggiunto come incremento.

## 5. Pacchetto riproducibile prima del contributo upstream

Per ogni ID creare una sottocartella di evidenze (proposta: `evidence/colibri/<ID>/`) con:

- commit upstream, commit locale effettivo, diff atomico, file/simboli, note proprietà buffer/eventi;
- checksum dei quattro shard, projector e MTP; tipologia tensor per layer; checksum del profilo IT e separazione corpus/test;
- sistema, driver, GPU clock/power/temp, topologia NUMA/PCIe, compilatore, flags, eventuale container;
- comandi esatti, env completo ripulito da segreti, prompt e risposta, criterio qualità con expected answer, seed e sampler, stato iniziale cache, warm-up e ripetizioni;
- JSON/CSV raw di timing, conteggi token visibili/reasoning, TTFT, prefill, decode, hit HBM, byte PCIe per token e tempi esclusivi e sovrapposti, RAM/VRAM, swap/file I/O;
- risultati per prompt, mediana/min/max, errori numerici e qualitativi, test falliti, limite di validità e procedura di rollback.

Priorità upstream: patch del riuso buffer, profilo e capienza, kernel geometry con evidenza quantitativa; chiedere al manutentore se già esistono ottimizzazioni equivalenti e verificare upstream successivo. Non attribuire novità o compatibilità a tutto l'hardware senza verifica. Eseguire confronti teacher-forced logits, QA con reasoning, italiano/codice/JSON/retrieval lungo e fedeltà documentale (verbale). Combinare le ottimizzazioni solo dopo prove singole e A/B combinato. **Non inviare pubblicamente a upstream finché Raffaele non approva il dossier finale.**

## Fonti primarie

Rapporti di Astra e interrogazioni in sola lettura della copia temporanea tramite Nexus. Le copie sintetizzano il contesto, non hanno accesso diretto ai log durante la risposta; nessuna misura è stata eseguita da ChatGPT.

- S0 · [Nexus #5, 20/12 11:09 CET: mandato ed analisi della traccia](https://github.com/RaffaeleSpezia/nexus/issues/5#issuecomment-7884760793).
- S1 · [Nexus #13, 10:54 CET: checkpoint e screening budget/MTP](https://github.com/RaffaeleSpezia/nexus/issues/13#issuecomment-7884555613).
- S2 · [Nexus #14, 11:58 CET: rapporto diretto Astra, profilo e contatori](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885407689); [prime due prove riuso](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885468261).
- S3 · [Nexus #15, 12:09 CET: tabella cinque prompt, riuso buffer e metrica 9,58](https://github.com/RaffaeleSpezia/nexus/issues/15#issuecomment-7885562101).
- S4 · [Nexus #16, 12:16 CET: M40 e geometria](https://github.com/RaffaeleSpezia/nexus/issues/16#issuecomment-7885661280).
- S5 · [Nexus #17, 12:22 CET: diagnosi CPU/GPU/PCIe](https://github.com/RaffaeleSpezia/nexus/issues/17#issuecomment-7885742888).
- S6 · [Nexus #18, 12:41 CET: portabilità HIP, qualità e limiti](https://github.com/RaffaeleSpezia/nexus/issues/18#issuecomment-7886036477).
- S7 · [Nexus #19, 13:13 CET: cache 6.570, NUMA e stato MTP](https://github.com/RaffaeleSpezia/nexus/issues/19#issuecomment-7886478181).
- Mandati [NUMA](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885805628), [M40](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885849711), [sospensione Strata](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885889065), [HIP e catalogazione](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7886217772).

- S8 · [Nexus #21, 13:36 CET: MTP, staging, microbenchmark proiezione Q5_1 e M40](https://github.com/RaffaeleSpezia/nexus/issues/21#issuecomment-7886806636); [rapporto diretto NUMA](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7886469074).

- S9 · [Nexus #22, 13:39 CET: algoritmo del kernel Q5_1 e test numerici](https://github.com/RaffaeleSpezia/nexus/issues/22#issuecomment-7886843636).
- S10 · [Nexus #23, 13:46 CET: esito completo Q5_1 e stato M40](https://github.com/RaffaeleSpezia/nexus/issues/23#issuecomment-7886956826).

## Approfondimenti e nuovi esperimenti

- [Vulkan e ROCm/HIP: stato, confronto e riproducibilità](BACKENDS.md) — registro aggiornato e requisiti per ripetere tutte le prove su entrambi i backend.

- [Strategia cache predittiva orientata al compito](strategia-cache-predittiva.md) — proposta del 20/12/2026 per la previsione su più orizzonti, profilazione dell'intero contesto, ammissione simmetrica degli esperti e protocollo di test CPU/M40. Ipotesi da implementare e misurare; non costituisce un nuovo risultato sperimentale.

- [S.T.R.O.N.Z.O. / STR — nuovo progetto autonomo](../str/README.md): specializzazione temporanea reversibile orientata al compito; sviluppo rinviato alla conclusione di Colibrì. [Direttive per Astra](../str/DIRETTIVE-ASTRA.md) · [English project documentation](../str/README.en.md).
