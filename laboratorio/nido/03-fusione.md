# F01–F10 · Comporre documenti indipendenti

[Indice](README.md) · Bozza 0.2 sospesa. Nessuna prova sintetica o su modello eseguita.

**R1 · [Derivazione, verifiche a mano e bilancio dei costi](06-matematica-deltanet.md).** La revisione distingue la T densa, la sua correzione rispetto a γI e la risposta U. Le fasi seguenti restano proposte.

## Tesi da mettere alla prova

Un operatore affine trasferisce lo stato ricorrente attraverso un segmento senza rileggerne tutti i token, se gli ingressi che determinano l'operatore restano fissi. Sul modello completo quegli ingressi possono cambiare con il prefisso. Il laboratorio dovrà distinguere errore algebrico, errore di arrotondamento, variazione degli ingressi, dipendenze di confine e perdita funzionale.

La convenzione usa colonne k e v e stato S di forma dK × dV, come nel [riferimento CPU di Colibrì](https://github.com/JustVugg/colibri/blob/250de8c/c/qwen38_core.h#L4248-L4315). A ogni token corrispondono

    A = α (I − β k kᵀ)
    B = β k vᵀ
    S' = A S + B

Per il segmento si inizializzano T = I e U = 0. Per ciascun token si aggiornano T ← A T e U ← A U + B. Per applicare il segmento basta S_out = T S_in + U. Per costruire T si può utilizzare il prodotto di rango uno T ← α [T − β k (kᵀ T)] senza costruire A densa a ogni passo.

Per leggere prima X e poi Y si ottiene T_XY = T_Y T_X e U_XY = T_Y U_X + U_Y. L'ordine conta. L'associatività vale in aritmetica esatta. La coppia descrive lo stato ricorrente finale. Da sola non fornisce tutte le uscite intermedie necessarie agli strati successivi.

### Dimensioni e costo

36 layer × 48 teste V × 128 × 128 × 4 byte = 108 MiB per T e altrettanti per U. Le 16 teste K condivise non autorizzano a condividere T fra tre teste V, perché α e β sono per testa V. Controllare mappatura tiled o raggruppata del GGUF. U può sostituire lo stato di un segmento effettivamente inizializzato da zero. Un normale checkpoint calcolato dopo le istruzioni dell'agente non è automaticamente U.

| Segmento | Righe con MTP | Righe + T + U + storia DeltaNet FP32 |
|---:|---:|---:|
| 4K | 130 MiB | 350,2 MiB |
| 16K | 520 MiB | 740,2 MiB |
| 32K | 1.040 MiB | 1.260,2 MiB |
| 64K | 2.080 MiB | 2.300,2 MiB |

Esclusi PLE, bordi, ID e workspace. Per ogni segmento applicato, circa 7,25 GFLOP per T S + U su tutte le teste, contando due operazioni per moltiplicazione e somma. Circa 14,5 GFLOP per comporre anche T. Sono costi della parte affine. Misurare separatamente estrazione, costruzione iniziale, I/O, correzioni, sincronizzazione e prefill residuo. Se interessa solo lo stato finale di una sequenza, evitare di materializzare ogni T intermedia.

## Prima parte · CPU e dati sintetici dopo eventuale autorizzazione

### F01 · Una testa e un esempio risolvibile a mano

Caso scalare con k=1. Segmento X con α=1, β=0,5, v=4 produce T=0,5 e U=2. Y con α=0,5, β=0,5, v=2 produce T=0,25 e U=1. Con S iniziale 8, X poi Y deve dare 2,5 e Y poi X deve dare 3,5. Verificare anche identità, stato non nullo, segmento vuoto, β=0, cancellazione e chiave nulla. Ripetere con dimensioni 2×3 per evidenziare trasposizioni invisibili nel caso quadrato.

Per il caso rettangolare usare i dati e i risultati attesi in [R1](06-matematica-deltanet.md). Aggiungere il controllo con chiavi oblique per escludere una falsa simmetria del prodotto. Misurare separatamente il contributo di uno stato iniziale non nullo.

Confrontare tre implementazioni indipendenti future: aggiornamento token per token nella forma originale, T/U esplicite e aggiornamento di rango uno. Random seed fissati, chiavi normalizzate e coefficienti finiti. Salvare input minimo del primo errore. Per gli esempi esatti pretendere il valore previsto. Per FP64 ben condizionata usare come primo allarme errore relativo oltre 10⁻¹⁰, riportando anche errore assoluto quando il riferimento è vicino a zero.

### F02 · Geometria del modello

Passare a 128×128, poi 48 teste V e 16 K, infine 36 layer sintetici indipendenti. Verificare le due mappature h modulo 16 e divisione intera h/3 con dati distinguibili per testa. Misurare byte allocati e serializzati, tempo per costruire T e tempo per applicarla. Confrontare un thread con un socket e poi due, mantenendo nota la collocazione NUMA. Non attribuire ai layer indipendenti la qualità di una rete completa. Scarti di spazio oltre il 5% richiedono spiegazione.

### F03 · Ordine e accumulo

Fissare una sequenza di 4.096 ingressi sintetici, ripartirla in 2, 4, 8 e 16 segmenti sia uniformi sia irregolari. Confrontare scansione sequenziale, riduzione ad albero e composizione in ordine invertito contro il rispettivo riferimento. Includere casi di decadimento debole e forte. Registrare errore assoluto massimo, relativo di Frobenius, distribuzione per testa e posizione del primo scostamento. Il controllo negativo somma U ignorando T. Se non si distingue, aggiungere un caso con memoria persistente e ingresso non nullo.

### F04 · Precisione di calcolo e di archivio

Usare FP64 come controllo, FP32 come prima implementazione candidata. Arrotondare separatamente T, U e accumulatore in BF16 o FP16, una modifica alla volta. Distinguere emulazione su CPU e kernel nativo. Contare overflow, valori non finiti, underflow e annullamenti. Se una variante fallisce, conservare FP32 e proseguire solo con il riferimento stabile. Un guadagno di spazio non autorizza la promozione.

### F05 · Formato e costo della trasformazione

| Passo | Confronto a coefficienti identici | Evidenza da produrre |
|---|---|---|
| F05a | Densa contro omissione condizionata da γ e norma entrante | Teste ammesse, errore massimo, superamenti del limite, costo del controllo e fallback |
| F05b | Densa contro sequenza di chiavi condivise e β per code di 8, 32, 64, 128 token | Byte effettivi e punto di pareggio in tempo, incluso accesso ai coefficienti |
| F05c | Densa contro γ(I + QCQᵀ), prima con base completa e poi troncata | Rango effettivo, residuo, costo di costruzione della base, conversioni, condivisione verificata tra teste |
| F05d | Densa contro BF16 e fattori diretti di T sul solo campione idoneo | Accuratezza, vantaggio netto e soglia di riuso rispetto al formato uniforme |

Controlli obbligatori nel perimetro futuro. Con chiavi tutte parallele e γ vicino a uno, una sola direzione cambia ma T mantiene 127 direzioni. Con decadimento forte verificare che una norma di ingresso oltre il limite faccia scattare il recupero. Con tre teste V che condividono K e hanno β diversi, verificare che la base sia condivisibile e le trasformazioni restino distinte. Riportare tutti i costi per segmento e per richiesta, compresi U e righe QSA. Per il modello di errore multisegmento e i conti vedere [R1](06-matematica-deltanet.md).

Misurare per testa norma di T, effetto T S_in e spettro su un campione. Confrontare densa, rango 8/16/32 e omissione di T sulle teste selezionate. In FP32 i due fattori di rango 16 occuperebbero circa 27 MiB su tutte le teste, prima degli indici. Errore locale limitato da ‖T−T̂‖₂ ‖S_in‖F. Non estendere il limite a tutta la rete. Verificare con ingressi esclusi dalla calibrazione e con dati reali in F06. Scartare se il costo di decompressione supera il tempo di lettura evitato o manca margine numerico.

## Seconda parte · Dipendenze F01–F05 documentate e P2 valido

### F06 · Una testa e uno strato reali

Fissare A e B brevi e accessibili. Raccogliere in ambiente isolato k, v, α, β subito dopo normalizzazione e convoluzione. Non esportare contenuti o attivazioni su GitHub. Primo confronto con coefficienti di B estratti dalla lettura AB e S_A reale. Deve chiudere l'algebra entro la deriva numerica. Secondo confronto con B elaborato isolatamente. Ripetere F05 sui dati reali solo dopo aver verificato il riferimento denso. La differenza fra i due quantifica l'effetto del contesto. Terzo confronto con la sola storia convoluzionale corretta. Identificare prima testa, passo e livello in cui divergono stato e uscita.

### F07 · Primo gruppo di tre DeltaNet e una QSA

1. Tracciare residui, stato e instradamento MoE dopo ogni layer. Registrare coincidenza degli esperti selezionati e margine dell'ultimo esperto ammesso. Ripetere con token imposti.
2. Ricostruire storia convoluzionale e PLE con gli ID precedenti corretti. Tre righe per la convoluzione locale di ampiezza quattro non garantiscono tre soli token sufficienti nell'intera rete.
3. Per QSA conservare IK grezze ove disponibili. Correggere RoPE sulle chiavi nella sola parte rotante secondo le posizioni globali. Evitare la seconda rotazione su chiavi già globali. Verificare i [gruppi QSA](https://github.com/JustVugg/colibri/blob/250de8c/c/qwen38_core.h#L4452-L4562). Se lo spostamento non è multiplo di quattro, il raggruppamento può cambiare per tutto il segmento. Ricostruire allora tutti i gruppi interessati da IK, compreso quello incompleto, e misurarne il costo. Non inserire token artificiali per allineare.
4. Provare finestre iniziali w = 0, 4, 8, 16, 32, 64, 128 token, limitate alla lunghezza del segmento. Iniziare con 0, 8, 32 e ampliare solo dove utile. Per ogni w usare T e U della sola parte dopo w, con una sola variante residente alla volta. Se w copre tutto il segmento usare come controllo il prefill completo. Distinguere storia convoluzionale e bordo di attenzione, e verificare la corrispondenza della finestra in lettura. Applicare una sola volta il bordo ricalcolato e poi la trasformazione della coda. Evitare l'inversione di T e il doppio conteggio dei primi w token. Misurare le eventuali copie aggiuntive per ciascun w.
5. Confrontare l'insieme dei gruppi selezionati con l'esecuzione integrale, le uscite QSA, i residui e la prima divergenza. Se manca un percorso coerente per pubblicare le righe valide, arrestare qui la variante.

### F08 · Modello intero, MTP disattivato

Usare processi sperimentali e namespace separati. Bracci progressivi a parità di ordine e prompt: prefill completo, prefisso esatto quando disponibile, sola somma U come controllo negativo, T/U, T/U con correzione posizionale e QSA, quindi correzione dei bordi. Aggiungere il prefisso AB già preelaborato come limite pratico per combinazioni ricorrenti. Un segmento mancante può richiedere prefill reale. Misurarlo.

Avvio previsto con due segmenti da 2K, poi 2×8K, 4×8K e 8×8K se superati i controlli. Confrontare anche 2×16K contro 4×8K a totale fisso. Testare AB e BA ciascuno contro il proprio controllo, poi ABC e ACB. Usare il corpus L3. Valutare i fatti collegati attraverso fonti, la versione corretta e la capacità di astenersi. Se l'accuratezza scende, localizzare il primo errore prima di aumentare la finestra.

### F09 · MTP attivo

Confrontare il miglior candidato con il prefill completo entrambi con MTP attivo. Verificare lunghezza valida della testa, righe pendenti, dipendenza dal token seguente al confine e rollback di bozze rifiutate. Non trasferire ciecamente una testa MTP isolata. Se la ricostruzione richiede replay aggiuntivo, conteggiarlo. Se non verificabile, classificare il risultato come limitato a MTP spento. Nessuna alterazione del profilo di servizio.

### F10 · Dove applicare le matrici

CPU con dati in RAM come riferimento. Solo in seguito confrontare MI50 e, se compatibile con il software realmente disponibile, M40. Misurare versione con matrici già residenti e versione inclusiva di copia, code, sincronizzazione e ritorno. Distinguere trasformazioni precomputate dall'estrazione che richiede il modello. Usare segmenti e byte identici, rilevare contesa PCIe e perdita di velocità della richiesta principale. Una GPU secondaria resta esclusa se il tempo end-to-end non migliora o se disturba il servizio.

**Esito F.** Tabella per ordine, numero di segmenti, taglia, precisione, finestra, qualità e tempo netto. Pubblicare il limite di validità osservato e i casi di fallimento. Un risultato matematico positivo con perdita di qualità sul modello resta un risultato di laboratorio. Il percorso di ripiego riusa il prefisso esatto e ricalcola il suffisso dalle fonti originali.
