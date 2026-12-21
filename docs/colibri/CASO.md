# Colibrì su hardware di recupero · Come abbiamo scelto le modifiche

[Metodo generale](../agent-optimization/LEGGIMI.md) · [English](CASE.md) · [Inventario](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/HARDWARE-IT-EN.md) · [Rapporti originali](RAPPORTI-ASTRA.md)

**Raffaele Spezia · 19–21 dicembre 2026** · Prove sul server con Astra (Codex), sintesi con ChatGPT. Studio indipendente su [Colibrì](https://github.com/JustVugg/colibri/tree/3f367b9bd0b426db1856948c0df94219e1b1a0b7).

**La decisione più istruttiva è stata scartare una modifica che copiava meno dati.** Su HIP le copie esplicite sono scese da 511,88 a 467,75 GB. Tutte e cinque le risposte hanno impiegato più tempo a parità di token generati. Il contatore ignorava le letture dirette dalla RAM. Una misura locale aveva suggerito una strada. La prova completa ha deciso se seguirla.

La mediana storica è passata da **5,95 a 16,05 token visibili/s** in più serie. Il confronto finale isolato è **15,09 → 16,05 (+6,4%)**. Il minimo è 14,97. La fedeltà alla fonte resta 4/5. Il metodo ha aiutato a scegliere e scartare interventi. Una sola macchina e una singola coppia di serie finali lasciano aperta la replica indipendente.

## 1 · Che cosa abbiamo misurato

[Qwen3.8-Flash-Next](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF/tree/f5d175de2cf7f720d45d6064019a81fcf056e986) · UD-Q4_K_XL · 4 shard · MTP Q8_0 · KV FP16 in RAM · 262.144 posizioni configurate. Il test non riempie la finestra. I risultati Qwen4 su llama.cpp appartengono a un altro studio. Le modifiche qui riguardano il motore e gli shader applicativi. I driver del banco erano RADV 26.3.2 e ROCm 6.3.3 isolato.

Dividiamo gli intervalli tra token nativi visibili per il tempo fra primo e ultimo testo. Per l’aggregata sommiamo intervalli e tempi prima di dividere. Il primo token può essere ragionamento. Sul magazzino il contatore a metà generazione indicava 8,49 mentre il testo completo segnava 6,01. Per questo separiamo TTFT, primo testo, decode totale e velocità visibile. [Prime misure](RAPPORTI-ASTRA.md#r04)

## 2 · Il banco e il percorso dei dati

- Supermicro X9DRi-LN4+/X9DR3-LN4+ rev. 1.20A, denominazione condivisa del firmware. BIOS 3.2 del 4 marzo 2015. Due [Xeon E5-2620 v2](https://www.intel.com/content/www/us/en/products/sku/75789/intel-xeon-processor-e52620-v2-15m-cache-2-10-ghz/specifications.html) del terzo trimestre 2013, 2,10 GHz, 12 core e 24 thread totali, AVX e F16C, senza AVX2 e FMA.
- DDR3 ECC Registered 2Rx4 di recupero, Samsung e Micron. 20 × 8 GiB da 1333 MT/s e 1 × 16 GiB da 1600, **tutti a 1066 MT/s**. 176 GiB installati, 168,85 visibili. Canali in GiB per socket 24/24/24/24 e 24/24/32/0. [Codici e slot](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/HARDWARE-IT-EN.md)
- MI50 gfx906, 32 GiB HBM2 sul nodo 0. Il tratto GPU negozia PCIe 4.0 ×16. Sul percorso verso la RAM il tratto 3.0 ×16 limita il massimo teorico a 14,67 GiB/s per direzione prima delle altre perdite. M40 esclusa dal profilo finale.

| Mediane storiche | Locale | Remota |
|---|---:|---:|
| Copia RAM, un core (MiB/s) | 1867 | 1256 |
| Letture dipendenti (ns) | 154 | 257 |
| HIP, RAM registrata → HBM, 64 MiB (GiB/s) | 12,75 | 9,08 |

HIP ha verificato la posizione delle pagine. In Vulkan i buffer standard hanno dato 12,16 e 12,17 GiB/s sotto due vincoli NUMA, con residenza ignota. Rimangono da misurare la banda delle letture shader e quella inversa HBM → RAM. Sul modello, affinità standard, locale e alternata hanno reso 10,46 / 10,29 / 10,45. Conservata la prima. Per arrivare a 20 da 16,05 occorre scendere da 62,3 a 50 ms/token. Per verificare l’ipotesi di una CPU e RAM recenti occorre spostare la stessa MI50, bloccare software e carico e misurare di nuovo trasferimenti e risposta. [NUMA](RAPPORTI-ASTRA.md#r10)

### Riuso e costi indicativi

Il riuso ha permesso di sperimentare con componenti già disponibili. Prezzi richiesti rilevati il 21 dicembre 2026 su pagine indicizzate, anche storiche, con disponibilità e condizioni variabili. Sono esempi per categoria. La spesa effettiva, i consumi e le emissioni evitate restano ignoti.

| Esempio | Prezzo richiesto |
|---|---:|
| [Xeon E5-2620 v2](https://www.ellebizeta.com/de/processori-per-server/4033-cpu-intel-xeon-e5-2620v2-sr1an-21-ghz-6-core-15-mb-cache-processore.html) × 2 | 2 × €20 |
| [8 GiB PC3-10600R Dataram](https://ram-co-shop.de/8-GB-DDR3-RAM-240-pin-Registered-ECC-2Rx4-PC3-10600R-Dataram-64316) | €5.39 |
| [16 GiB Samsung PC3-12800R](https://www.green-memory.it/Samsung-16GB-RAM-Modul-DDR3-1600-MHz-PC3-12800R-RDIMM-ECC-refurbished/GM100021) | €34.90 |
| [X9DRi-LN4F+ + 2 × E5-2650L v2 + 64 GB](https://www.kleinanzeigen.de/s-multimedia-elektronik/niedersachsen/intel-xeon-e5-1620/k0c161l2428) | €250 |
| [MI50 32 GB](https://www.kleinanzeigen.de/s-anzeige/amd-radeon-instinct-mi50-32gb-pcie-4-0/3548419993-225-6901) | €525 |

La scheda è proposta in un kit con CPU diverse e RAM inclusa. Non sommare le righe. Mancano chassis, raffreddamento, alimentazione e dischi. La GPU può dominare il costo di una replica.

## 3 · Diario delle decisioni

Le righe seguono le famiglie di prove. Ogni freccia vale per il proprio confronto. [Registro C00–C14](README.md) · [Dati storici](EXPERIMENTS.csv) · [Diagnosi dei backend](BACKENDS.md)

| Prova | Intervento e conseguenza |
|---|---|
| [C00–01](RAPPORTI-ASTRA.md#r02) | Corretto il doppio conteggio della KV già in RAM. Su 21 GiB richiesti, 16,01 → 19,66 disponibili. Sui cinque prompt una mappa iniziale ricavata da un corpus italiano separato porta la mediana da 5,95 a 6,73 senza cambiare il router. |
| [C02](RAPPORTI-ASTRA.md#r06) | Coda piena. Riutilizzare i tre buffer compatibili dopo l’ultimo uso GPU e rendere visibile il nuovo esperto a copia finita porta gli scarti da 319.030 a zero e le promozioni da 2.878 a 12.113, riscaldamento incluso. Mediana 7,98. |
| [C03–06](RAPPORTI-ASTRA.md#r08) | Gate/up e down assorbivano 54,9% e 23,4% del tempo GPU profilato. Geometria 16/2/32 → 9,88. Portando i posti HBM da 5.650 a 6.570 → 10,46. NUMA senza vantaggio stabile. |
| [C07–09](RAPPORTI-ASTRA.md#r12) | Contro 10,46, riuso gate/up fra righe speculative 10,28, copia su richiesta 10,56 e prima down Q5_1 in memoria condivisa 10,26. Nessuna promozione automatica, anche se il primo microtest Q5_1 in HBM scende da 596 a 392 µs. |
| [C10–14](RAPPORTI-ASTRA.md#r17) | Indici QSA in RAM, budget esperti 24 → 26 GiB, 11,67 → 12,20. Profondità MTP adattiva → 12,58. Recupero di memoria prefill senza effetto isolato dimostrato. Serie distinta 12,09 con minimo 11,66. Variante di pubblicazione degli scambi scartata dopo un solo caso 5,84 → 5,98. |
| [Vulkan](RAPPORTI-ASTRA.md#r29) | Copiare gate/up e leggere down dalla RAM nei 43 layer Q5_1. Nei cinque Q8_0 copiare anche down. Con probabilità MTP 14,23 → 14,72. Ordine dei blocchi down e 7.671 posti → riferimento storico 15,40. Cache gate/up aggiuntiva da 604,7 MiB → 14,69, scartata. |
| [Prefill](RAPPORTI-ASTRA.md#r33) | Cambiare il carico dell’esperto 242 alterava gli arrotondamenti del 136 a ingresso fisso. Stabilizzare la scelta del kernel riduce la dipendenza dalla mappa ma porta la mediana a 13,98. Conservata come diagnosi. |

### Prevedere gli esperti ha pagato?

[Prima serie](RAPPORTI-ASTRA.md#r15) con Tesla M40 spenta, soli punteggi e precaricamento, 10,13 / 9,87 / 9,83. Utilizzate 243 copie su 430. [Seconda serie](RAPPORTI-ASTRA.md#r19) con 7.722 posti, 11,95 / 12,97 / 12,45 e 12,16 proteggendo le copie. Il braccio più veloce non trasferiva in base alla previsione.

Dopo replay e calibrazione, [controllo, classifica CPU, previsione e vecchia politica M40](RAPPORTI-ASTRA.md#r45) hanno dato 14,06 / 14,18 / 14,03 / 14,31. Per la vecchia politica, 192 esperti espulsi su 434 osservabili sono serviti di nuovo dalla RAM entro 32 frame. Sui due casi inediti l’aggregata scende da 14,56 a 14,41. M40 esclusa. Una decisione futura deve stimare il costo di espellere un esperto oltre al beneficio di caricarne un altro.

### Porting HIP e controlli numerici

1. [Correttezza](RAPPORTI-ASTRA.md#r22). Le attivazioni a 8 bit e la conversione del router in INT8 complicavano il confronto. Provati percorsi FP32, pool GTT compatto e residenza pareggiata. Su 15+1 posizioni, 768/768 insiemi di esperti coincidenti con errore L2 relativo sui logit di decode 0,1693%. La proiezione indicizzata float ha sbloccato la testa MTP originale.
2. [QSA](RAPPORTI-ASTRA.md#r72). 64 thread per 16 chiavi conservando l’ordine delle somme. Su una richiesta profilata il costo scende da 61,95 a 1,20 ms/intervallo e la velocità sale da 4,74 a 6,21 con 3.899 token identici. Il profiler altera i tempi.
3. [Memoria](RAPPORTI-ASTRA.md#r74). Portati mappa, riuso, copie per formato, griglia e ordine down. Le protezioni fermano il pool duplicato e due serie incomplete per pressione sulla memoria. Scambio compatto HBM/RAM e 48 allocazioni KV/indici in GTT superano i controlli a token imposti. Le serie interrotte restano escluse.
4. [Cinque prompt](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip/PORT-SUITE-03/CONFRONTO.md). HIP con 7.311 residenti contro Vulkan storico con 7.671 posti. Mediana 10,36 contro 15,40, minimo 9,39 contro 13,17, TTFT 10,32 contro 6,78 s. Fedeltà 4/5 in entrambi. Nel profilo HIP separato lo staging pesa 34,3%. [Prove scartate](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/REPORT-v0.2.md) includono down Q8_0 diretta (10,36 → 9,76) e Vulkan FETCH8 (operatore 1,720 → 1,742 ms).

## 4 · La modifica adottata

Q51-WAVE32 assegna una riga di uscita a ciascuna metà di una wave64. Nel test isolato con quattro esperti in RAM, down scende da 0,663 a 0,413 ms e l’operatore da 1,754 a 1,462 ms. Tutte le 10.240 uscite FP32 coincidono bit per bit. Sul modello intero abbiamo cambiato soltanto lo shader fra A e B, con processi nuovi, mappa iniziale, seed e campionamento uguali, un riscaldamento escluso e arresto naturale.

| Caso | A tok/s | B tok/s | TTFT A (s) | TTFT B (s) | Fedeli entrambi |
|---|---:|---:|---:|---:|---|
| it-magazzino | 15,70 | 16,05 | 6,71 | 6,57 | sì |
| val-acqua | 15,04 | 16,92 | 6,70 | 7,00 | sì |
| val-python | 15,09 | 15,32 | 6,95 | 6,86 | sì |
| val-richiamo | 15,31 | 16,87 | 9,44 | 9,30 | sì |
| val-verbale | 13,89 | 14,97 | 6,81 | 6,46 | no |
| **Mediana** | **15,09** | **16,05** | **6,81** | **6,86** | **4/5** |

Solo magazzino mantiene tutti i 422 token identici (+2,2%). Aggregata visibile 14,98 → 15,73, sui quattro casi fedeli 15,21 → 15,91. Decode totale aggregato 14,18 → 14,89. Superate sei chiamate Python. Nel verbale A inventa la necessità del pianista, B una discussione precedente e riferimenti alla segreteria o al direttore. Il profilo è stato attivato. Per verbali fedeli serve ancora una verifica umana.

[CSV](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/casi.csv) · [JSON](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/suite.json) · [Patch, replay, log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/README.md) · [Smoke test](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/smoke/flash-wave32)

## 5 · Riprodurre e verificare

Per ricontare senza GPU, estrai suite-base.tar.gz e suite-wave.tar.gz in due cartelle vuote. Dalla cartella della prova esegui i comandi sotto con i percorsi degli archivi estratti e del tokenizer originale. Per rifare l’inferenza consulta la [build](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/c5935976fd02b3a60c0ff1c19078f26dbc916636/docs/colibri/reproduction/astra/ricette/build-vulkan.sh) e la procedura di replay sopra. Servono pesi locali, configurazione dei percorsi e monitoraggio del banco. Non è stato collaudato il ripristino da zero su una seconda macchina.

```bash
git clone --branch colibri/repro-v0.3 https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50.git mi50-replay
cd mi50-replay
git checkout --detach c5935976fd02b3a60c0ff1c19078f26dbc916636
cd docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32
python3 verifica.py base "$BASE_ARCHIVE_DIR" "$TOKENIZER"
python3 verifica.py wave "$WAVE_ARCHIVE_DIR" "$TOKENIZER"
```

[Collaudo operativo](MANUALE-OPERATIVO.md) con servizio pronto, 47 rondelle corrette, primo token 20,30 s, primo testo 27,49 s. Arresto ordinato e rilascio GPU alle 14:26 CET. Sul banco installato e libero, dopo arresto, `mi50-profili flash start --shader tile-down` ripristina il controllo per un avvio.

**E i 20,40 token/s?** Il [fork su 16 GB](https://github.com/atretador/gfx906-16gb-expert-pool/blob/gfx906-expert-pool/README.md) riporta un singolo decode a caldo di 700 token con 80 slot per tensore, AtomicChat 3,84 bpw IQ4_XS, 128K, KV Q8_0 e MTP spenta. RAM del sistema esterno non verificata. Per confrontare i motori proponiamo stessi shard Q4, cache, contesto, MTP spenta e stessi prompt sul medesimo host, verificando prima la compatibilità. Misurare separatamente il vantaggio della MTP e della maggiore capienza. Prova ancora da eseguire.
