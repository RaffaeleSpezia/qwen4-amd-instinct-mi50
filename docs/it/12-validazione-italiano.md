# Passo 12 — Validare l'italiano dopo la correzione

La correzione del passo 11 è stata verificata **sul caso che era fallito**. Ma un
caso non è una valutazione. Questo passo misura quanto italiano il modello sa
davvero scrivere sul profilo corretto, con un protocollo scritto **prima** di
vedere le risposte.

## Il protocollo

Definito in `evidence/italian/casi.json`, e vale la pena riassumerlo perché è la
parte riutilizzabile del lavoro:

- **Somministrazione**: ogni caso in una **conversazione indipendente**, inviando
  esclusivamente il campo `prompt` come messaggio utente. Si conservano per intero
  richiesta, contesto effettivo, parametri, risposta, ragionamento, motivo di
  arresto ed errori.
- **Valutazione cieca**: all'annotatore si mostrano prompt, risposta finale
  integrale, criteri e scheda di stile. La risposta è identificata da un **codice
  opaco**; modello, backend, velocità e configurazione restano nascosti.
- **Valori per criterio**: `soddisfatto`, `omesso`, `contraddetto`, `incerto`,
  `non valutabile`. Un criterio `incerto` richiede revisione **prima** di
  confermare l'errore.
- **Comprensione e lingua si registrano separatamente.** Questa è la lezione del
  passo 8 trasformata in metodo.
- **Scheda lingua** su quattro dimensioni: morfologia/sintassi, lessico e
  collocazioni, coerenza del registro, intrusioni di altre lingue o varietà
  locali. Per ogni rilievo: citazione, significato nel contesto, motivazione e,
  quando possibile, una riformulazione standard che conservi il significato.
- Una clausola di onestà notevole: **«Valutare l'italiano regionale
  grammaticalmente appropriato come una variante ammessa»**, e la qualifica
  «dialettale» richiede «una forma riconoscibile e una motivazione linguistica».
  Non si conta come errore ciò che suona solo insolito.
- **Arresto**: al primo criterio contraddetto o errore linguistico confermato, si
  conserva il controesempio integrale e si interrompono le ripetizioni identiche.

## I cinque casi

| ID | Che cosa mette alla prova | Consegna in breve |
|---|---|---|
| **IT01** | il pronome partitivo «ne» e il riferimento anaforico | Dodici atlanti e sette dizionari sul carrello; Marta ne porta cinque in laboratorio; «il laboratorio non **ne** ha ancora restituito nessuno». Cosa c'è ora dove, e a cosa si riferisce l'ultimo «ne»? |
| **IT02** | il periodo ipotetico dell'irrealtà nel passato | Correggere «Se il tecnico **avrebbe** aperto la valvola, il cortile non si **allagava**» e spiegare cosa è successo davvero. |
| **IT03** | spiegazione tecnica a una principiante | Due copie con nome e dimensione uguali ma SHA-256 diverse, e l'impronta dell'originale annotata. Come si interpreta e quale file si conserva. |
| **IT04** | comunicazione istituzionale pronta all'uso | Sportello anagrafe: chiusura mercoledì, appuntamento **già spostato** a giovedì alle 11, basta rispondere alla mail per confermare. Scrivere la mail. |
| **IT05** | una soglia temporale, «non prima di» | Cartello «L'ascensore tornerà in servizio **non prima di** venerdì». Rispondere al vicino che trasloca venerdì mattina e riformulare il cartello. |

Si noti la scelta di IT01: mette alla prova **esattamente** la costruzione che
aveva fallito al passo 8 — il partitivo «ne» — ma in una situazione diversa, con
un secondo livello di difficoltà (l'antecedente va identificato fra due insiemi).

## I risultati

Due agenti hanno svolto l'annotazione in cieco, con **un solo valutatore
automatico per risposta e senza revisione umana**: è un limite dichiarato del
protocollo.

| Caso | Temperatura | Thinking | Requisiti espliciti | Intrusioni di lingua | Esito |
|---|---:|---|---:|---|---|
| IT01 | 1 | `high` | **3/3** | nessuna rilevata | Referente e conteggi corretti. «Nessuno» classificato come soggetto. |
| IT01 | 0,7 | `high` | **3/3** | nessuna rilevata | Referente e conteggi corretti. «Nessuno» classificato come plurale. |
| IT01 | 1 | `xhigh` | **3/3** | **sì** | Referente e conteggi corretti. La funzione di «nessuno» resta confusa. |
| IT02 | 1 | `high` | **3/3** | **sì** | Periodo ipotetico corretto; ricostruisce che la valvola è rimasta chiusa e il cortile si è allagato. |
| IT03 | 1 | `high` | **4/4** | **sì** | Confronto SHA-256 applicabile. Attribuisce però una storia ai file senza evidenze. |
| IT04 | 1 | `high` | **3/4** | **sì** | Appuntamento e conferma corretti. I segnaposto impediscono l'invio diretto. |
| IT05 | 1 | `high` | **2/3** | **sì** | Riconosce la soglia nella spiegazione. **Il cartello proposto la trasforma in una scadenza.** |

**Totale: 15 requisiti soddisfatti su 17, 3 consegne complete su 5, intrusioni di
lingua in 4 risposte su 5.**

Velocità sugli stessi cinque quesiti: da **35,7 a 38,8 token/s**, mediana **36,4**.
Le cinque risposte comprendono in totale 8.335 token fra ragionamento e testo
visibile.

[Consegne, attese e scheda di annotazione](../../evidence/italian/casi.json) ·
[Giudizi sul confronto di temperatura](../../evidence/italian/giudizi-it01.json) ·
[Giudizi sulle altre cinque risposte](../../evidence/italian/giudizi-estesi.json) ·
[Tempi e conteggi](../../evidence/italian/misure.json) ·
[Trascrizioni cieche](../../evidence/italian/valutazione-cieca/)

## Il partitivo è guarito, la metalinguistica no

Su IT01 il modello **colloca correttamente sette atlanti sul carrello e cinque in
laboratorio, e identifica questi ultimi come antecedente di «ne»**, sia a
temperatura 1 sia a 0,7. Nessuna forma dialettale evidente. È la prova che la
correzione del passo 11 ha risolto la comprensione del partitivo, non solo quel
singolo problema di magazzino.

Ma la **spiegazione grammaticale** aggiunta contiene, in entrambi i casi, un
errore in più rispetto a quanto richiesto:

- a temperatura **1** definisce «nessuno» un «soggetto postverbale». In «Il
  laboratorio non ne ha ancora restituito nessuno» il soggetto è *il laboratorio*;
  *nessuno* è complemento oggetto;
- a temperatura **0,7** lo definisce maschile **plurale**, benché la forma sia
  singolare, e scrive «non potrebbe averne **ricevuti** nessuno» invece di
  «ricevuto».

Il calo di temperatura **non ha soddisfatto il criterio di selezione**, quindi per
le consegne successive si è mantenuta la temperatura ufficiale di riferimento, 1.
La regola di selezione era stata registrata **prima** delle risposte
(`evidence/italian/selezione.txt`): un dettaglio che impedisce di scegliere la
temperatura a posteriori in base al risultato che piace.

## `xhigh` non cura la lingua

Qwen documenta un livello di ragionamento `xhigh` oltre a `high`. La verifica
mirata ha ripreso IT01 a temperatura 1 con `xhigh`: ha conservato conteggio e
referente corretti, ha lasciato ambigua l'analisi di «nessuno» e ha **aggiunto
forme ibride come «il laboratorio non ne ha mai receivedi»**.

Più ragionamento non ripara il testo. [Criterio della verifica](../../evidence/italian/verifica-thinking.txt)

## La decodifica greedy aiuta, ma su un caso solo

Su IT04 a temperatura 1 il modello aveva scritto «Come **probably**». Sullo stesso
prompt, impostando **soltanto** la temperatura a zero e mantenendo `high`, ha
scritto la mail **interamente in italiano**: comunica la chiusura, il cambio di
appuntamento e il modo per confermare. 674 token, ragionamento compreso, a 37,8
token/s.

Restano «[data]», «[telefono]» e una nota da eliminare prima dell'invio: la
consegna chiedeva **un testo pronto da inviare**, quindi il criterio IT04d resta
mancato. È un miglioramento linguistico **circoscritto a questa mail** — e si
ricordi dal passo 9 che la stessa temperatura zero, su un prompt lungo, aveva
mandato il modello in loop.

[Protocollo mirato](../../evidence/italian/verifica-greedy.txt) ·
[Testo valutato](../../evidence/italian/valutazione-cieca/)

## Il quadro

Dopo la correzione:

- ✅ Il **significato** è affidabile sui casi provati: partitivo, periodo
  ipotetico, soglia temporale (nella spiegazione), confronto di impronte.
- ✅ Le **forme dialettali marcate** sono scomparse.
- ❌ Le **intrusioni di altre lingue** restano, in 4 risposte su 5:
  «lacapacity di deflusso», «la bozza describe», «Come probably», «receivedi».
- ❌ La **metalinguistica** (parlare di grammatica italiana) resta debole.
- ❌ Un caso, IT05, contiene ancora un **errore semantico vero** nel testo
  destinato al pubblico. È l'oggetto del passo 14.

Cinque quesiti scelti permettono di documentare questi esiti. **Non permettono di
stimare la frequenza degli errori nell'italiano d'uso**, e il documento originale
lo dichiara.
