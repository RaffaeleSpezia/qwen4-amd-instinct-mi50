# Ripresa del banco MI50 dopo REV03

> **Prima di riprendere** consultare il [registro aggiornato sul ramo di lavoro](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/collaudo/mi50-rev03-fable/laboratorio/banco-collaudo/ROADMAP-ASTRA-REV04.md#registro-rev04) e applicare la [regola permanente prima di ogni test](LEGGIMI.md#prima-di-ogni-test). Questo documento conserva la consegna storica e le procedure. Le attività già chiuse non vanno rilanciate.

**Punto di partenza per Astra.** Leggere prima [revisione tecnica](../../dossier-mi50/rev03.md), [protocollo](../../dossier-mi50/protocollo.md), [consegna iniziale](PROMPT-FABLE.md) e [ricetta di laboratorio](../../revisione-mi50-rev03/RAPPORTO.md). Il precedente incarico MI50-REV03 è già stato svolto da Fable. Evitare di rilanciare la campagna del 29 dicembre.

## Chiusura di Fable alle 05:53 del 30 dicembre

MI50 dichiarata libera, nessun processo residuo di Fable al momento della consegna. Estrazione completata su 60/60 risposte. [CSV già integrato](../../dossier-mi50/prove/velocita-visibile.csv). Sul server, sotto `claude-fable/rev03/banco/`, si trovano `velocita/` e `sessioni/suite-dossier-{B,D,DC,F}-r{1,2,3}/`. Ripartire dal ramo di lavoro remoto aggiornato. Il clone locale di Fable si ferma a 288351d.

Per A verificare subito lo sfasamento dei blocchi del log. 56 passi + 62 bozze accettate corrispondono ai 118 token del riscaldamento. Recuperare le statistiche dopo l’ultimo turn_closed, confrontarle con i 530 token e controllare la corrispondenza dei contatori cumulativi. Se mancano righe, indicare dato assente. Fable segnala circa 670 ms per passo singolo contro 100 ms. Verificare su quale turno è stata misurata questa differenza.

## Stato da preservare

- Ramo di lavoro `collaudo/mi50-rev03-fable`, import ripulito `924c5bd96610388072c59808db1d1b28736d7338`. Il ramo di revisione iniziale e main restano separati. Conservare gli originali locali con i log di sessione fuori da GitHub. Non pubblicare percorsi macchina, log integrali, credenziali o pesi.
- Motore locale qwen38-rev03b, base 3f367b9 con staging e geometria. Le prove sul modello completo per B, D, DC, F sono locali. A è il solo main pulito. I port di riuso e geometria/WAVE32 compilano ma il collaudo integrale su main resta da fare. Non duplicare l'estrazione offline dei tempi visibili se già disponibile.
- Il rapporto storico ha etichettato quattro casi come cinque. È stata corretta la selezione in analizza_suite.py. Il campo storico decode_s è solo resident-mm. Mantenere la distinzione anche per prefill. La verifica del dossier si lancia dalla radice con `python3 dossier-mi50/prove/verifica-rev03.py`.
- Verificare che non ci siano lavori attivi né ordini duplicati, rispettare il lock e la quota disponibile. Per la ripresa usare una copia di lavoro isolata. La fase seguente va iniziata dopo la revisione del dossier e il rilascio del banco da parte di Fable.

## Diagnosi A, prima di ottimizzare

Leggere la ricetta realmente lanciata, l'ambiente risolto e i log del motore. Confrontare con B il profilo di tuning, i parametri ignorati, OMP e affinità, memoria visibile al container, scelta dei kernel e CPU fallback, segmentazione dei turni, timer multipli, KV e indici, traffico e promozioni, routing, MTP e formati. Verificare quanti blocchi di timer copre la regex prima di interpretare i 56 forward. La riga “this turn” riporta un conteggio e non prova l’identità delle rotte. Isolare i fattori con test brevi a variabile singola, dopo la verifica offline. Conservare il riferimento pulito A separato dal runner sperimentale.

## Elimina il costo ripetuto di avvio

Sulle 12 sessioni, 955,81 GiB di letture del processo all'avvio, circa 79,65 GiB per sessione e zero nei cinque turni. L'attuale adattatore crea un container e il client serie.py termina il server a fine sessione. Il pool del motore pesa circa 72,5 GiB e l'helper circa 37 GiB. La page cache da sola non ha evitato le letture.

1. Aggiungere una modalità sperimentale persistente e mantenere il processo per prova come fallback di controllo. Un container, un lock e un unico processo del modello per le varianti compatibili. Tenere pesi e pool immutabili. Creare le due pipeline down una sola volta. Separare i flag per riuso, WAVE32 e anticipo. Nessuna seconda copia integrale del modello. Non cambiare il servizio stabile.
2. Cambiare braccio soltanto a richiesta chiusa. Bloccare nuovi invii, drenare code e copie in volo, attendere il completamento GPU, invalidare completamenti obsoleti con una generazione. Ripristinare slot, ID e contenuto degli esperti iniziali, ordine di rimpiazzo, calore, budget, code, contatori, KV, prefix cache, storia, sampler e MTP. Controllare il digest della mappa e una verifica del contenuto. Scartare la misura se il reset non è verificato.
3. Per ogni passaggio registrare PID e istante di creazione del processo, durata e byte fisici prima e dopo reset e inferenza, major fault, swap, page-out, margine RAM e HBM. Separare le letture dei pesi da I/O estraneo. Confrontare B fresco e B → D → B, poi B → DC → F → B sullo stesso caso. Esigere identità di input e verifica dei logit campionati e del risultato. Distinguere il costo di reset da quello del turno. Ripetere solo se il controllo rientra nella variabilità misurata.
4. Primo traguardo: un caricamento, almeno due cambi di braccio verificati, zero riletture di pesi nei cambi e nei turni, nessuna crescita continua di memoria. Se fallisce, conservare contatori e ripiegare sul processo fresco. Non presentare il banco come persistente fino al superamento della prova reale.
5. Confrontare il tempo totale delle due strategie includendo gli avvii. Conservare codice, istruzioni, dati e stato di ripresa separati dal dossier. Nessuna promozione in produzione o pubblicazione upstream.


## Come verificare la traccia

Eseguire `python3 laboratorio/banco-collaudo/controlla_residenza.py` per ricostruire il costo storico. Passare come argomento un file JSON con una lista ordinata di intervalli contigui, dal termine del caricamento fino alla fine dell'ultimo turno. Ogni intervallo comprende il cambio e la richiesta. Lo [script](controlla_residenza.py) verifica i campi seguenti.

- `braccio`, `boot_id`, `pid`, `start_ticks`, `pesi_sha256`, `mappa_sha256` dopo il reset prima della generazione. Usare identificativi macchina pseudonimizzati e stabili per tutta la prova.
- `inizio_ns` e `fine_ns` sullo stesso orologio monotono. Delta interi `letture_pesi_B`, `swap_out_B` in byte e `page_out` in pagine.
- Booleani `reset_ok`, `numerica_ok`, `code_vuote`, `copertura_ok` derivati dai controlli reali. Se manca una misura, segnare la copertura falsa. Conservare separatamente i dati grezzi. Il controllo di coerenza della traccia da solo non prova la residenza fisica.
