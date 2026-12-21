# Confronto delle migliori ricette documentate su cinque prompt

**Decisione operativa: mantenere il servizio Vulkan.** Nella serie con KV FP16 in RAM tramite GTT, HIP porta a termine tutti i turni. La mediana grezza del testo visibile è 10,36 token/s. Il riferimento storico Vulkan è 15,40. Su entrambe le configurazioni la verifica di fedeltà integrale scarta il verbale.

| Cinque prompt, warm-up escluso | Vulkan di servizio | HIP con KV in GTT |
|---|---:|---:|
| Mediana visibile, token/s | 15,40 | 10,36 |
| Minimo visibile, token/s | 13,17 | 9,39 |
| Aggregata visibile, token/s | 14,91 | 10,38 |
| Decode complessivo aggregato, tutti gli intervalli nativi/s | 14,24 | 9,28 |
| TTFT mediano, s | 6,78 | 10,32 |
| Primo testo visibile mediano, s | 26,15 | 43,04 |
| Casi fedeli | 4/5 | 4/5 |
| Aggregata visibile sui quattro casi fedeli comuni, token/s | 15,46 | 10,41 |

| Caso | Vulkan visibili/s | HIP visibili/s | HIP prefill s | HIP TTFT s | HIP primo testo s | HIP decode totale/s | Hit HIP nei forward di decode strumentati |
|---|---:|---:|---:|---:|---:|---:|---:|
| Magazzino | 15,44 | 10,65 | 8,12 | 8,13 | 49,04 | 9,17 | 73,92% |
| Acqua | 16,00 | 11,41 | 10,30 | 10,32 | 45,09 | 10,22 | 83,48% |
| Python | 15,40 | 9,39 | 12,09 | 12,10 | 43,04 | 9,05 | 70,68% |
| Richiamo | 14,76 | 10,36 | 15,24 | 15,26 | 34,79 | 8,77 | 73,45% |
| Verbale | 13,17 | 10,13 | 8,94 | 8,95 | 26,43 | 8,65 | 78,51% |

Un processo per backend, warm-up mele escluso e cinque richieste identiche in ordine. Il controllo Vulkan è la serie già archiviata, misurata in un altro momento. La serie HIP è iniziata 2026-12-21T11:40:31.099386+01:00 e si è chiusa 2026-12-21T11:48:47.187532+01:00. Modello Flash-Next UD-Q4_K_XL alla revisione f5d175de2cf7f720d45d6064019a81fcf056e986, testa MTP Q8_0 originale, tre draft a profondità adattiva e vocabolario intero; contesto 262.144 e KV FP16 in RAM. Un’unica MI50, M40 inattiva. Stessi shard e tokenizer documentati, stesso profilo italiano, temperatura 1, top-p 0,95, top-k 20, seed 42 e high effort. Le sequenze sono libere fino allo stop naturale. La lunghezza delle risposte può differire. Il calcolo verifica che i pezzi del tokenizer ricostruiscano byte per byte il testo ricevuto. TTFT comprende il primo delta di ragionamento; il tempo al primo testo visibile è misurato separatamente.

### Memoria e trasferimenti

HIP ha 7.359 posti principali, 7.311 occupati e 48 riservati allo scambio. Vulkan dispone di 7.671 posti. La fixture storica a pari residenza (6.788 esperti identici e 21.269.708.800 byte per backend, verbale singolo) riportava HIP 7,69 e Vulkan 6,88, con fedeltà insufficiente per entrambi. Misura una ricetta e un protocollo diversi. Non rappresenta l’A/B causale tra le due ricette in tabella.

HIP ha contato 511.880.806.400 byte logici copiati dallo staging dei kernel nei forward di decode strumentati sui cinque casi. Di questi, 208.384.614.400 ricadono fra i marcatori di testo visibile e fine turno, con confini per batch MTP. Le promozioni successive al warm-up hanno richiesto 55.627.776.000 byte in ciascuna direzione. A fine strumento risultavano 18.610 scambi completati, 16 in volo. Le letture dirette della down e della KV non sono incluse nel payload copiato. L’hit HIP calcolato sulle route dei cinque casi strumentati è 76,24%. Nel contatore cumulativo nativo di fine serie, che comprende anche la storia del riscaldamento, i runner riportano 72,7% per HIP e 81,4% per Vulkan. I due contatori nativi possono coprire percorsi diversi.

La KV e gli indici HIP occupano 9.160.366.592 byte di dati su 52 allocazioni GTT di sistema. Insieme al pool esperti la GTT tocca 59,12 GiB; il picco HBM è 31,04 GiB e il minimo RAM disponibile è 63,36 GiB. Nel riferimento Vulkan i picchi driver sono 30,69 GiB HBM e 81,11 GiB GTT e il minimo RAM disponibile è 60,67 GiB. In HIP ogni risposta riporta zero byte fisici letti. Zero swap del gruppo, nuovi page-out e OOM; sette pagine lette dalla swap a livello host durante il ciclo completo, senza attribuzione al processo. Unità protette attive ai campioni. I costi GPU per singolo dispatch sui tre tipi di peso sono in ../fixture/costs.json.

### Fedeltà e riproduzione

Magazzino restituisce 278 con secondo calcolo; acqua 30 litri con controllo del totale; la funzione Python passa sei chiamate, richiamo restituisce Mara/Ginestra. Il verbale HIP aggiunge una migliore preparazione e il corretto accompagnamento alla motivazione data. Il verbale Vulkan afferma un cambio di sede e una garanzia di qualità assenti dalla fonte. Per entrambi il tempo alla risposta corretta sul verbale rimane indeterminato. L'aggregata delle cinque velocità comprende anche il controesempio ed è una misura grezza.

Gli hash degli oggetti e del runner sono in ../clean-gtt-result.json. I comandi per ricostruirli sono in ../RIPRODUCI.md. Per ogni caso la cartella conserva richiesta, risposta completa, stream, tempi, log nativo e controllo della fedeltà. I risultati numerici e la telemetria di questa serie sono in score.json, casi.csv e kv-gtt.json.

Il [profilo misurato su una risposta separata](../PORT-PROF-01/PROFILO.md) quantifica il costo dei kernel e documenta l’overhead del tracciamento.
