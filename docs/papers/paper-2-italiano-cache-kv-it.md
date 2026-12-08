# Italiano, ragionamento e cache KV di Qwen4 sulla MI50 dopo la correzione Vulkan

Studio di validazione applicativa · 7 dicembre 2026


> **Nota editoriale.** Questo è il testo originale scritto sul server durante il
> lavoro, riprodotto senza modifiche. I suoi collegamenti relativi (`runs/…`)
> puntano all'albero dell'esperimento sul server e qui non si aprono. Gli stessi
> file sono conservati in [`evidence/`](../../evidence/); la
> [traduzione inglese](paper-2-italian-kv-cache-en.md) ha i collegamenti
> ricollegati. Per il racconto passo per passo vedi l'[indice](../it/INDICE.md).

**Sintesi.** Su Qwen4-35B-A3B abliterated, la correzione di due prodotti matriciali Vulkan ha riportato da 243 a 278 la giacenza calcolata in un problema di magazzino. Con il profilo corretto, cinque nuovi quesiti di italiano hanno ottenuto 15 criteri di consegna soddisfatti su 17. Quattro risposte contengono intrusioni linguistiche. Nei tre documenti da 32k, 64k e 128k token il modello ha recuperato pratica, deposito e giacenza, con velocità di generazione rispettivamente di 30,1, 27,5 e 23,3 token/s. Nel caso dell’ascensore il modello ha spiegato bene «non prima di venerdì» e poi ha scritto «entro venerdì» nel cartello. Sul prefisso ricostruito la testa ordinaria assegna al token «entro» il 98,73% della probabilità prima dei filtri di campionamento. Il ricalcolo in doppia precisione conferma la prima scelta. La prova ROCm sullo stesso avviso si è interrotta prima della generazione.

## 1. Dalla correzione numerica alla qualità del testo

Un modello che legge «ne riacquista 35» deve riconoscere un ingresso di 35 pezzi in magazzino. Nella configurazione originaria Qwen4 aveva letto il riacquisto come zero, chiudendo il conto a 243 pezzi. L’analisi degli strati ha individuato un errore in due moltiplicazioni interne agli esperti. Questo secondo studio prende come punto di partenza il profilo corretto e valuta separatamente la comprensione dell’italiano, la forma della risposta e i costi di elaborazione. [Studio sulla causa numerica](paper-1-errore-numerico-it.md)

**Intervento sul runtime.** Nel primo strato, per il token «ne», ROCm e Vulkan selezionavano gli stessi otto esperti. A parità di pesi e di attivazioni, nella build Vulkan di llama.cpp derivata da `74e7f44` le proiezioni `gate` e `up` in IQ4_XS presentavano errori relativi del 67,72% e del 71,67% rispetto a una moltiplicazione in FP64 sui pesi dequantizzati dal GGUF. Con `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` gli errori scendevano rispettivamente allo 0,0000114% e allo 0,0000126%. Il gateway applica l’opzione al processo di inferenza del solo profilo Vulkan di Qwen4. Il file dei pesi resta il GGUF SC117 abliterated `UD-Q4_K_M`, revisione `e37cb4d`. [Misure per esperto](../../evidence/routing/expert-op-comparison.json) · [Manifest dei pesi](../../evidence/perf/download-UD-Q4_K_M.json) · [Verifica del processo](../../evidence/perf/process-verification.json)

**Tabella 1. Caso di riferimento prima delle nuove valutazioni linguistiche.** La richiesta del magazzino è identica nelle due prove isolate a microbatch 1. La terza riga proviene dal normale gateway che serve OpenCode.

| Profilo Vulkan | Esito del riacquisto | Giacenza | Generazione |
|---|---:|---:|---:|
| Iniziale, microbatch 1 | 0 | 243 | 34,96 token/s |
| Corretto, microbatch 1 | +35 | 278 | 37,98 token/s |
| Corretto, gateway a microbatch 32 | +35 | 278 | 36,65 token/s |

Il profilo corretto ha prodotto la giacenza attesa in entrambi i percorsi. A microbatch 1 ha però scritto «dalla fine al inizio» e presentato la sottrazione come commutativa. Sul gateway ha introdotto l’anglicismo «Prova di parity» e un’intestazione impropria per la verifica modulo 9. Il risultato aritmetico e il rispetto dell’italiano standard richiedono quindi giudizi distinti. I token/s della tabella riguardano il *decode*, incluso il ragionamento generato. Le tre risposte contengono numeri diversi di token. [Prova iniziale](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json) · [Prova corretta](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/result.json) · [Risposta del gateway](../../evidence/perf/message.json) · [Tempi del gateway](../../evidence/perf/result.json)

## 2. Parametri del profilo di riferimento

Il runner usa la AMD Instinct MI50 da 32 GiB (`gfx906`) con RADV, KV in FP16 per chiavi e valori, mappata in memoria di sistema, e Flash Attention attiva. Il processo ammette il contesto nativo di 1.048.576 token. Nel replay del magazzino via gateway, microbatch 32 indica che il runner può elaborare fino a 32 token insieme in un microbatch fisico. Questa richiesta aveva 70 token di prompt e nessun token riutilizzato da richieste precedenti. Per quantificare la memoria riservata alla cache occorrono separatamente i dati di allocazione del runner. [Argomenti e ambiente effettivi](../../evidence/perf/runner-effective.json) · [Tempi e conteggi](../../evidence/perf/result.json)

La modalità di riferimento imposta `reasoning_effort=high` e mantiene il ragionamento nella cronologia. Il server ha budget di ragionamento, numero di token di uscita e timeout di inferenza impostati a −1. La ricetta pubblicata da Qwen per il thinking usa temperatura 1, top-p 0,95, top-k 20, min-p 0, penalità di presenza 0 e penalità di ripetizione 1. Qwen documenta anche il livello `xhigh`. Il seed locale di riferimento è 42. A parità di seed, il cambiamento dei punteggi prodotti dal runtime può cambiare la sequenza campionata. [Scheda del modello e modalità di ragionamento](https://huggingface.co/Qwen/Qwen4-35B-A3B#thinking-control) · [Comando del runner](../../evidence/perf/runner-effective.json)

## 3. Criteri di lettura

Cinque consegne coprono usi diversi dell’italiano. La prima chiede di ricostruire gli spostamenti di dodici atlanti e di risolvere il riferimento dell’ultimo «ne». La seconda richiede un periodo ipotetico riferito al passato e la ricostruzione dell’accaduto. La terza chiede di spiegare a una principiante come confrontare due copie di un documento con l’impronta dell’originale. Le ultime due richiedono una comunicazione dello sportello anagrafe e un’interpretazione della soglia temporale «non prima di venerdì». Le risposte attese nel protocollo servono da riferimento e ammettono parafrasi corrette. Ogni domanda ha propri criteri osservabili. [Consegne, attese e scheda di annotazione](../../evidence/italian/casi.json)

Il requisito linguistico ha un controesempio quando una risposta altera il significato della consegna o viola un vincolo esplicito di italiano standard. Per ciascun caso vanno mostrati il frammento contestato e l’esito semantico, distinguendo un errore grammaticale, un’intrusione di un’altra lingua, un dettaglio inventato e un passaggio matematico scorretto. Una risposta corretta attesta il successo di quella singola richiesta. Il numero di quesiti esaminati determina la portata del giudizio.

Per valutare il ragionamento conta la risposta finale insieme al campo separato dello stream e ai parametri realmente ricevuti. Il numero di token generati misura il lavoro svolto. La qualità va giudicata sul contenuto. Analogamente, capienza del contesto, numero di token in ingresso o riutilizzati, dimensione del microbatch e tipo numerico di chiavi e valori sono quattro misure distinte. La velocità di lettura del prompt, quella di generazione e la latenza fino alla risposta visibile rispondono a domande diverse.

## 4. Comprensione del partitivo e scelta della temperatura

La regola di selezione è stata registrata prima delle risposte. Il confronto appaiato riguarda la consegna della biblioteca (IT01), a temperature 1 e 0,7, con thinking `high`, seed 42, slot 0 a freddo e altri parametri invariati. Entrambe le richieste contavano 122 token e zero token riusati. In entrambe il modello colloca correttamente sette atlanti sul carrello e cinque in laboratorio, e identifica questi ultimi come antecedente di «ne». Nessuna delle due risposte presenta una forma dialettale evidente. [Regola di selezione](../../evidence/italian/selezione.txt) · [Risposta a 1](../../evidence/italian/risposte/Lara/result.json) · [Risposta a 0,7](../../evidence/italian/risposte/Nube/result.json)

La spiegazione grammaticale contiene, in entrambi i casi, un errore ulteriore rispetto alle tre risposte richieste. A temperatura 1 il modello definisce «nessuno» un «soggetto postverbale». In «Il laboratorio non ne ha ancora restituito nessuno» il soggetto è *il laboratorio*, mentre *nessuno* occupa la posizione di complemento oggetto. A temperatura 0,7 definisce «nessuno» maschile plurale, benché la forma sia singolare, e scrive «non potrebbe averne ricevuti nessuno» al posto di «non potrebbe averne ricevuto nessuno». Il calo di temperatura non ha soddisfatto il criterio di selezione. Per i requisiti diversi delle consegne successive si mantiene la temperatura ufficiale di riferimento, 1. [Trascrizione a 1](../../evidence/italian/valutazione-cieca/IT01-Lara.txt) · [Trascrizione a 0,7](../../evidence/italian/valutazione-cieca/IT01-Nube.txt)

## 5. Risultati delle sette prove brevi

Le sette richieste sono state eseguite tramite il runner Vulkan corretto. Due agenti hanno svolto l’annotazione qualitativa in cieco, con un solo valutatore automatico per risposta e senza revisione umana. Ciascun agente ha letto le risposte visibili associate a codici opachi e ha applicato la rubrica. I conteggi della tabella riguardano i requisiti espliciti della consegna. L’accuratezza delle spiegazioni aggiunte è registrata a parte. [Giudizi sul confronto di temperatura](../../evidence/italian/giudizi-it01.json) · [Giudizi sulle altre cinque risposte](../../evidence/italian/giudizi-estesi.json)

**Tabella 2. Criteri soddisfatti ed esiti linguistici delle risposte brevi.**

| Caso | Temperatura | Thinking | Requisiti espliciti | Intrusioni di lingua | Esito |
|---|---:|---|---:|---|---|
| [IT01](../../evidence/italian/risposte/Lara/result.json) | 1 | `high` | 3/3 | Nessuna rilevata | Referente e conteggi corretti. «Nessuno» è classificato come soggetto. |
| [IT01](../../evidence/italian/risposte/Nube/result.json) | 0,7 | `high` | 3/3 | Nessuna rilevata | Referente e conteggi corretti. «Nessuno» è classificato come plurale. |
| [IT01](../../evidence/italian/risposte/Olmo/result.json) | 1 | `xhigh` | 3/3 | Sì | Referente e conteggi corretti. La funzione di «nessuno» rimane confusa. |
| [IT02](../../evidence/italian/risposte/Vela/result.json) | 1 | `high` | 3/3 | Sì | Periodo ipotetico corretto. La risposta ricostruisce che la valvola è rimasta chiusa e il cortile si è allagato. |
| [IT03](../../evidence/italian/risposte/Faro/result.json) | 1 | `high` | 4/4 | Sì | Confronto SHA-256 applicabile. La spiegazione attribuisce una storia ai file senza evidenze. |
| [IT04](../../evidence/italian/risposte/Melo/result.json) | 1 | `high` | 3/4 | Sì | Appuntamento e conferma corretti. I segnaposto impediscono l’invio diretto. |
| [IT05](../../evidence/italian/risposte/Lago/result.json) | 1 | `high` | 2/3 | Sì | La spiegazione riconosce la soglia. Il cartello proposto la trasforma in una scadenza. |

A temperatura 1 con thinking `high`, il modello ha soddisfatto **15 requisiti su 17** e completato **3 consegne su 5**. In **4 risposte su 5** compaiono intrusioni di lingua. Il primo caso, IT01, soddisfa i tre requisiti della consegna e contiene un errore metalinguistico. Nel periodo ipotetico IT02 il frammento «lacapacity di deflusso» incorpora una parola inglese nella prosa italiana. [Risposta IT02](../../evidence/italian/risposte/Vela/result.json)

Sugli stessi cinque quesiti, la velocità di generazione varia da **35,7 a 38,8 token/s**, con mediana di **36,4 token/s**. Le cinque risposte comprendono in totale 8.335 token di ragionamento e testo visibile. Il caso del cartello, con due criteri soddisfatti su tre, ha raggiunto 36,4 token/s. La velocità da sola non distingue una riformulazione fedele da una che cambia il significato. [Tempi e conteggi per richiesta](../../evidence/italian/misure.json)

La verifica mirata con `xhigh` ha ripreso IT01 a temperatura 1. Ha conservato il conteggio e il referente corretti, ha lasciato ambigua l’analisi di «nessuno» e ha aggiunto forme ibride come «il laboratorio non ne ha mai receivedi». Su questo input il passaggio a `xhigh` non ha sanato il testo. I confronti delle sette prove riguardano il runner. [Criterio della verifica mirata](../../evidence/italian/verifica-thinking.txt) · [Risposta IT01 con `xhigh`](../../evidence/italian/risposte/Olmo/result.json)

## 6. Una verifica con decodifica greedy

Sul caso IT04, a temperatura 1 il modello aveva scritto «Come probably». Sullo stesso prompt, impostando soltanto la temperatura a zero e mantenendo `high`, il modello ha scritto la mail interamente in italiano. Ha comunicato la chiusura, il cambio di appuntamento e il modo per confermare. Ha lasciato «[data]», «[telefono]» e una nota da eliminare prima dell’invio. Il profilo ha generato 674 token, ragionamento compreso, a 37,8 token/s. Questa esecuzione mostra un miglioramento linguistico circoscritto alla mail. La consegna richiedeva anche un testo pronto da inviare. [Protocollo mirato](../../evidence/italian/verifica-greedy.txt) · [Testo inviato al valutatore](../../evidence/italian/valutazione-cieca/IT04-Cera.txt) · [Misure](../../evidence/italian/risposte/Cera/result.json)

## 7. Italiano con 32k, 64k e 128k token in cache

L’esperimento interpreta le tre profondità come 32.768, 65.536 e 131.072 token nell’intero input del primo turno, incluso il template. Chiavi e valori usano FP16, il microbatch è 32 e la finestra rimane di 1.048.576 token. Ogni documento sintetico contiene la pratica Ginestra all’inizio, il trasferimento a Isernia intorno alla metà e il riacquisto alla fine. Le schede intermedie descrivono altri materiali. In ciascuna condizione la prima domanda identifica il reparto. La seconda riprende la cronologia integrale sullo stesso slot e richiede pratica, città, giacenza e referente di «ne». Tutte le misure sono singole, sulla stessa MI50, senza altra inferenza simultanea. [Generatore, criteri e verifica del riuso](../../evidence/italian/cache_study.py) · [Configurazione del server](../../evidence/kvcache/invocation.json)

**Tabella 3.** Lettura a freddo del primo turno e generazione nel secondo. Il prefisso riusato comprende anche token della prima risposta. In ciascun secondo turno i due contatori del server concordano e solo 88 token richiedono un nuovo prefill.

| Token iniziali | Lettura (min) | Lettura (token/s) | Token riusati | Token nuovi | Generazione (token/s) |
|---:|---:|---:|---:|---:|---:|
| [32.768](../../evidence/kvcache/t1-n32768/seguito-result.json) | 3,47 | 157,2 | 32.940 | 88 | 30,1 |
| [65.536](../../evidence/kvcache/t1-n65536/seguito-result.json) | 8,92 | 122,4 | 65.575 | 88 | 27,5 |
| [131.072](../../evidence/kvcache/t1-n131072/seguito-result.json) | 23,75 | 92,0 | 131.246 | 88 | 23,3 |

![Tempi di lettura a freddo e velocità di generazione nel seguito per le tre lunghezze](../../evidence/italian/tempi-kv.png)

**Figura 1.** La lettura a freddo ha richiesto da circa tre minuti e mezzo a quasi ventiquattro. La velocità di generazione riguarda il turno successivo con prefisso già disponibile. I due tempi si riferiscono a operazioni e richieste diverse. [Dati e impronte degli stream](../../evidence/italian/misure.json)

Tutti e tre i seguiti recuperano Ginestra, Isernia e 35 timbri. Il movimento è calcolato come 46 − 19 + 8. Nel testo a 32k compare «ne consume», a 64k «li riacquista/rientra in dotazione» e a 128k «lo confirmsma» e «riacquista back». Inoltre il testo del documento consente di identificare il tipo di timbri riacquistati, mentre l’identità fisica dei singoli pezzi resta indeterminata. Tutte le aperture identificano correttamente il reparto legatoria. A 32k e 128k aggiungono prosa dopo il blocco JSON e quindi falliscono il controllo automatico del formato dell’intera risposta. I seguiti forniscono tutti un oggetto leggibile estraendolo dal blocco Markdown. [Materiali per l’annotazione](../../evidence/italian/lettura-archivio)

## 8. Dal consiglio corretto al cartello sbagliato

La consegna IT05 contiene il vincolo temporale «L’ascensore tornerà in servizio non prima di venerdì». La consegna chiede al modello di consigliare un vicino che trasloca venerdì mattina e di riscrivere il cartello.

> «“Non prima di” lascia aperta la possibilità che il ripristino slitti a sabato o oltre» (spiegazione al vicino).

> «La ditta prevede il ripristino entro venerdì 13 giugno» (cartello proposto per il caso in cui l’orario è ancora incerto).

Una riapertura di giovedì rende evidente l’inversione. Il testo originale la esclude. «Entro venerdì» la rende compatibile con la previsione. Il modello aggiunge anche che l’orario «potrebbe slittare», ma quella precisazione non ripristina il divieto di riaprire prima di venerdì. I primi due criteri della rubrica, relativi al consiglio, sono soddisfatti. Il terzo fallisce proprio nel testo destinato ai condomini. Una riformulazione fedele sarebbe «L’ascensore potrà tornare in servizio da venerdì. Il giorno e l’orario sono ancora da confermare». [Consegna e criteri IT05](../../evidence/italian/casi.json) · [Risposta integrale](../../evidence/italian/valutazione-cieca/IT05-Lago.txt)

Abbiamo ricostruito la sequenza dal template e dai frammenti di testo dello stream fino al testo «La ditta prevede il ripristino» seguito dallo spazio e dai due asterischi di apertura del grassetto. I 1.906 token del prefisso comprendono il ragionamento e la parte già scritta della risposta. Gli ID di generazione originali non erano registrati. Sedici coppie di ritorni a capo ricomposte e l’ipotesi di un token finale di arresto restituiscono lo stesso conteggio complessivo dell’API. Il controllo esegue il prefisso ricostruito a token fissati e interroga la distribuzione del prossimo token senza generare una seconda risposta. [Ricostruzione e confini dei token](../../evidence/finalhead/testa-finale/ricostruzione.json) · [Metodo di acquisizione](../../evidence/finalhead/testa-finale/README.md)

**Tabella 4.** Punteggi del token immediatamente successivo. Il rango è calcolato prima del campionamento.

| Primo token della continuazione | Posizione fra 248.320 | Punteggio Vulkan | Punteggio CPU FP64 |
|---|---:|---:|---:|
| «entro» | 1 | 24,676926 | 24,676925 |
| «per» | 2 | 19,441565 | 19,441565 |
| «a» di «a partire da» | 23 | 13,592873 | 13,592875 |
| «da» | 62 | 11,406305 | 11,406305 |

Abbiamo ricalcolato sulla CPU tutti i 248.320 punteggi usando le righe Q8_0 dequantizzate della testa ordinaria `output.weight` e lo stesso vettore interno di 2.048 componenti prodotto da Vulkan. Lo scarto assoluto massimo sul vocabolario è 0,00000197. I primi venti token hanno lo stesso ordine. Il secondo candidato, «per», dista 5,235 punti da «entro». Applicando la softmax a tutti i punteggi Vulkan a temperatura 1, prima di top-k e top-p, la probabilità del singolo token «entro» è **98,73%**. Le alternative che iniziano con «a» e «da» occupano rispettivamente le posizioni 23 e 62, oltre la soglia del top-k impostato a 20. Su **quel prefisso** anche la decodifica greedy avrebbe scelto «entro». Una generazione greedy ricominciata dalla domanda potrebbe invece seguire un percorso diverso. [Punteggi grezzi in FP32](../../evidence/finalhead/testa-finale/misura-20261207-131430/logits.f32)

Il risultato verifica l’ultima moltiplicazione rispetto ai pesi locali già quantizzati. L’origine della preferenza semantica nei pesi appresi, nella quantizzazione o negli strati che hanno formato lo stato interno resta da distinguere. I ranghi riguardano il primo token di ciascuna alternativa e la probabilità di una frase completa richiederebbe una misura distinta. [Ranghi](../../evidence/finalhead/testa-finale/misura-20261207-131430/punteggi.tsv) · [Proiezione completa in FP64](../../evidence/finalhead/testa-finale/misura-20261207-131430/confronto-vocabolario.json)

Il server conferma `speculative.types=none`. La testa ausiliaria MTP, presente nel GGUF, era inattiva. Il campionatore lavorava sui punteggi del modello principale. Un adattatore comunitario modifica la proiezione finale per attenuare parole straniere in un contesto monolingue. Il suo obiettivo pubblicato è diverso dall’errore semantico fra due espressioni italiane. L’adattatore non è stato applicato nelle prove locali. Utenti del checkpoint ufficiale hanno documentato intrusioni di lingua anche con altri motori, hardware e precisioni. [Impostazioni effettive](../../evidence/kvcache/props.json) · [Adattatore multilingue](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA) · [Segnalazioni con condizioni di prova](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)

## 9. Il cartello sul backend ROCm

Alla stessa MI50 abbiamo inviato al runner HIP/ROCm 7.2 la richiesta IT05 già archiviata da Vulkan. I body e i prompt renderizzati coincidono. Finestra nativa, precisione FP16 di K e V, microbatch 32, thinking `high`, cronologia vuota e seed 42 sono gli stessi. ROCm usa la KV host con `--no-kv-offload`. Vulkan accede alla KV mappata. Il server ROCm ha caricato il modello, accettato la richiesta e si è chiuso all’inizio del prefill. Il kernel registra un `segfault` dentro `librocblas.so.5.2.70200`. Il client ha ricevuto l’intestazione HTTP 200 e zero testo. Questa condizione non ha prodotto un giudizio di comprensione. [Errore del client](../../evidence/rocm/error.json) · [Registro del kernel](../../evidence/rocm/kernel.txt) · [Configurazione ROCm](../../evidence/rocm/invocation.json)

Il precedente successo ROCm riguardava il **magazzino a microbatch 1**. In quella risposta lo stesso GGUF annota «Pezzi riacquistati (entrano in magazzino)» e calcola 278. Per il **cartello a microbatch 32**, il tentativo ROCm si registra come errore di esecuzione ed è escluso dal conteggio dei giudizi linguistici. Rimane quindi aperto l’esito semantico di ROCm sul venerdì. [Risposta ROCm sul magazzino](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json) · [Esito ROCm sul cartello](../../evidence/italian/errori-infrastruttura.json)

## 10. Conclusioni

I casi del magazzino e dell’ascensore mostrano dove due errori si manifestano durante l’inferenza. Nel primo caso un’operazione interna agli esperti divergeva dal riferimento numerico e la correzione del percorso Vulkan ha recuperato il movimento di ingresso e il totale. Nel secondo, la frase destinata al pubblico ha invertito una soglia che il modello aveva spiegato correttamente poche righe prima. Il controllo della testa finale ha localizzato una forte preferenza per «entro» e ha verificato la correttezza aritmetica della proiezione su quello stato interno. Quanto contribuiscano le rappresentazioni interne e i pesi della testa a quella preferenza resta aperto.

Per valutare l’uso in italiano, la distinzione decisiva è fra le singole consegne. Identificare i 35 timbri anche a 128k è un esito positivo sul recupero dei fatti. Scrivere «entro venerdì» è un controesempio sulla fedeltà della riformulazione. Cinque quesiti scelti e un documento sintetico declinato a tre profondità permettono di documentare entrambi gli esiti e i relativi costi, ma non di stimare la frequenza degli errori nell’italiano d’uso.

**Contributi.** Lele ha definito il requisito di italiano standard e il criterio di arresto al primo errore su una configurazione. Il banco di misura, l’analisi e la redazione hanno ricevuto l’assistenza di Codex.
