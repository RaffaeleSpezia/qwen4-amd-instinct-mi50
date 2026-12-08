# Passo 17 — Metodo e lezioni

Questa pagina non contiene misure. Contiene il modo di lavorare che ha permesso di
passare da «il modello straparla» a «due moltiplicazioni IQ4_XS sbagliano del 68%»
in un giorno, ed è la parte più riutilizzabile di tutto il progetto.

## Le regole che hanno funzionato

### 1. Un controesempio basta; una risposta giusta non basta

> Basta una risposta sbagliata per dimostrare che quella configurazione può
> sbagliare quel caso. Una risposta corretta attesta il successo di quella singola
> esecuzione.

L'asimmetria è deliberata. Nei modelli di linguaggio la tentazione è di
riprovare fino a ottenere una risposta buona e poi dichiarare risolto. La regola
lo vieta: al primo errore **si ferma la ripetizione**, si conserva il
controesempio per intero, e si fa una di due cose — **isolare una causa precisa**
o **verificare una modifica concreta sul caso già fallito**.

L'effetto pratico: la correzione del passo 11 non è stata verificata su un caso
nuovo e comodo, ma **sulla stessa richiesta byte per byte** che aveva fallito.

### 2. Separare sempre comprensione e lingua

Al passo 8 il modello aveva **due** difetti: parlava friulano e sbagliava il
conto. Trattarli come un difetto solo («parla male») avrebbe portato a cercare
soluzioni di prompt. Trattarli come due ha portato a chiedersi perché un modello
che *sa* cosa vuol dire «riacquistâ» decida che «ne» è una negazione.

Il protocollo del passo 12 ha reso la separazione un obbligo formale: *«Registrare
separatamente comprensione/consegna e lingua»*, con due schede distinte.

### 3. Un riferimento indipendente, non un secondo imputato

Confrontare Vulkan con ROCm dice solo che sono diversi. Il passo 10 funziona
perché c'è un **arbitro**: il ricalcolo in FP64 dai pesi dequantizzati del GGUF.
Senza quello, si avrebbero avuti due backend in disaccordo e nessun modo di sapere
chi sbagliava.

Corollario appreso in un lavoro precedente sulla stessa macchina, e citato nel
diario: *due arbitri che concordano sul totale possono non concordare su niente*.
Un errore medio del 38% su otto blocchi si è rivelato un errore grosso su un
blocco solo, dove i due arbitri erano in disaccordo fra loro.

### 4. Confrontare lo stesso calcolo sugli stessi byte

La traccia a token fissati (passo 10) è il cuore tecnico. Due generazioni
campionate divergono dopo tre parole e non si possono confrontare. Fissando gli
ID in ingresso, azzerando lo stato e procedendo un token alla volta, si ottiene un
confronto che significa qualcosa.

E poi si restringe ancora: dall'intero modello al blocco di uno strato,
dal blocco alla singola operazione `MUL_MAT_ID`, chiamata fuori dal modello con
**gli stessi byte in ingresso** su tutti gli esecutori. A quel punto l'errore non
ha più dove nascondersi.

Dettaglio che fa la differenza: per misurare `down` senza l'eco degli errori di
`gate` e `up`, la sua attivazione è stata **ricostruita in FP64 e arrotondata una
sola volta**. Senza quell'accorgimento, `down` sarebbe apparso rotto per
contagio, e si sarebbero cercati tre bug invece di uno.

### 5. Verificare il processo, non la configurazione

Il catalogo può dire la cosa giusta mentre il processo in esecuzione fa un'altra
cosa. Al passo 11 la verifica legge da `/proc` l'eseguibile, le variabili
d'ambiente, `n_ctx`, `n_predict`, `ubatch_size`, la precisione della cache.

Lo stesso vale per il banco di prova: `scripts/probe.py` **rifiuta di partire** se
il manifest del modello non è completo o se le dimensioni sul disco non
corrispondono, e lo script di build Vulkan **verifica con `grep` di aver
modificato lo shader** invece di fidarsi del `sed`.

### 6. Registrare prima, misurare dopo

- La **regola di selezione** del confronto fra temperature è stata scritta
  *prima* delle risposte (passo 12). Altrimenti si scegli la temperatura in base
  al risultato che piace.
- Il protocollo di valutazione, i criteri per caso e la scheda di stile sono stati
  definiti *prima* di somministrare i cinque quesiti.
- La **valutazione cieca** con codici opachi impedisce all'annotatore di sapere
  quale configurazione sta giudicando.

### 7. Dichiarare i limiti nello stesso punto in cui si dà il numero

Questa documentazione è piena di frasi come *«la prova non ha attribuito il tempo
di esecuzione per kernel»*, *«gli ID sono ricostruiti e l'uguaglianza del
conteggio da sola non ne garantisce l'identità»*, *«un solo valutatore automatico
per risposta e senza revisione umana»*, *«parte visiva non valutata»*.

Non sono scuse: sono ciò che impedisce al lettore — incluso l'autore di domani —
di usare un numero per rispondere a una domanda a cui quel numero non risponde.

## Le trappole incontrate, da evitare

### Un test rosso può avere ragione sul fatto e torto sul colpevole

Ricorrenza costante in questo progetto:

- La build Vulkan è fallita per `rg` mancante, non per un problema del backend
  (passo 4).
- Il controllo automatico del formato ha bocciato risposte a 32k e 128k: la
  risposta conteneva davvero prosa dopo il JSON, ma l'oggetto era leggibile
  (passo 13).
- In un lavoro precedente sulla stessa macchina, un test «stream» rosso non era il
  template: il modello aveva letto «12 per 12» come una divisione.

### Un segnale verde può non significare niente

Tre casi concreti da questo progetto:

- **`HTTP 200` con zero testo**: il server ROCm era già morto in rocBLAS (passo
  14).
- **`offloaded 42/42 layers to GPU`**: compare identico nella configurazione da
  3,36 token/s e in quella da 37,59. Indica l'assegnazione *logica* degli strati.
- **`GGML_VK_ALLOW_SYSMEM_FALLBACK=1` presente**: era già attivo nel caso lento.
  Vederlo non prova che l'ottimizzazione sia attiva.

A questi si aggiunge una trappola di progetto: **`GGML_VK_MAPPED_KV=0` attiva** la
patch, perché il backend controlla la presenza della variabile e non il valore.

### Un test che non può fallire non è un test

Lezione annotata nel diario della macchina, da un lavoro parallelo: un test di
proprietà con diecimila valori generati, seed registrato e tolleranza nominata —
formalmente perfetto — che convertiva `m/s → SI → m/s`. Un'identità. Diecimila
iterazioni che non applicano mai un fattore di conversione e **non possono
fallire**.

> La metrica giusta è quella che rischia di smentirti. Se non può smentirti, non
> stai misurando: stai decorando.

Applicato qui: il controllo del router (passo 10) **poteva** fallire — e il fatto
che sia passato 3.720 volte su 3.720 è informativo proprio per questo.

### La decodifica greedy non è un rifugio

Intuitivamente, temperatura zero = deterministico = affidabile. Nei fatti (passo
9): temperatura zero ha fatto oscillare il modello fra 243 e 278 **dentro la
stessa risposta** e lo ha mandato in un ciclo di 20 ripetizioni identiche di un
blocco da 460 frammenti, senza mai produrre un contenuto finale. Se il punteggio
più alto è sbagliato, greedy riproduce l'errore **ogni volta**.

### Il seed fisso non basta per la ripetibilità

Due richieste con lo stesso seed 42 hanno dato risposte diverse, perché il carico
simultaneo del runner era differente. Da registrare, oltre al seed: **carico
simultaneo, stato della cache, backend e dimensione del microbatch**.

## La lezione che vale oltre questo progetto

Il difetto si presentava come *«il modello parla un dialetto e non capisce
l'italiano»*. Era una moltiplicazione di matrici che perdeva metà della sua
grandezza.

La catena che unisce le due cose (passo 10) attraversa sette passaggi: un errore
di ~50% nelle proiezioni IQ4_XS → l'uscita del blocco esperti sbagliata del 58% →
attivazioni deformate → il router sceglie esperti diversi → la distribuzione del
token successivo diverge di 1,7 di KL → il modello identifica male la lingua
dell'input → legge il partitivo come una negazione → sbaglia il conto.

Nessuno di questi passaggi è sorprendente preso da solo. Insieme, trasformano un
difetto numerico in un difetto apparentemente linguistico, e questo è il motivo
per cui **un comportamento linguistico anomalo di un LLM quantizzato su hardware
non convenzionale va prima trattato come un sospetto bug numerico** — con un
riferimento indipendente in doppia precisione — e solo dopo come un problema di
modello o di prompt.

## Attribuzione

Il lavoro originale sul server è stato svolto da Lele con l'assistenza di modelli
Codex e Claude. Lele ha definito il requisito di italiano standard, il criterio di
arresto al primo errore su una configurazione, ha segnalato il comportamento in
italiano e ha proposto di confrontare la selezione degli esperti. La strumentazione,
i confronti numerici e la redazione dei due paper hanno ricevuto l'assistenza di
Codex. Questa documentazione a passi è stata ricostruita dalle evidenze conservate
sul server.
