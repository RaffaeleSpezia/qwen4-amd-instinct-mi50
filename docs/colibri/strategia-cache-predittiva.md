# Colibrì — Profilo dinamico degli esperti orientato al compito

**Proposta sperimentale v0.1 · 20 dicembre 2026**  
Ideazione Raffaele Spezia; elaborazione tecnica ChatGPT; implementazione e verifica previste con Astra sul laboratorio MI50. Status: **progetto da implementare e misurare**, non risultato acquisito. Nessuna modifica al router, ai pesi o alla quantizzazione.

🇬🇧 [Traduzione inglese integrale](../str/TECHNICAL-SPEC.en.md). Questa proposta storica ha dato origine al progetto autonomo [S.T.R.O.N.Z.O.](../str/README.md); per la pianificazione attuale, prevalgono le [direttive STR](../str/DIRETTIVE-ASTRA.md) con avvio dopo la conclusione delle ottimizzazioni Colibrì e conferma del proprietario.

## 1. Obiettivo: un modello ad hoc per ciascun compito, senza cambiare il modello

Un modello MoE mantiene tutti i suoi esperti, ma il motore deve decidere quali pesi far risiedere nella HBM della GPU. L'idea è costruire, prima e durante ogni richiesta, una **configurazione di residenza specifica per il compito**. È una specializzazione della cache e della preparazione dell'inferenza, non addestramento o potatura del modello. Tutti gli esperti restano accessibili dalla RAM host e il router esatto mantiene l'ultima parola.

Separare due funzioni:
- **Pianificazione di compito:** quali esperti avranno maggiore utilità lungo una fase del lavoro?
- **Prefetch tattico:** quali esperti non residenti conviene realmente trasferire, prima del loro uso?

Il pianificatore non produce risposte per conto del modello, non altera le scelte del router e non decodifica l'intera risposta in anticipo. Il fine è aumentare il throughput end-to-end diminuendo traffico, attese e rimpiazzi inutili.

## 2. Evidenza sperimentale e limite della versione precedente

Dai rapporti di laboratorio del 20/12 (misure riportate dall'agente, non replicate indipendentemente):

| Configurazione, suite di cinque prompt | Mediana token/s visibili | Minimo |
|---|---:|---:|
| M40 inattiva | 10,13 | 9,68 |
| M40 predizioni senza copie | 9,87 | 9,60 |
| M40 predizioni con prefetch | 9,83 | 9,32 |

Su sette prompt, 430 copie completate, 243 esperti usati almeno una volta, 187 senza uso osservato (582 MB trasferiti). In 406/430 espulsioni l'esperto rimosso è stato richiesto nuovamente dalla RAM; 92 esperti precedentemente prefetched erano stati rimossi e poi richiesti entro otto cicli di verifica MTP. L'anticipo mediano dei prefetched usati era 346 ms. Non sappiamo ancora quante penalità sarebbero state evitate senza le singole copie: serve replay controfattuale. La configurazione M40 non è stata adottata.

La versione riferita dal laboratorio:
- `Counts.add`: statistiche per chiave (layer, expert), 48 × 512 esperti, conteggi cumulativi e medie a decadimento (emivite 8/32/64/512 righe).
- `Counts.plan`: usa statistiche, due vettori nascosti da 2.560 elementi e posizione, media due uscite della rete; maschera i residenti, ordina 192 candidati. Invio ogni 16 token confermati; piani scartati dopo 32 token.
- `pm_poll`: fino a 32 copie per piano, due per posizione, subordinatamente alla coda. Temporaneamente innalza la frequenza del candidato a max(frequenza osservata, round(score × 1280)).
- `pick_victim`: usa la politica ordinaria della cache senza una stima futura della vittima sulla stessa scala; protegge gli esperti in uso/trasferimento e recenti.
- La M40 calcola e sincronizza il ranking lato CUDA; comunicazione non bloccante lato motore. I pesi transitano RAM→MI50, non M40→MI50.
- Orizzonte di addestramento esatto delle uscite da verificare nel codice; questi dettagli sono riportati da una copia in sola lettura della sessione e vanno verificati sul commit reale.

Il difetto ipotizzato è l'asimmetria tra l'ammissione del candidato e la valutazione della vittima, non l'assenza di medie mobili. Un buon candidato può sostituire un residente ancora migliore; un prefetch corretto può dunque peggiorare le prestazioni.

## 3. Architettura proposta: previsione gerarchica e contesto

| Orizzonte candidato | Obiettivo | Segnali possibili |
|---|---|---|
| 1–8 token confermati | Urgenza di un singolo esperto | Stato nascosto recente, ultimo routing, sequenze di layer |
| 8–32 | Gruppi probabili a breve | Medie recenti e cambiamento di fase |
| 32–128 | Ranking adattivo | Frequenze recenti, distribuzioni per layer, contesto e fase |
| 128–512 (o più) | Profilo di residenza della fase | Rappresentazione del compito, storia, trend di routing |
| Intera richiesta/conversazione | Prior iniziale e adattamento di lungo periodo | Profilo generale, testo/input o rappresentazioni compresse, routing osservato nel prefill |

Gli orizzonti sono parametri sperimentali, non capacità dimostrate. Contare token confermati e righe/cicli MTP separatamente. Un contesto configurato di 262.144 posizioni non implica che si possa anticipare con precisione altrettanti token.

A lungo termine si stima la distribuzione supportata dai dati, non l'identità di ogni futuro esperto. Per compiti misti (ad es. descrizione tecnica, ragionamento matematico, generazione di codice e verifica), prevedere possibili transizioni di fase senza assumere che gli esperti abbiano etichette semantiche univoche.

### Flusso

1. **Prior globale:** profilo COLI_USAGE e statistiche storiche, con fallback sicuro.
2. **All'arrivo del prompt:** classificatore leggero del compito, su rappresentazione compressa della richiesta e/o contesto già disponibile. Evitare una seconda elaborazione completa del contesto se il costo annulla il beneficio.
3. **Durante il prefill:** aggiornare il profilo con i routing reali appena osservati. Lavorare per blocchi e senza ritardare il primo token; confrontare profilo prefill e successiva distribuzione decode (non assumere che coincidano).
4. **Decode:** aggiornare stime a più scale con i soli eventi confermati; ricalcolare a cadenza adattiva o al cambio significativo del compito.
5. **Fine del compito:** aggiornare le statistiche aggregate solo secondo la politica di persistenza scelta; separare dati di calibrazione e test. Non registrare prompt sensibili nel repository.

Il predittore può usare uno stato incrementale del contesto (summary/embedding o vettori già disponibili) senza ricevere l'intera KV o i pesi. L'accesso a tutti i token è un'opzione da confrontare, non un requisito. Se si addestra una rete per la previsione di profili, gli obiettivi sono conteggi o probabilità di uso dei prossimi H token, separati per layer/esperto e orizzonte; le etichette future servono soltanto durante l'addestramento/replay offline. In esercizio nessuna informazione futura deve filtrare al predittore.


### Macchina a stati: specialista temporaneo e tuttologo reversibile

La formulazione di Raffaele: «un esperto ad hoc che torna all'occorrenza ad essere un tuttologo che pensa piano e può ridiventare esperto veloce».

- **Generalista:** profilo di residenza globale e adattamento ordinario. È lo stato iniziale o di fallback in caso di incertezza, carico eterogeneo, cambio inatteso di argomento o predizione non disponibile. Il modello non perde capacità; costi di accesso host possono essere maggiori ma vanno misurati.
- **Preparazione:** il pianificatore propone un nuovo profilo specifico per il compito/fase, con confidence e costo stimato di transizione. Aggiornare solo gli esperti per i quali il guadagno previsto lungo la nuova fase giustifica il costo; trasferimenti opportunistici e non bloccanti.
- **Specialista:** profilo stabile a elevata pertinenza al compito, sempre con routing esatto e fallback RAM. Non è un modello distinto né un sottoinsieme irrevocabile di esperti; la specializzazione riguarda solo la residenza.
- **Transizione:** se il routing osservato diverge persistentemente dal profilo, ridurre l'aggressività, conservare le competenze ancora utili, passare al generalista logico o direttamente al profilo successivo. Non svuotare né riempire da zero tutta la cache. Isteresi, cooldown, budget dei byte e scadenza del piano impediscono oscillazioni.

Esperimento dedicato: sequenza di richieste omogenee A→A e miste A→B→A (ad esempio meccanica, codice, analisi testuale), più un prompt con cambi di fase interni e casi imprevisti. Confrontare cache generalista fissa, pianificazione adattiva e ritorno al generalista; misurare hit rate e throughput in regime stabile, byte e tempo per transizione, tempo di recupero all'obiettivo di hit rate, TTFT e throughput dell'intero compito. Nessuna promessa di specializzazioni semantiche degli esperti o di accelerazione prima delle prove.

## 4. Dal pronostico alla decisione: costo netto

Tenere **separate** le frequenze realmente misurate e le stime della rete, senza boost arbitrario della frequenza storica. Calibrare candidati mancanti e residenti sulla stessa metrica e orizzonte.

Per un candidato c e un residente v fattibile da espellere, calcolare:

```
vantaggio(c, v, H) =
    costo_atteso_miss_evitati(c, H)
  - costo_atteso_miss_indotti(v, H)
  - costo_incrementale_non_sovrapposto_del_prefetch(c)
  - costo_incrementale_della_decisione

ammetti solo se vantaggio > margine_robusto
```

Per ogni esperto stimare non solo accessi attesi ma miss marginali sotto la politica di cache, byte e tempo sul percorso critico; non contare due volte costi già inclusi, distinguere copia asincrona sovrapposta e attesa effettiva. Dimensioni degli esperti, compatibilità dei buffer, residenza per layer e memoria liberabile sono vincoli reali. Con più vittime sommare il costo effettivo delle espulsioni; usare una soglia di isteresi per evitare oscillazioni. La classifica è una guida alla residenza, non un ordine inderogabile di copie.

- Proteggere gli esperti in uso/in volo e quelli con riuso imminente; valutare una quota elastica per prefetch temporaneo con scadenza, non una sottrazione fissa arbitraria di HBM.
- Non promuovere esperti improbabili o duplicati; limitare byte/coperture per finestra, coda e banda disponibile, ridurre aggressività in presenza di congestione.
- La previsione non deve bloccare il motore; se arriva in ritardo, è incerta o non conveniente, nessuna copia.
- Nessun accesso futuro privilegiato, nessun bypass del routing esatto. Evizione soltanto quando il backend conferma che buffer/eventi sono sicuri.

## 5. Piano di implementazione e test

Ogni variante ha commit/diff isolato, feature flag disattivata per default, rollback immediato. Prima verificare il codice effettivo, conservare il riferimento funzionante. Nessuna modifica globale ai driver o ai pesi. Non interrompere prove in corso.

### P0 — Replay causale e limite di miglioramento
Registrare tracce dei routing confermati e delle richieste effettive del motore (incluse righe MTP e scarti, distinguendole). Timestamp/posizione, IDs, score, residenza, miss, copie, byte, durata, vittime e riuso. Riprodurre stato cache, capacità effettiva, code e protezioni. Un oracolo offline con visibilità dei futuri accessi serve solamente come limite ideale dei miss: non è una strategia implementabile né una stima diretta di tok/s.

### P1 — Classifica multiscala senza rete
Baseline M40 off vs frequenze cumulative / EMA / combinazione adattiva su CPU. Comparare la stessa politica di ammissione; prefill come warm start; misurare overhead reale. Una regola economica può battere oppure meno la rete: è un confronto, non una conclusione.

### P2 — Ammissione simmetrica
Aggiungere al predittore esistente valutazione futura anche delle vittime, confronto di vantaggio e isteresi. Separare protezione temporanea già sviluppata, gate di ammissione e budget copie, con ablation. Misurare il comportamento con gli stessi piani e la stessa capacità.

### P3 — Predittore del compito a orizzonte lungo
Prima testare semplici prior per compito e profilo dal prefill; poi confronto rete multiorizzonte, contesto incrementale e feature nascoste. Addestrare/calibrare su trace separate dal test, con prompt inediti e conversazioni lunghe con cambio di obiettivo. Testare orizzonti 8/32/128/512 token confermati e un profilo globale; valutare errore di ranking, calibrazione, hit/miss netti e velocità. Il periodo di pianificazione deve essere un parametro; non predire oltre la finestra nella quale le previsioni sono informative.

### P4 — Verifica end-to-end sul laboratorio
Confronto A/B/C e ablation alla stessa revisione, stesso GGUF/MTP/contesto 262.144, KV FP16 in RAM, stessa configurazione NUMA, capienza HBM e politica iniziale, sampler e warm-up documentati; ripetere su prompt noti, inediti, multi-fase e contesto lungo. Baseline recente riportata dalla sessione: 26 GiB, 12,20 tok/s mediana con MTP standard; 12,58 con diversa regolazione MTP (minimo 11,41; 5 prompt). Non sommare effetti e non usare la baseline 10,13 se si cambia contemporaneamente MTP o capienza. Ricalibrare il controllo contestuale a ogni serie.

Confronti:
A. M40 off, configurazione migliore attuale.  
B. Classifica CPU economica, senza rete.  
C. M40 solo predizione, nessuna copia.  
D. M40 + prefetch attuale.  
E. M40 + ammissione simmetrica.  
F. E + profilo del compito/prefill + orizzonte lungo (con e senza singole componenti).  

Metriche:
- token/s visibili mediana/minimo/aggregati, p50/p95 latenza, TTFT/prefill e tempo totale alla risposta corretta;
- distribuzione HBM, miss netti evitati rispetto al controllo causale, ri-miss vittime a più orizzonti, copie scartate, byte host→GPU per token, coda, tempo GPU/CPU/M40, sincronizzazioni e contesa;
- qualità/routing invariato a parità di token, verifiche numeriche, prompt di controllo fedeltà/codice/logica; eventuali cambiamenti di testo o allucinazioni riportati;
- memoria/VRAM, swap/file I/O e stabilità. Nessuna regressione silenziosa della qualità, nessuna modifica al contesto.

Criterio di adozione: un guadagno end-to-end ripetibile, non soltanto un maggior numero di predizioni corrette. Se CPU e rete danno lo stesso beneficio, favorire la soluzione meno costosa e lasciare libera la M40. Pubblicazione upstream separata e subordinata alla decisione del proprietario.

## 6. Stato e riferimenti

- [Registro complessivo del laboratorio](README.md).
- Rapporti sperimentali del 20/12/2026 e dettagli del predittore: fonte interna del laboratorio (non raw logs pubblici).
- Il replay causale del 20 dicembre confronta sei politiche sui cinque prompt di riferimento e su due inediti. Il beneficio sulla velocità della risposta e il predittore contestuale lungo restano da verificare. [Risultati e limiti del replay](ricette/replay_m40/RISULTATI.md) · [Dati per prompt e hash delle catture](EVIDENZE-M40-REPLAY-AMMISSIONE.json)

### M40-CALIBRAZIONE-INDIPENDENTE · 20 dicembre, 23:41 CET

Con una MI50 al prefill stabile e la M40 in sola previsione sono state acquisite 108 finestre complete sui successivi 128 token confermati. Le 9 finestre della biblioteca, le 80 del CSV e le 19 della fermata appartengono a tre richieste separate dai cinque test e dai due inediti. Le finestre dello stesso turno si sovrappongono. Le bande usano il minimo e il massimo delle medie per prompt nei bin con dati sufficienti. Rimangono utilizzabili 16 bin su 19 per la classifica CPU e 17 per la rete. Questo è un intervallo empirico sui tre testi.

Il confronto CPU con i 140 piani della Tesla ricostruisce tutti i 192 candidati registrati per ciascun piano, con scarto massimo degli score di 8,95 × 10⁻⁸. Il motore ha adottato 138 messaggi durante le quattro richieste, riscaldamento incluso. Le promozioni preventive sono zero. La rete impiega 12,36 ms mediani per piano sul worker asincrono. La ricostruzione delle mappe sulla CPU impiega 5,06 ms mediani offline. Il loro contributo alle attese del decode richiede la prova comparabile sul modello.

| Calibrazione a caldo | Token nativi/s visibili | Prefill, s |
|---|---:|---:|
| Biblioteca | 14,31 | 5,59 |
| CSV | 12,68 | 5,62 |
| Fermata | 14,09 | 6,75 |

La mediana è 14,09, il minimo 12,68, l’aggregata 13,19. Manca il braccio senza M40 sui medesimi tre prompt, quindi queste velocità descrivono solo la raccolta. La configurazione conserva i GGUF, il contesto 262.144, KV FP16 in RAM, MTP a profondità adattiva e 7.671 posti HBM. Nessuna lettura fisica del motore durante le richieste, zero incremento delle letture fisiche del worker nelle finestre campionate, zero swap del banco e nessun nuovo OOM o page-out. Gli undici servizi sono rimasti attivi nei 981 campioni.

La risposta sulla biblioteca distingue correttamente prestito e prenotazione. Riproducendo il CSV con pandas 2.3.3, la riga bianca viene saltata: la media dopo la sostituzione dei mancanti è 6,0, mentre il modello dichiara 4,5. L’avviso autobus precisa un marciapiede e un cartello che la fonte non specifica. Le risposte integrali sono conservate nel banco. [Tracce, bande, misure e hash](EVIDENZE-M40-CALIBRAZIONE.json) · [Controesempi verificati](EVIDENZE-M40-CALIBRAZIONE-QUALITA.json)

### M40-REPLAY-BANDE-INDIPENDENTI · Sette prompt di verifica

Le bande dei tre prompt di calibrazione sono state congelate prima del replay. Il limite comune è di due copie per piano. La domanda di ogni frame, compresi i tentativi MTP successivamente scartati, è identica per tutte le politiche. L’ammissione simmetrica addebita al primo scambio anche il costo stimato di produrre il piano. I conteggi sul riuso delle vittime comprendono soltanto i casi per cui si osserva tutta la finestra.

| Cinque prompt, ritardo di pubblicazione p50 | Copie preventive | Miss netti evitati | Vittime con nuovo miss entro 32 frame | Promozioni, MiB/token | Domanda logica alla RAM, MiB/token |
|---|---:|---:|---:|---:|---:|
| Controllo, promozioni ordinarie | 0 | 0 | — | 30,63 | 270,68 |
| M40, ammissione attuale | 269 | 1.597 | 70/211 | 30,81 | 268,49 |
| CPU, medie mobili e gate simmetrico | 206 | 900 | 66/178 | 30,89 | 269,29 |
| M40, gate simmetrico | 118 | 741 | 18/108 | 30,73 | 269,53 |

Il nuovo gate M40 riduce le copie preventive del 56% rispetto alla politica attuale. I byte di promozione risparmiati sono 0,08 MiB per token. La domanda logica di esperti letti dalla RAM aumenta di 1,04 MiB per token rispetto alla politica attuale. Il ritardo p50 è 12,63 ms. Portandolo al p95 storico di 240,76 ms, CPU e gate M40 evitano rispettivamente 294 e 329 miss sui cinque casi. Sui due inediti, al p50, evitano 117 e 130 miss con 32 copie ciascuno. I due gruppi e i due ritardi danno ordinamenti diversi.

Il replay conserva le rotte e le risposte storiche. Queste misure di domanda e di promozione sono logiche, con capienze conservate per classe. La banda reale PCIe e l’effetto sui token/s e sulla qualità richiedono il confronto sul modello completo. Il controllo per ogni caso e ritardo riproduce i miss precedentemente archiviati. Mantenere il gate sperimentale. [Risultati completi](EVIDENZE-M40-REPLAY-BANDE.json) · [Ricetta del confronto](ricette/replay_m40/valuta-calibrazione.py)

### M40-GATE-A · Controllo hardware con Tesla inattiva

21 dicembre, 00:00 CET. Riavvio del solo runner da collaudo, mappa iniziale congelata, un riscaldamento e sette risposte integrali. Su ciascuno dei cinque casi principali il testo visibile coincide byte per byte con quello del riferimento a prefill stabile. I token nativi/s mediani passano da 13,98 a 14,06, il minimo da 13,62 a 13,31 e l’aggregata da 14,56 a 14,54. Il verbale conserva il dettaglio infondato sul cambio di sede. I due inediti danno 70 fascicoli e battello Iris da Pella alle 9. Il battello genera solo 14 intervalli visibili, quindi la misura di 19,18 token/s su questa risposta breve non dimostra prestazioni sostenute. Tutti gli undici servizi attivi nei 1.092 campioni, nessun accesso fisico in lettura del motore durante le otto richieste, zero swap e nessun nuovo OOM o page-out.

Il binario dei cinque bracci include il gate sperimentale, con attivazione separata. Il worker CPU usa gli ID e la maschera delle residenze, senza richiedere attivazioni nascoste. Il worker M40 valuta tutti gli esperti sulla GPU e restituisce una lista corta di coppie. Al punto sicuro il motore ricontrolla collocazione, classe, uso recente, trasferimenti in corso e disponibilità della coda tramite trylock. L’ammissione live è più conservativa del replay: ogni singolo scambio deve coprire il costo calibrato dell’intero piano, perché gli altri possono decadere prima dell’uso. I 17 snapshot reali del turno biblioteca riproducono l’intera mappa di score CPU e M40, con scarti massimi rispettivamente zero e 1,50 × 10⁻⁷. Questa fixture qualifica i punteggi per la prova hardware. [Controllo per prompt](EVIDENZE-M40-GATE-OFF.json) · [Fixture](EVIDENZE-M40-GATE-FIXTURE.json) · [Patch isolata sul banco](patches/m40-ammissione-simmetrica.diff)

### M40-GATE-B · Classifica CPU e ammissione simmetrica

21 dicembre, 00:13 CET. Il primo avvio si era arrestato prima della prima richiesta durante la ricarica programmata di Apache per la rotazione dei log. La ripresa mantiene tutti i controlli in una cattura distinta. La M40 resta libera per l’intero braccio. A parità di binario, mappa, parametri e prompt, la mediana sui cinque casi passa da 14,06 a 14,18, il minimo da 13,31 a 13,44 e l’aggregata da 14,54 a 14,58 token/s visibili. Sugli inediti l’aggregata passa da 14,56 a 14,48. Una serie per braccio.

I sette testi e le rotte ordinate dei token confermati coincidono con A, incluso il controesempio sul verbale. Nei cinque casi la CPU ha calcolato 139 piani, il motore ha adottato 62 messaggi e completato quattro copie, 13,67 MiB totali. Tutte e quattro sono pronte al primo uso. Nessuna delle quattro vittime torna a mancare entro 32 frame. L’hit HBM misurato su tutte le attivazioni di decode passa da 80,726% a 80,727%. La domanda per frame, inclusi i tentativi MTP scartati, coincide integralmente su due dei cinque casi. Il saldo totale di miss evitati su tutti e cinque non è attribuibile con questo confronto. Sui due inediti a domanda identica la differenza osservata è di 54 miss distinti in meno (53 in più su archivio, 107 in meno su battello). È una differenza fra esecuzioni che comprende anche le promozioni ordinarie. Conservare B come controllo a basso traffico. [Velocità, latenze e trasferimenti](EVIDENZE-M40-GATE-CPU.json) · [Confronto domanda per domanda](CONFRONTO-M40-GATE-CPU.json) · [Prima accensione interrotta](EVIDENZE-M40-GATE-CPU-AVVIO.json)

### M40-GATE-C · Costo della sola previsione Tesla

21 dicembre, 00:23 CET. Stesso eseguibile di A e B. Nei cinque casi la Tesla M40 ha calcolato 139 piani, tutti acquisiti dal motore, e zero copie preventive. Il worker impiega 12,18 ms mediani a piano, con 200 MiB massimi di memoria GPU campionata. Sui cinque prompt la mediana visibile passa da 14,06 a 14,03 token/s, il minimo da 13,31 a 13,48 e l’aggregata da 14,54 a 14,61. Sui due inediti l’aggregata passa da 14,56 a 14,70. Tutti i testi e le rotte ordinate dei token confermati sono identici ad A, compreso l’errore sul cambio di sede nel verbale. Nessuna lettura fisica del motore durante le richieste o del worker nelle finestre campionate, zero swap e nessun nuovo OOM o page-out. Gli undici servizi sono attivi nei 1.074 campioni.

La sola previsione introduce lavoro sulla Tesla, ma la sua durata non si somma al tempo per token della MI50. A e C danno velocità simili in questa serie. Sui due inediti a domanda identica la differenza osservata è di 17 miss in meno anche senza copie preventive, a testimonianza della variabilità delle promozioni ordinarie. Conservare C per isolare l’effetto dell’ammissione. [Misure per prompt](EVIDENZE-M40-GATE-SHADOW.json) · [Confronto con M40 spenta](CONFRONTO-M40-GATE-SHADOW.json)

### M40-GATE-D · Politica M40 precedente sullo stesso eseguibile

21 dicembre, 00:33 CET. La politica precedente applica temporaneamente il punteggio di previsione alla frequenza del candidato e seleziona la vittima con il criterio di calore ordinario. Sui cinque prompt pubblica 593 promozioni preventive, in totale 1,76 GiB. Sono pronte al primo uso 358 copie (60,4%). Per 192 delle 434 vittime seguite per 32 frame il motore torna a richiedere l’esperto dalla RAM. L’hit HBM sulle attivazioni di decode aumenta da 80,726% a 80,845% rispetto ad A, mentre il carico di tutte le promozioni, stimato dalle differenze dei contatori arrotondati del motore, sale da 26,67 a 27,49 MiB/token.

| Cinque prompt, token nativi/s visibili | Mediana | Minimo | Aggregata |
|---|---:|---:|---:|
| A, M40 spenta | 14,06 | 13,31 | 14,54 |
| C, sola previsione | 14,03 | 13,48 | 14,61 |
| D, politica precedente | 14,31 | 13,40 | 14,65 |

Sui due inediti l’aggregata di D è 14,41 contro 14,56 di A. A domanda identica la differenza osservata è di 275 miss distinti in più su questi due prompt, inclusi gli effetti delle promozioni ordinarie. I sette testi e le rotte dei token confermati riproducono A, compreso il controesempio sul verbale. La politica conserva valore come confronto sperimentale; l’aumento dell’aggregata sui cinque rispetto a C è di 0,04 token/s e il minimo è più basso. [Misure D](EVIDENZE-M40-GATE-PREFETCH.json) · [Confronto con A](CONFRONTO-M40-GATE-PREFETCH.json)

### M40-GATE-E · Ammissione simmetrica sul modello completo

21 dicembre, 00:42 CET. Ogni braccio parte in un nuovo processo con lo stesso eseguibile, mappa di residenza, modello, KV FP16 in RAM, MTP e riscaldamento. La tabella usa i cinque prompt di riferimento. Le copie comprendono esclusivamente le promozioni preventive completate durante questi cinque turni. La velocità aggregata divide la somma degli intervalli tra token nativi visibili per la somma dei secondi di testo visibile.

| Politica | Mediana | Minimo | Aggregata | Copie preventive | Pronte al primo uso |
|---|---:|---:|---:|---:|---:|
| A · M40 spenta | 14,06 | 13,31 | 14,54 | 0 | — |
| B · Classifica CPU e gate | 14,18 | 13,44 | 14,58 | 4 | 4 |
| C · M40 sola previsione | 14,03 | 13,48 | 14,61 | 0 | — |
| D · M40 politica precedente | 14,31 | 13,40 | 14,65 | 593 | 358 |
| E · M40 e gate simmetrico | 14,24 | 13,59 | 14,67 | 1 | 0 |

**Dove vanno i byte.** Il braccio D promuove preventivamente 1.892.761.600 byte. Su 593 copie, 370 hanno almeno un uso in HBM durante la residenza osservata, con un anticipo mediano di 1,11 s. Per 131 esperti, il primo uso avviene dopo l’espulsione; 86 non vengono richiesti durante il turno. Su 223 copie non si osserva alcun uso in HBM prima dell’espulsione o della fine del turno, per 714.956.800 byte. Il tempo in coda fino alla pubblicazione ha p50/p95 di 12,53/129,09 ms. Anche anticipando la maggior parte degli esperti utili, l’aggregata di D supera C di appena 0,04 token/s.

E calcola 139 piani, invia 49 aggiornamenti, fra cui 39 contenenti 102 proposte di coppia complessive. Il motore pubblica una sola promozione (3.584.000 byte); l’esperto viene espulso prima del primo uso. L’hit HBM di E è 80,69%, contro 80,73% di A. Il worker impiega 18,57 ms mediani a piano, inclusa la selezione simmetrica; il costo usato per la soglia è 12,36 ms, calibrato in sola previsione. I contatori del motore rilevano circa 19,63 ms complessivi nei poll del gate durante i cinque turni e zero rifiuti nel contatore di mutex/coda occupati. Le altre verifiche di ammissione non hanno contatori distinti per motivo. D conserva il budget storico fino a 32 copie per piano. B ed E ammettono al massimo due copie, con astensione. L’effetto della sola simmetria a pari tetto è stato valutato nel replay.

**Prompt inediti.** E completa tre copie, tutte pronte al primo uso. L’anticipo mediano è 492 ms. L’aggregata è 14,47 token/s, contro 14,56 per A e 14,48 per B. Su questi due prompt la domanda per frame coincide e si osservano 11 miss distinti in meno con E rispetto ad A, incluse le promozioni ordinarie. Sul gruppo dei cinque soltanto una domanda completa per frame coincide tra E e A, quindi il totale di miss netti evitati su tutti e cinque rimane indeterminato.

Tutti e sette i testi e tutte le rotte ordinate dei token confermati riproducono il controllo in ciascuno dei quattro bracci sperimentali. Il verbale conserva il cambio di sede assente dalla fonte. Tutti gli undici servizi attivi nei 1.090 campioni del braccio E. Zero letture fisiche del motore nelle richieste o del worker nelle finestre campionate, zero swap e nessun nuovo OOM o page-out. Le prove sono concluse ed entrambe le GPU sono libere.

**Decisione.** Conservare il gate e le tracce come esperimento. Una sola serie per braccio, minima variazione di velocità e nessun impiego utile dell’unica copia di E sui cinque casi non motivano l’attivazione della M40 di default. Due soli prompt su cinque superano 15 token/s in ogni braccio. Il riferimento storico resta 15,40 di mediana e 13,17 di minimo con la diversa selezione del prefill. Il contatore dei byte pubblicati misura il payload delle copie preventive. Il bus PCIe serve anche staging, letture dirette degli esperti e altri accessi. Gli esperimenti non misurano il numero esatto di byte fisici sul bus per token.

[Velocità, latenze e dati per prompt E](EVIDENZE-M40-GATE-SIMMETRICO.json) · [Confronto con A](CONFRONTO-M40-GATE-SIMMETRICO.json) · [Anticipo e byte senza uso osservato per B, D ed E](EVIDENZE-M40-GATE-ANTICIPO.json) · [Patch](patches/m40-ammissione-simmetrica.diff)

### COL-INVENTARIO-TURNI · Tracce disponibili alla chiusura del confronto A–E

21 dicembre 2026. L’inventario comprende 40 richieste dei cinque bracci, ciascuno con lo stesso riscaldamento e sette casi, e quattro della calibrazione indipendente. I corpi di richiesta distinti sono undici. Ciascuno dei 44 invii contiene un solo messaggio utente. Per ogni turno, le 480 selezioni per riga (dieci per ciascuno dei 48 layer) sono disponibili per tutte le posizioni dichiarate dal server. Sono presenti sia lo stream sia la risposta completa. Le tracce permettono di riutilizzare i confronti A–E e di verificare le previsioni all’interno di una singola richiesta.

Nel braccio C, sui due prompt di verifica archivio e battello, sono disponibili rispettivamente 159 e 172 righe di decode confermato, incluse quelle anteriori al testo visibile. Dalle istantanee effettive della cache si possono osservare 2 e 3 finestre complete a 128 token, nessuna a 512. Le finestre possono sovrapporsi. La disponibilità di una finestra non dice se il ranking sia predittivo. La sequenza archivio→battello→archivio del replay precedente ripassa gli stessi input autonomi e conserva la cache simulata fra richieste. Non misura una conversazione, il costo di transizione sul bus o il tempo alla risposta corretta dopo il cambio.

Il backlog STR richiede due prove distinte con storia conversazionale reale (A→A e A→B→A), routing esatto, transizioni a budget di byte e confronto con la politica semplice sullo stesso input. L’avvio dello specialista temporaneo segue il consolidamento dei backend Colibrì e la conferma di Lele. [Inventario per turno e impronte](EVIDENZE-INVENTARIO-TURNI.json) · [Verificatore](ricette/inventario-turni.py) · [Direttive del proprietario](../str/DIRETTIVE-ASTRA.md)
