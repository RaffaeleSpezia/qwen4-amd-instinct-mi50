# Ottimizzazione autonoma guidata dalle misure

**Raffaele Spezia · 21 dicembre 2026 · Metodo v1.0** · [English](README.md)

> Come evitare che un agente diventi una «slot machine di modifiche»? Prima di toccare il sistema, deve dire quale misura gli ha indicato il punto in cui intervenire e quale risultato gli farebbe cambiare idea.

Una persona definisce cosa vale la pena migliorare, quanto può costare la ricerca e cosa deve restare intatto. L’agente sceglie la prossima prova, la esegue entro il mandato e conserva le ragioni della decisione. Può proseguire per molte ore e riprendere dopo un’interruzione senza chiedere all’utente di dirigere ogni passaggio.

Il metodo deriva dal [caso Colibrì](../colibri/CASO.md). Qui formalizziamo anche regole per prove future. Il caso documenta quali verifiche sono state davvero eseguite. Questa è una procedura per un agente dotato di strumenti, permessi e supervisione delle risorse. Non avvia processi da sola.

## 1 · Scrivere il mandato

Compila la [scheda](experiment.json) prima della prima modifica. Un campo sconosciuto resta nullo. Se manca un limite necessario per agire, raccogli le sole osservazioni consentite e segnala il blocco.

- **Obiettivo.** Definisci l’unità utile, l’inizio e la fine della misura, la direzione e il miglioramento minimo che giustifica il costo. Se conta la puntualità, misura anche i casi lenti.
- **Qualità.** Fissa esempi con esito atteso, tolleranze, errori inaccettabili e casi inediti tenuti fuori dalla taratura. Conserva anche i difetti già presenti in A, il riferimento.
- **Autonomia.** Elenca risorse e modifiche autorizzate, azioni riservate alla persona, scadenza, spesa massima, numero di prove e soglie di arresto. Separa la facoltà di sperimentare da quella di mettere in servizio.

## 2 · Scegliere dove intervenire

1. **Controlla il registro prima di ogni prova.** Attendi le esecuzioni in corso, recupera i log e riusa i risultati equivalenti validi. Esegui una volta ciascuna configurazione mancante. Una sola conferma mirata se l’esito è promettente o dubbio. Ulteriori repliche solo per anomalie o differenze vicine al rumore misurato. Anche i controlli di chiusura contano. Registra prima il motivo, la prova di riferimento, la decisione che può cambiare e il criterio di arresto. Ricava la variabilità dallo storico comparabile quando disponibile.
2. **Segui una richiesta completa.** Separa attesa, movimento dati, calcolo e consegna. Misura il tempo reale senza profiler e usa una seconda esecuzione per la diagnosi. Non sommare attività sovrapposte. Cerca quale operazione ritarda davvero la fine.
3. **Confronta ipotesi concorrenti.** Per ciascuna indica osservazione, causa proposta, misura discriminante, possibile smentita, costo e rischio. Privilegia la prova meno costosa che distingue le spiegazioni più promettenti. Se i dati non bastano, migliora la misura.

**Esempio ipotetico.** Un ciclo dura 100 ms. La copia ne occupa 30 ma si sovrappone al calcolo per 25. A dipendenze invariate eliminarla recupera al massimo 5 ms. Se servono 15 ms, cerca altrove. Se sospetti contesa sul bus, misurala separatamente perché cambia il limite stimato.

## 3 · Provare una modifica reversibile

Salva A e prova il ripristino in isolamento. Crea B con una sola differenza funzionale e un identificativo proprio. Se più interventi sono inseparabili, dichiarali come gruppo. Verifica prima il componente con ingressi fissi, compresi casi limite. Al primo errore conserva l’ingresso minimo che lo riproduce e ripristina A.

Confronta poi il processo intero. Accoppia A e B sullo stesso carico e, se serve una conferma, alterna l’ordine, per esempio AB poi BA. Ripristina lo stato iniziale a ogni coppia. Se contano sia l’avvio sia il regime, pubblicali separatamente. Conserva gli output anche se hanno lunghezze diverse. Una prova a lavoro fisso aiuta a capire quanto pesa questa differenza.

Per ogni coppia usa il guadagno orientato all’obiettivo, (B−A)/A per portata o (A−B)/A per durata, con A positivo. Riporta valori individuali, mediana dei guadagni, dispersione e caso peggiore. Il rapporto fra mediane è una statistica distinta. Stabilisci prima il criterio d’incertezza. Con una sola misura la dispersione resta sconosciuta. Con pochi esempi descrivi il risultato come esplorativo.

## 4 · Decidere e ripartire

| Stato | Condizione | Azione dell’agente |
|---|---|---|
| BLOCKED | Risorsa occupata, limite superato, telemetria essenziale persa | Ferma solo la propria prova, verifica il ripristino e lascia un punto di ripresa |
| INVALID | Carico, configurazione o misura incompatibile | Conserva il motivo, escludi il confronto e correggi il banco |
| REJECTED | Violazione di qualità o regressione confermata | Ripristina A, salva il controesempio e la condizione per riaprire l’ipotesi |
| INCONCLUSIVE | Segnale nel rumore, prove insufficienti o contrastanti | Mantieni A. Ripeti solo se una prova precisa può decidere entro il budget |
| CANDIDATE | Vantaggio osservato sul processo intero | Congela B e verifica su casi inediti, ricostruzione pulita e ritorno ad A |
| ACCEPTED | Soglie, qualità e conferme soddisfatte | Aggiorna il riferimento sperimentale. Distribuisci solo se autorizzato, poi verifica il servizio |

Una qualità obbligatoria fallita anche da A resta un blocco per quella classe di utilizzo. Registra separatamente la decisione tecnica e lo stato operativo. Se il ripristino fallisce, sospendi le modifiche e segnala lo stato osservato.

## 5 · Lavorare giorno e notte senza ripetere gli errori

A ogni passaggio salva una nuova scheda con ID del genitore, ipotesi, differenza, comandi ripuliti, dati grezzi, decisione, risorse residue e prossima prova. Scrivi su file temporaneo, verifica e rinomina atomicamente. Conserva la storia. Prima di ritentare cerca la stessa combinazione di ambiente, carico e modifica. Richiedi una ragione nuova per ripetere un fallimento.

Alla ripresa controlla versione reale, processi attivi, proprietà della risorsa e budget. Una prova interrotta resta incompleta finché i dati non sono verificati. Pubblica un riepilogo a ogni decisione. Chi consulta lo stato legge il registro senza interrompere chi lavora. Ferma il ciclo a obiettivo raggiunto, budget esaurito, assenza di ipotesi verificabili o necessità di una decisione umana.

## 6 · Trasferire il metodo

**Esempio proposto, backup incrementale.** Misura il tempo fra una modifica e la disponibilità di una copia ripristinabile. Se il profilo indica scansioni ripetute, prova un indice dei file cambiati su una copia isolata. Simula rinomina, cancellazione e interruzione. Ripristina in una cartella vuota e confronta contenuto e metadati. Basta un file mancante per scartare l’indice, anche se dimezza il tempo. Su un altro disco verifica prima la disponibilità di misure comparabili.

**Istruzione da dare all’agente**

> Leggi il mandato e l’ultimo stato verificato. Prima di ogni prova scrivi perché la scegli, cosa prevedi e cosa ti smentirebbe. Esegui la prova minima autorizzata. Verifica qualità e risultato complessivo. Registra anche i fallimenti. Ripristina uno stato noto, aggiorna il budget e scegli la prossima prova dai dati. Coinvolgimi solo per decisioni fuori mandato o blocchi irrisolvibili.
