# Passo 14 — L'ultimo errore semantico: misurare la testa finale

Al passo 12 restava un caso aperto, IT05, con un errore vero nel testo destinato
al pubblico. Questo passo verifica se quell'errore è **ancora colpa di Vulkan** —
e dimostra che **non lo è**.

## L'errore

Il cartello dice:

> «L'ascensore tornerà in servizio **non prima di venerdì**»

Il modello **spiega bene** la soglia al vicino:

> «"Non prima di" lascia aperta la possibilità che il ripristino slitti a sabato o
> oltre»

e poi, **nel cartello che propone**, scrive:

> «La ditta prevede il ripristino **entro venerdì** 13 giugno»

«Non prima di venerdì» esclude giovedì e lascia aperto il dopo. «Entro venerdì»
fa l'opposto: **esclude il dopo e ammette il prima**. Una riapertura di giovedì
rende l'inversione evidente — il testo originale la esclude, la riformulazione la
rende compatibile.

Il modello aggiunge anche che l'orario «potrebbe slittare», ma quella precisazione
non ripristina il divieto di riaprire prima di venerdì.

I primi due criteri di IT05 (il consiglio) sono soddisfatti. **Il terzo fallisce
proprio nel testo destinato ai condomini** — cioè nella parte che qualcuno
affiggerebbe davvero.

Una riformulazione fedele sarebbe: *«L'ascensore potrà tornare in servizio da
venerdì. Il giorno e l'orario sono ancora da confermare.»*

[Consegna e criteri](../../evidence/italian/casi.json) ·
[Risposta integrale](../../evidence/italian/valutazione-cieca/)

## L'idea della misura

Invece di rigenerare la risposta e sperare di riprodurre l'errore, è stata
ricostruita **la situazione esatta** in cui il modello ha scelto la parola
sbagliata, e si è interrogata la distribuzione del token successivo **senza
generare**.

### La ricostruzione del prefisso

Gli ID dei token originali **non erano stati registrati**: andavano ricostruiti dai
frammenti testuali dello stream. Il lavoro, e i suoi controlli, sono documentati:

- Si ricompone il testo fino a «La ditta prevede il ripristino» seguito da spazio
  e dai due asterischi di apertura del grassetto (ultimo token riprodotto: ID
  2972, byte `" **"`).
- **16 coppie di ritorni a capo** nel ragionamento erano state divise fra
  frammenti SSE consecutivi: vanno ricomposte, altrimenti la tokenizzazione
  cambia.
- Si reinserisce la chiusura `</think>`, che lo stream non trasmette.
- **Controllo del conteggio**: 88 token di prompt (l'API dice 88), 1.122 di
  ragionamento, 1 di chiusura, 890 di risposta = 2.101; con l'ipotesi di un token
  finale `<|im_end|>` (ID 248046) si arriva a **2.102, esattamente il totale
  riportato dall'API**. Residuo: zero.
- **Limite dichiarato**: *«Gli ID sono ricostruiti e l'uguaglianza del conteggio
  da sola non ne garantisce l'identità.»* La tokenizzazione in blocco dell'intero
  testo darebbe 2.099 token prima dell'EOG, non 2.101: i confini dipendono da come
  il testo è stato prodotto a pezzi.

Il punto di misura cade dopo **1.906 token** di prefisso, che comprendono il
ragionamento e la parte già scritta della risposta.

I tre candidati sono i primi token delle tre continuazioni plausibili, con il
confine BPE verificato come stabile: `entro` (ID 169943), `da` (ID 3131),
`a` (ID 64, di «a partire da»).

[Ricostruzione e confini dei token](../../evidence/finalhead/testa-finale/ricostruzione.json) ·
[Metodo di acquisizione](../../evidence/finalhead/testa-finale/README.md)

### Le condizioni della misura

Il replay usa lo stesso GGUF, il runtime Vulkan con KV mappata FP16 e **il kernel
con il prodotto scalare intero disattivato** — cioè il profilo corretto del passo
11. Dodici thread, prima delle quattro sequenze, microbatch fisico 32, finestra
nativa. Il programma `run.py` prima della misura **acquisisce il lock condiviso
del provider, controlla il raffreddamento, verifica l'assenza di processi GPU** e
mantiene il marcatore MI50 per tutta la durata: la misura non deve condividere la
scheda con nessuno.

`hidden.f32` contiene l'esatto ingresso del nodo che applica `output.weight`;
`logits.f32` l'intero vettore in uscita su Vulkan, verificato anche contro i
logits esposti dalla libreria.

## Il risultato

| Primo token della continuazione | Rango su 248.320 | Punteggio Vulkan | Punteggio CPU in FP64 |
|---|---:|---:|---:|
| **«entro»** | **1** | 24,676926 | 24,676925 |
| «per» | 2 | 19,441565 | 19,441565 |
| «a» (di «a partire da») | **23** | 13,592873 | 13,592875 |
| «da» | **62** | 11,406305 | 11,406305 |

Tutti i **248.320** punteggi sono stati ricalcolati sulla CPU, usando le righe
`output.weight` **Q8_0 dequantizzate** della testa ordinaria e **lo stesso vettore
interno di 2.048 componenti prodotto da Vulkan**, con prodotto e somma in FP64:

| Controllo sull'intero vocabolario | Valore |
|---|---:|
| Scarto assoluto massimo | **1,97 × 10⁻⁶** |
| Scarto assoluto medio | 1,92 × 10⁻⁷ |
| Errore relativo L2 | 1,08 × 10⁻⁷ |
| `argmax` CPU vs Vulkan | **169943 = 169943** |
| Primi 20 token nello stesso ordine | **sì** |

E la conseguenza decisiva: applicando la softmax a tutti i punteggi Vulkan a
temperatura 1, **prima** di top-k e top-p, la probabilità del singolo token
«entro» è **98,73%**. Il secondo candidato, «per», dista 5,235 punti. Le
alternative corrette «a partire da» e «da» stanno ai ranghi **23 e 62**, cioè
**oltre la soglia del top-k impostato a 20**: il campionatore non le ha nemmeno
viste.

## Che cosa significa

> Su **quel prefisso**, anche la decodifica greedy avrebbe scelto «entro».

Tre conclusioni, nell'ordine:

1. **L'aritmetica è corretta.** L'ultima moltiplicazione, verificata rispetto ai
   pesi locali già quantizzati, è giusta a un milionesimo. Il difetto del passo 10
   non c'entra più niente.
2. **Non è il campionamento.** Non c'è stata sfortuna: con il 98,73% su un token,
   abbassare la temperatura o cambiare seed non avrebbe cambiato nulla. E le
   alternative buone erano fuori dal top-20.
3. **La preferenza è nel modello.** La forte inclinazione verso «entro» sta nello
   stato interno e nei pesi, non nel runtime.

Resta aperto, e il documento originale lo scrive, **da dove venga** quella
preferenza: dai pesi appresi, dalla quantizzazione, dall'abliterazione, o dagli
strati che hanno formato lo stato interno. Per distinguerlo servirebbe un
confronto con il checkpoint originale (vedi passo 16).

Due limiti ulteriori dichiarati: i ranghi riguardano **il primo token** di ciascuna
alternativa, e la probabilità di una frase completa richiederebbe una misura
distinta; e una generazione greedy **ricominciata dalla domanda** potrebbe seguire
un percorso diverso e non arrivare mai a quel prefisso.

Il server conferma inoltre `speculative.types=none`: la testa MTP presente nel
GGUF era **inattiva** e il campionatore lavorava sui punteggi del modello
principale.

[Punteggi e ranghi](../../evidence/finalhead/testa-finale/misura-20261207-131430/punteggi.tsv) ·
[Proiezione completa in FP64](../../evidence/finalhead/testa-finale/misura-20261207-131430/confronto-vocabolario.json) ·
[Le tre alternative](../../evidence/finalhead/testa-finale/misura-20261207-131430/alternative.json) ·
[Impostazioni effettive del server](../../evidence/kvcache/props.json)

## La controprova ROCm: il server muore

Per vedere se il backend HIP avrebbe sbagliato allo stesso modo, la richiesta IT05
**già archiviata** è stata inviata al runner HIP/ROCm 7.2 sulla stessa MI50.
Condizioni allineate: corpi e prompt renderizzati coincidenti, finestra nativa,
K e V in FP16, microbatch 32, thinking `high`, cronologia vuota, seed 42. ROCm usa
la KV host (`--no-kv-offload`), Vulkan la KV mappata.

Esito:

- il server ROCm **ha caricato il modello** e **accettato la richiesta**;
- si è chiuso **all'inizio del prefill**;
- il kernel registra un **`segfault` dentro `librocblas.so.5.2.70200`**;
- il client ha ricevuto l'intestazione **HTTP 200 e zero testo**.

Nessun giudizio di comprensione da questa condizione: è un **errore di
esecuzione**, escluso dal conteggio dei giudizi linguistici. **L'esito semantico
di ROCm sul venerdì resta aperto.**

Va notato il contrasto con il passo 5: il precedente successo ROCm riguardava il
**magazzino a microbatch 1**, dove lo stesso GGUF scriveva «Pezzi riacquistati
(entrano in magazzino)» e calcolava 278. Qui si tratta del **cartello a microbatch
32**, e ROCm non arriva a rispondere.

> Un `HTTP 200` non è una risposta. Questo è il secondo caso in questo progetto in
> cui un codice di successo accompagna un fallimento completo.

[Errore del client](../../evidence/rocm/error.json) ·
[Registro del kernel](../../evidence/rocm/kernel.txt) ·
[Configurazione ROCm](../../evidence/rocm/invocation.json) ·
[Esito registrato](../../evidence/italian/errori-infrastruttura.json)
