# M0 · Inventario, registro e metodo

[Indice](README.md) · Bozza 0.3 sospesa. Protocollo per un futuro incarico delimitato.

Il [protocollo del banco](07-banco-verifiche-e-avanzamento.md) completa M0 per tutte le fasi. Ogni agente futuro dovrà registrare la propria attività e comunicarne l'avanzamento senza aspettare una richiesta di stato. Prima di consumare risorse GPU verificare in simulazione riuso, copertura, controlli, blocchi e continuità delle comunicazioni.

## M0.1 · Riconciliare i lavori già svolti

Prima di ogni futura prova e dopo ogni ripresa si applica la [regola del banco](../banco-collaudo/LEGGIMI.md#prima-di-ogni-test). Cercare per prima cosa la campagna più recente, comprese eventuali revisioni successive a REV04. Confrontare ramo remoto, registro locale, checkpoint dell'agente, rapporti non pubblicati e stato dei lavori su Nexus. Nessun avvio se lo stesso confronto è già in corso. Se manca un solo contatore ricostruibile, ricavarlo dai log originali specificando formula e incertezza.

| Fonte iniziale | Uso ammesso | Limite |
|---|---|---|
| [REV03](../../dossier-mi50/rev03.md) | Definizione delle metriche e casi brevi | Binari e condizioni storiche |
| [Consuntivo REV04](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8218560658) | Riferimento storico, F mediana 15,97 token/s visibili su cinque compiti, quattro corretti | Nessuna curva a 256K, nessuna scelta automatica di F |
| Test Colibrì su store e disco | Casi di controllo già disponibili | L'esistenza di un test non prova che sia passato sulla build locale |
| Stime di questa cartella | Dimensionamento e scelta delle prove | Non registrarle come misure |

**Uscita M0.1.** Tabella con domanda, reperto, hash, validità, dato riusabile, lacuna e motivo di ogni futura replica. Chiusura di tutti i lavori Colibrì documentata. Baseline scelta sul risultato finale effettivo, anche se diverso da quello oggi previsto.

## M0.2 · Identificare il sistema realmente in prova

- Macchina e topologia. Verificare scheda madre, socket e nodi NUMA, RAM fisica e disponibile, affinità e frequenze, percorso PCIe della MI50, file system e supporti reali del RAID. Nessuna ipotesi di velocità SSD ricavata dal nome RAID 0.
- Software. Commit, diff locale, compilatore e opzioni, binario, shader, driver e backend realmente usato. Conservare log di inizializzazione, eventuali fallback, budget HBM richiesto ed effettivo, numero di esperti residenti e spostamenti per turno.
- Modello. Impronte di ogni parte GGUF, sidecar, MTP, tokenizer, template e strumenti. Geometria letta dalla build, ordine teste, precisioni K/V e indici, RoPE, contesto richiesto e concesso, token effettivi, margine riservato. Tenere separati contesto configurato e contesto occupato.
- Risorse. Rilevare processo, RAM di sistema, page cache, swap, HBM e carichi concorrenti prima, durante e dopo. Definire nel verbale di revisione i limiti di RAM, spazio dati, tempo massimo e budget energetico. Lasciare intatta la configurazione di servizio.
- Baseline. Congelare ordine dei prompt, warm-up, batch, thread, seed e parametri effettivi, limiti di risposta, interfaccia di streaming e criteri di valutazione. Una leva alla volta. Un lancio con parametri ignorati resta registrato come non valido.

## M0.3 · Registro permanente proposto

Un solo registro operativo di eventi in ordine di scrittura, su archivio locale persistente con copia indipendente. Ogni aggiornamento aggiunge un evento collegato al precedente. GitHub ospiterebbe soltanto indici e rapporti ripuliti. Percorso, proprietario del lock e retention da concordare in R3. Nessun database è stato creato.

| Gruppo | Campi minimi |
|---|---|
| Identificazione | run_id, parent_id, data UTC, autore, fase, obiettivo, ipotesi, versione del protocollo |
| Equivalenza | impronte di M0.2, corpus e token, ordine, profilo, temperatura dello storage, metodo, indice replica, versione metrica |
| Prenotazione | motivo della lacuna, prove sostituite o riusate, lock, esito seconda ricerca dopo lock |
| Esecuzione | stato, tempi monotoni, token letti/riusati/generati, provenienza hit, motivo miss, byte per componente, risorse |
| Avanzamento | responsabile, ID evento, revisione piano, unità totali, valide nuove, riusate, invalide, restanti, prova corrente, ultimo progresso osservato e ora, blocco, stima e fondamento |
| Comunicazioni | canale autorizzato, ID campagna, ultimo invio confermato, stato consegna, prossima scadenza, punto di ripresa e responsabile successivo |
| Esito | qualità, divergenza, dati mancanti, motivo di arresto, rapporto, digest evidenze, decisione e punto di ripresa |

Ciclo futuro proposto: pianificata → prenotata → in corso → valida, interrotta o invalida. Un riuso punta all'originale. Una sostituzione conserva l'esito precedente. Rileggere lo stato dopo il lock, prima di ogni consumo di risorse. A ogni interruzione conservare l'ultimo blocco completo e identificare il prossimo dato mancante. Rilasciare soltanto risorse della prova. Evitare retry automatici su OOM o fallback.

## M0.4 · Cronometria e qualità

| Evento | Definizione |
|---|---|
| t0 | Richiesta ricevuta, prima della coda |
| t1 | Slot disponibile e lookup iniziato |
| t2 | Identità e prefisso validati |
| t3 | Stato materializzato, sincronizzazioni richieste incluse |
| t4 | Fine prefill della coda nuova |
| t5 | Primo token generato, inclusi quelli interni se osservabili |
| t6 | Primo testo utile visibile al client, esclusi soli spazi e metadati |
| t7 | Ultimo testo visibile e, separatamente, chiusura del turno |
| t8 | Salvataggio pubblicato e verificabile, anche se successivo al turno |

Registrare t5−t0 e t6−t0. Se t5 è invisibile al client serve un evento interno, altrimenti indicare assente. Velocità visibile = (N visibili−1)/(ultimo testo−t6) per N≥2. Mantenere separati tempo totale e token interni. Per attività sovrapposte usare la linea temporale, senza sommare intervalli concorrenti. Pubblicare t8 e l'effetto sul turno successivo. Avvio a freddo del modello a parte.

Tre coppie alternate per lo screening dopo il primo controllo di fattibilità, con controllo finale per deriva. Se il segno cambia, analizzare la variabilità prima di estendere. Durate lunghe ammesse solo dopo stima dei costi della taglia precedente. Conservare valori individuali, mediana, dispersione e numero di casi. Per la coda p95 usare tracce più ampie e intervalli d'incertezza. Non inferire il p95 operativo da tre repliche.

Due percorsi distinti. Replay con token imposti per confrontare stati, logit, argmax, routing e bozze sugli stessi passi. Generazione naturale per utilità, velocità e accuratezza. Valutazione cieca rispetto alla variante, con risposta attesa e prove nelle fonti fissate prima del lancio. Riportare errori e rifiuti su tutti i casi. Energia a parete integrata sul tempo se disponibile, altrimenti indicare copertura e limiti del sensore. Joule per risposta corretta inclusa la quota di preparazione.
