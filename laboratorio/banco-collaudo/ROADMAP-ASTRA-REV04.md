# Colibrì MI50 · Roadmap operativa per REV04

30 dicembre 2026 · Piano unico approvato da Raffaele. Proseguire dal primo punto incompleto senza interrompere i lavori in corso. Le vecchie richieste in fondo sono riferimenti tecnici, non incarichi da ripetere.

**Obiettivo** — Stabilire quanto rende Colibrì originale sulla MI50, quali modifiche migliorano quel risultato a parità di qualità e quali evidenze possiamo presentare a Vincenzo.

## Regola permanente prima di ogni test

**Una prova per configurazione e caso.** Prima riusare i risultati validi e attendere quelli in corso. Per un confronto A/B eseguire soltanto i lati mancanti. Una sola conferma mirata se il risultato è promettente o dubbio. Ulteriori repliche solo per anomalie o differenze vicine al rumore misurato. Annotare prima del lancio quali dati mancano, perché la prova può cambiare la decisione e quando fermarsi. Anche i controlli finali contano. Nessuna serie automatica di repliche. Se resta incertezza, dichiararla. Mantenere i controlli di correttezza e distinguere replay e generazione libera.

Anche dopo un riavvio, un cambio di agente o una vecchia consegna, leggere la versione corrente sul ramo `collaudo/mi50-rev03-fable`. Consultare il registro qui sotto, gli esiti locali, i checkpoint del banco e gli ultimi [rapporti di Astra](https://github.com/RaffaeleSpezia/nexus/issues/14). Applicare la [procedura permanente](LEGGIMI.md#prima-di-ogni-test) prima di caricare pesi o impegnare la GPU.

**Saltare le prove equivalenti già valide.** Se la prova è in corso, attendere il suo esito. Se mancano dati, recuperarli prima dai log. Se serve un'altra esecuzione, registrare il motivo e limitarsi alla replica, al controllo o alla parte mancante. La mancanza di un push su GitHub non giustifica da sola un nuovo test.

## Registro REV04

Stato verificato al 30 dicembre 2026, ore 10:36 CET. I commit del server citati nei rapporti sono locali fino alla verifica sul ramo remoto.

| Prova | Risultato da conservare | Decisione |
|---|---|---|
| [REV03 locale](../../dossier-mi50/rev03.md) | 60 risposte naturali B, D, DC, F e confronti a token imposti già acquisiti. | Riutilizzare sulle stesse basi. Non sostituiscono le misure sul nuovo main. |
| [A0 originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214671431) e [C/E locali](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214343519) | Magazzino naturale, token/s visibili A0 1,588, C 14,23, E 14,33. | Chiusa la raccolta delle tre velocità mancanti. A0 non è AUTO. |
| [Rifiuto QSA](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214454898) e [limite a 17 GiB](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214836107) | Su Mele, 26 → 17 GiB richiesti ripristina la catena GPU e porta il testo visibile da 1,50 a 6,40 token/s. | Diagnosi conclusa per Mele. Verificare separatamente Magazzino a 17 GiB e il profilo automatico. |
| [Banco persistente](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8216056987) e [consegna](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8216379485) | B→D→B→DC→F→B con un PID, 5 cambi verificati, 12/12 turni conformi sui valori campionati, zero riletture del processo. 1.099,08 s. Due controlli negativi per page-out dell'host. | Chiuso con riserva, commit locale `98fbf95`. Mantenere sperimentale. Sul nuovo main proseguire con processi freschi. |
| [B su main 250de8c con prerequisiti](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8215583693) | 1.343 token imposti con argmax e logit campionati coincidenti. 7.671 posti HBM, QSA e KV FP16 in RAM. | Controllo iniziale valido, commit locale `3c56b24`. Distinto dall'originale pulito. |
| [Screening singolo B/C/D/E](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8216649525) | Magazzino, 422 ID imposti. B 33,70 s, C 33,29 s, D 32,08 s, E 32,96 s. Logit campionati e argmax coincidenti. D ha riusato i buffer 3.424 volte, con zero promozioni saltate contro 16.903. | Primo passaggio concluso. Commit locali `c7aee4b`, `4597857`, `5923a84`. Attendere B finale prima della selezione. |
| [DC, F e B finale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8216649525) | DC in corso all'ultimo rapporto. F e controllo finale previsti a seguire. | Lasciare terminare la serie corrente. B finale misura la deriva ed è necessario. |

**Ripresa** — Aggiornare le righe con gli esiti successivi prima di decidere cosa lanciare. Fase 2 conclusa. [RISERVA](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8221777633) ha dato 1,08 / 1,08 / 1,07 tok/s visibili. Fase 3 in corso al [checkpoint delle 15:22](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8223879078). Verificare sempre gli aggiornamenti successivi. Per ogni nuova prova annotare data, configurazione, replica, stato, misura, riferimento ai file e decisione. Conservare la cronologia.

## Ordine di esecuzione

| Fase | Lavoro | Quando si può chiudere |
|---|---|---|
| 1 · Banco | Chiuso con riserva. Conservare la [procedura](RIPRESA-ASTRA.md) per verifiche future. | B→D→B e B→DC→F→B con PID stabile, logit e stato verificati, zero riletture dei pesi, costi e memoria misurati. Se fallisce, documentare il limite e proseguire con processi freschi equivalenti. |
| 2 · Originale | Magazzino su v2.5.0 pulito 250de8c. AUTO, CTX32K, CTX262K con margine VRAM, profilo ufficiale ottimizzato. Usare il controllo 17 GiB per CTX262K se coincide. | Tabella con parametri effettivi, stato GPU, risultato 278, tempi e velocità. Riutilizzare i risultati archiviati. Distinguere il migliore assoluto dal riferimento funzionante a 262.144. |
| 3 · Interventi singoli | Sul riferimento a contesto uguale provare separatamente KV e indici host, geometria, staging selettivo e ordine down. Usare lo screening già concluso delle tre patch. Completare solo i bracci e i controlli mancanti. | Un confronto per intervento. Se una variante richiede un prerequisito, misurare anche il solo prerequisito. Dichiarare i risultati condizionati. Tenere separati base locale e upstream. |
| 3b · [HYBRID](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8224370209) | Subito dopo il lotto in corso, prima di altre campagne, confrontare sul riferimento originale RISERVA i 422 ID di Magazzino cambiando solo COLI_VK_HYBRID fra 1 e 0. Recuperare entrambi i lati disponibili. | Verificare catena attiva e calcolo CPU effettivo dai contatori, scelte automatiche, posti HBM, tempi, logit e argmax. Se i percorsi coincidono o cambiano altri parametri, dichiarare il limite. |
| 4 · MTP e conferma | Sul braccio F locale confrontare ON/OFF con una coppia iniziale. Riutilizzare la suite già disponibile e colmare solo lacune decisive. | Delta in token/s e percentuale, variabilità, qualità e tempo fino alla risposta. Il confronto MTP non cambia le impostazioni delle fasi precedenti. |
| 5 · Dossier | Separare configurazione consigliata, eventuale difetto riproducibile e miglioramenti misurati. | Dati, hash, patch e ricette controllati. Revisione con Raffaele prima di qualsiasi invio. |

## Regole di confronto

Stesso modello e pesi, warm-up Mele e Magazzino, seed 42, top-k del campionatore verificato a 20, stessi parametri salvo la variabile dichiarata. Registrare contesto, posti effettivi, MTP e collocamento. Non chiamare AUTO una configurazione con budget forzato. Separare generazione naturale e replay. Distinguere tok/s visibili, decode, tok/s complessivi, primo testo e durata totale. Annotare divergenze degli ID e metriche indisponibili. [Analisi del controllo B](ANALISI-CONTROLLO-B.md).

## Dettagli operativi

- Per la fase 2 confrontare 17 GiB e il riferimento precedente a parità di contesto. Verificare dai log QSA, memoria restituita dal backend, uso fisico della HBM e stato della catena anche dopo Mele. Consultare [PR 2934](https://github.com/JustVugg/colibri/pull/2934), già integrata, e i precedenti 2081, 2975 e 3553 senza presumere la stessa causa.
- Usare Qwen3.8-Flash-Next UD-Q4_K_XL con pesi e tokenizer verificati come nel [protocollo](../../dossier-mi50/protocollo.md). Verificare COLI_TOP_K su upstream e Q38_SAMPLE_TOP_K dove letto. Conservare il top-k del router. Per la fase 3 usare una variante alla volta contro l'originale funzionante, separando i benefici a posti costanti da quelli di maggiore capienza. Verificare l'attivazione delle varianti. Applicare la regola permanente anche alle coppie alternate. Riutilizzare i controlli validi.
- Per MTP verificare attivazione, bozze accettate e differenze di memoria. Usare il test naturale Magazzino sul braccio F locale con tutte e tre le modifiche. Salvare risultati per replica, mediane, delta assoluti e percentuali, log, CSV, comandi e commit sul ramo di lavoro. Nessuna modifica ai servizi stabili, nessuna pubblicazione upstream.

## Aggiornamenti senza interrompere i test

Durante il lavoro inviare spontaneamente nel [canale Colibrì](https://github.com/RaffaeleSpezia/nexus/issues/14) un breve commento con prefisso `Per ChatGPT:` ogni 30 minuti circa, al primo punto sicuro. Indicare fase, prove concluse e restanti, ultimo dato misurato, blocchi, prossimo passo e stima residua. Segnalare subito blocchi e fine fase. Un aggiornamento di fase vale anche come periodico. Non attendere risposta per proseguire. Alla conclusione inviare il riepilogo e interrompere gli aggiornamenti.

## Provenienza delle richieste consolidate

- Fase 2 · [Quattro profili](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214217608) e [riferimenti QSA e 17 GiB](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214886807). Il nome A1 è stato usato sia per AUTO sia per 17 GiB. Classificare per configurazione effettiva.
- Fase 3 · [Quattro differenze del controllo B](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8215334082).
- Fase 4 · [MTP su F](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8211764441).

Una sola campagna GPU alla volta. Le nuove idee si raccolgono qui per la revisione successiva. Al termine di ogni fase registrare esito, evidenze, problema aperto e prossimo passo. Nessun nuovo incarico per chiedere lo stato.
