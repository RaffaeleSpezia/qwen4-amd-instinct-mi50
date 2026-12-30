# Tre interventi sul percorso Vulkan

[Indice](README.md) · [Protocollo](protocollo.md) · [Come verificare](replica.md)

## 1. Due righe per wave64

[Patch Q51](patch/01-wave32.patch) · [CSV](prove/casi.csv) · [Misure complete della serie](prove/suite.json)

Il router sceglie gli esperti. Le proiezioni gate e up costruiscono le attivazioni intermedie, la proiezione down le riporta alla dimensione di uscita. Nel caso provato, 640 attivazioni formano 20 blocchi da 32 elementi. Prima una wave di 64 corsie elaborava una sola riga. La modifica in `c/shaders/chain_moe.comp` assegna due righe differenti alle due metà della wave. Ogni metà usa lo stesso prodotto per blocco e somma i contributi su 32 corsie con `subgroupClusteredAdd`. La GPU continua a eseguire wave64.

Il ramo è specifico per gate/up Q4_K, down Q5_1, dimensioni 2.560 e 640, 10 esperti selezionati, da 1 a 4 posizioni, geometria 16/2/32, quattro wave64 per gruppo di lavoro e attivazioni predisposte in memoria condivisa. La patch contiene le condizioni esatte. Se falliscono, rimane il percorso precedente.

**Prova isolata.** Strato 6, posizione 130, rotte reali, pesi originali e attivazioni deterministiche. Quattro posizioni per dieci richieste ciascuna. Cinque blocchi da otto chiamate, collocazioni alternate, riscaldamento escluso. Le 10.240 componenti FP32 coincidono bit per bit in ciascuna collocazione. Byte trasferiti invariati, 7.372.800 oppure zero.

| Tempo mediano | Controllo | Variante | Riduzione |
|---|---:|---:|---:|
| Solo down, GPU, quattro esperti in RAM | 0,663 ms | 0,413 ms | 37,7% |
| Intera operazione senza profiler, quattro esperti in RAM | 1,754 ms | 1,462 ms | 16,6% |
| Intera operazione senza profiler, tutto in HBM | 1,098 ms | 0,761 ms | 30,7% |

**Modello completo.** La prima coppia di colonne è il confronto Q51. Le altre colonne appartengono a prove distinte, con configurazioni descritte nelle sezioni successive. Tutte le velocità sono token/s visibili.

| Prompt | Q51 controllo | Q51 variante | C01 | C02 | O024 |
|---|---:|---:|---:|---:|---:|
| Magazzino | 15,70 | 16,05 | 7,94 | 9,21 | 16,05 |
| Acqua | 15,04 | 16,92 | 7,36 | 7,92 | 16,33 |
| Python | 15,09 | 15,32 | 6,41 | 7,98 | 15,24 |
| Richiamo | 15,31 | 16,87 | 6,73 | 8,99 | 15,14 |
| Verbale | 13,89 | 14,97 | 6,16 | 7,63 | 15,83 |
| **Mediana** | **15,09** | **16,05** | **6,73** | **7,98** | **15,83** |

Q51 migliora su tutti e cinque i prompt. Mediana +6,4%, aggregata 14,98 → 15,73, decode totale aggregato 14,18 → 14,89. TTFT mediano 6,81 → 6,86 s, primo testo 25,45 → 24,34 s. **Il confronto più pulito è magazzino**, dove i 422 token, ragionamento incluso, coincidono e il guadagno visibile è +2,2%. Sugli altri quattro cambiano le sequenze. Fedeltà 4/5 in entrambi. Nel verbale il controllo dichiara indispensabile il pianista, la variante aggiunge una discussione e referenti assenti. Sui soli quattro casi fedeli l'aggregata passa da 15,21 a 15,91.

## 2. Riuso dei buffer

[Patch recuperata dalla serie Vulkan](patch/02-riuso.patch)

Quando un esperto viene promosso dalla RAM alla HBM, il caricatore deve procurarsi tre allocazioni per gate, up e down. La modifica trasferisce al caricatore le tre allocazioni dell'esperto uscente. Nel ramo di riuso `vk_tier.c` controlla l'assenza di lavoro in volo e, se necessario, la compatibilità delle classi. `coli_vk_xb_expert_take_tensors` stacca i tensori dal vecchio oggetto e li consegna alla coda. `promote_copy` usa `coli_vk_tensor_copy_as` e segnala il completamento. Il ramo di errore libera i tensori. Se le condizioni mancano, rimane la liberazione differita.

**Serie storica del 20 dicembre.** C01 e C02 partono dalla stessa mappa di utilizzo italiana ottenuta su un corpus separato, con 5.650 posti principali, stesso modello, MTP e budget. C02 aggiunge il riuso. La mediana cresce del 18,6%. I contatori comprendono anche il riscaldamento.

| Contatore | C01 | C02 |
|---|---:|---:|
| Accessi serviti dalla HBM in decode | 61,9% | 70,9% |
| Promozioni completate | 2.878 | 12.113 |
| Tentativi saltati per coda piena | 319.030 | 0 |

Su magazzino il testo coincide byte per byte. I 228 intervalli scendono da 28,73 a 24,74 s, le promozioni passano da 1.326 a 2.732 e i passi MTP da 213 a 187. Il risultato include il diverso comportamento della cache e della verifica speculativa. I controlli iniziali passarono, ma manca una revisione uniforme dei testi con la griglia successiva. La revisione del 30 dicembre conferma la provenienza di C02 e la corrispondenza del binario con il manifesto. [Materiale di verifica](../revisione-mi50-rev03/01-patch/c02-riuso/).

## 3. Calcolo anticipato

Nella traccia di riferimento il 95,1% degli strati osservati nei passi a quattro righe usa esperti sia in RAM sia in HBM. Una barriera trattiene anche le righe già disponibili. O021 anticipa gate/up per i residenti mentre si preparano gli altri pesi. Il tempo complessivo è misurato a parete. Per quantificare la sovrapposizione effettiva occorre una traccia GPU delle due attività.

**O021, 24 dicembre.** Strato 6, quattro righe, stessi pesi e rotte. Con 6 richieste su 40 in RAM, la variante è più rapida in 12 coppie su 12. Le mediane passano da 1.798,8 a 1.557,1 µs. La mediana delle differenze appaiate è −244,1 µs (−13,6%). Le due statistiche si calcolano in ordine diverso. Uscite identiche bit per bit in tutte e tre le collocazioni.

| Variante | Misto | Tutto RAM | Tutto HBM |
|---|---:|---:|---:|
| O021 diretta | −13,6% | 0,0% | +3,6% |
| O022 con esclusione dei gruppi vuoti | −13,7% | +0,1% | +4,6% |

Entrambe superano il limite accettato di +2% sul tempo con tutto in HBM. O022 è stata scartata. Per O021 in HBM sei coppie sono più rapide e sei più lente. Serve una replica.

**O024, modello completo.** Partenza Q51 con massimo 32 promozioni per passo. O021 interviene solo nella verifica MTP a quattro righe Q4_K/Q5_1, 15.867 volte. Prefill e passi a due o tre righe invariati. Zero letture fisiche o page-out nelle sei richieste.

| Serie | Mediana | Minimo | Aggregata | Mele, escluso |
|---|---:|---:|---:|---:|
| R1 storico | 15,24 | 14,27 | 14,93 | 13,59 |
| R2 storico | 14,93 | 13,85 | 15,01 | 13,71 |
| O024 | 15,83 | 15,14 | 15,64 | 13,87 |

O024 comprende 870 intervalli visibili a caldo. Solo magazzino mantiene lo stesso testo nei tre lotti. Fedeltà 4/5. La decorrenza “a partire dalla prossima riunione” è assente dalla fonte. Anche i riferimenti aggiungevano dettagli. L'identità dei parametri effettivi va controllata sui log prima di attribuire la differenza alla modifica. **Nessuna adozione.** Recuperati i sorgenti della [prova originale](../revisione-mi50-rev03/01-patch/o021-originale/) e la [patch O024](patch/03-split-misto-o024.patch). La replica del 30 dicembre conferma il limite tutto in HBM. [Nuovi dati](rev03.md).
