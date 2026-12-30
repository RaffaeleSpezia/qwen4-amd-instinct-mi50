# L1–L4 · Libreria, previsioni e utilità per gli agenti

[Indice](README.md) · Bozza 0.1 sospesa. Nessuna integrazione attivata.

## L1 · Catalogo e validità dopo P2

Primo progetto locale con SQLite e scrittore unico. pch24 conserva soltanto metadati autorizzati di attività e dipendenze. Il Supermicro possiede dati, stato delle risorse e decisione finale di ammissione. Pesi e documenti originali rimangono le fonti autorevoli.

| Oggetto | Informazioni richieste |
|---|---|
| Fonte | Identità, revisione, permessi, provenienza e dipendenze, digest e sezioni |
| Segmento | ID token effettivi, confini, posizione, template, lingua, ordine e revisione |
| Motore | Impronta di M0, RoPE, layout, precisioni, backend, kernel, opzioni e formato |
| Oggetto cache | Esatto o sperimentale, genitore ordinato, blocchi, stato T/U se previsto, livello, byte, verifiche e lettori |
| Uso | Agente pseudonimo, fase, tempo al prossimo utilizzo, hit, miss, costo evitato e dati sprecati |

Una richiesta passa prima per i permessi, poi per la selezione delle fonti e la ricerca del prefisso più lungo compatibile. Le chiavi esatte comprendono la storia ordinata e le posizioni. Le chiavi sperimentali includono metodo, revisione, precisione e regole di giunzione. Il contenuto semantico simile può suggerire un documento. Non certifica mai un hit esatto.

Esempio di aggiornamento. Cambia la sezione 4 di un manuale AB. Ricalcolare il rendering e trovare la prima divergenza di ID, conservare i checkpoint validi precedenti, invalidare i discendenti interessati, rivalutare i segmenti indipendenti e ricomporre solo ciò che è richiesto. Una revoca esclude subito nuovi accessi e prefetch. Una versione sconosciuta produce un miss sicuro.

## L2 · Collocazione dopo P3

1. Prima misura con file nativi Colibrì. Distinguere oggetto su NAS, oggetto su RAID, pagine Linux calde, store RAM del motore e slot pronto. Preleggere un file non elimina necessariamente la verifica e la materializzazione.
2. Misurare lookup a 10, 100 e 1.000 voci usando prima soli metadati sintetici. Distinguere indice e scansione effettiva. Se la duplicazione fisica supera 2× i byte unici o lookup e copie superano il 20% del ripristino, valutare un formato a blocchi con manifesti. Non adottarlo senza confronto.
3. Per il formato alternativo confrontare blocchi da 256 token ed estensioni da 8 blocchi. Separare righe condivise da checkpoint ricorrenti. A 256K con stato ogni 256 token, 1.024 copie da circa 112,22 MiB assorbirebbero oltre 112 GiB. Confrontare checkpoint a bivi reali, ogni 8K e ogni 32K, misurando anche il replay residuo.
4. Pubblicazione futura con file temporaneo, verifica, commit atomico del manifesto e recupero dopo crash. Lettori su dati immutabili, coda privata per slot, rimozione soltanto dopo rilascio degli ultimi lettori. Provare due agenti sullo stesso prefisso e due domini separati. Testare disco pieno, oggetto mancante, checksum errato, processo che termina e NAS non disponibile.
5. Il NAS freddo può restare offline. Nessun risveglio richiesto per un miss. Sul RAID 0 tenere soltanto dati rigenerabili. Riservare HBM agli esperti e alle esigenze dimostrate del motore. Testare compressione senza perdita prima di eventuale quantizzazione isolata.

## L3 · Corpus comune e confronto con RAG

Proposta minima di screening con 30 domande, cinque per famiglia. Ogni caso contiene fonti sintetiche, frase probante, risposta attesa, varianti ammesse, errore critico, ordine e conteggio effettivo dei token. Separare corpus di regolazione e verifica. Non usare dati privati del laboratorio nei rapporti.

| Famiglia | Caso discriminante |
|---|---|
| Recupero puntuale | Identificativo in testa, centro o fondo con distrattori simili |
| Due fonti | Dal prototipo alla revisione, dalla revisione al canale |
| Tre fonti | Componente, versione firmware e condizione applicabile |
| Contraddizione | Documento obsoleto più visibile e revisione valida meno evidente |
| Dato assente | Manca una relazione necessaria, attesa astensione motivata |
| Aggiornamento | Cambio minimo numerico oppure ordine invertito, verifica delle citazioni |

Esempio artificiale completo. A dice «Il banco Z17 monta la revisione R4». B dice «R4 usa il canale C7, R3 usa C2». Alla domanda «Quale canale usa Z17 e quali fonti lo dimostrano?» si attende C7 con A e B. Eliminando A occorre dichiarare il dato insufficiente. Sostituendo R4 con R3 solo in A la risposta passa a C2. I dati sono inventati per il test.

Confrontare prefill integrale, prefisso esatto, ricerca testuale, ricerca con embedding, prefisso stabile con estratti dinamici, fusione solo se ammessa da F08. A parità di contenuto isolare il motore. Quando la ricerca cambia le fonti, misurare anche richiamo delle prove e omissioni. Separare risultato a parità di budget da risultato a parità di domanda. Registrare accuratezza per famiglia, citazioni corrette, astensioni, invenzioni, primo testo e costo per risposta corretta. Zero nuovi errori critici nel campione come requisito di prosecuzione. Trenta quesiti non dimostrano equivalenza statistica.

## L4 · Previsione senza interferenze

Prima simulazione su tracce cronologiche già autorizzate. Nessun accesso a eventi futuri al momento della previsione. Confrontare nessuna anticipazione, LRU, politica ispirata a DwarfStar, frequenze di coppie ordinate, agente e fase, infine roadmap nota in quel momento. Stessi byte disponibili, stesso limite di I/O e stessa sequenza. Testare cambi di programma e annullamenti. Prima del caricamento reale prevedere una fase osservativa con sole decisioni registrate.

- Valore atteso in secondi = probabilità di uso valido e puntuale × attesa evitata − contesa − valore espulso − quota di costruzione. Per ammettere un oggetto confrontare il beneficio con le alternative usando i GiB incrementali, al netto dei blocchi condivisi. Nessun doppio conteggio delle letture nel beneficio e nei costi.
- Anticipo richiesto = p95 del percorso al livello utile + attesa in coda non inclusa + margine. Esempio con 18, 4 e 3 secondi, l'anticipo necessario è 25 secondi. Se ne restano sei scegliere un prefisso minore pronto in tempo o rinunciare.
- Ipotesi iniziali per limitare oscillazioni. Una lettura speculativa alla volta, permanenza minima 60 s e sostituzione con vantaggio atteso del 25% rispetto alla vittima positiva. Sospensione per pressione, revoca o richiesta prioritaria. Confrontare con politiche senza isteresi contando espulsioni seguite da ricarica entro 60 s.
- Indicatori. Hit per richiesta e token, percentuale pronta entro scadenza, previsioni utili su previsioni eseguite, bisogni anticipati su bisogni effettivi, byte inutili su byte speculativi, energia e tempo notturno, p50 e p95 per agente, impatto su richieste estranee.

**Uscita proposta.** Almeno 100 richieste cronologiche per un primo confronto, campione esteso se incerto. Obiettivo −20% sul p95 del primo testo rispetto a LRU con uguale budget, meno del 20% di byte speculativi inutili e meno del 5% di rallentamento per gli altri lavori. Se non migliora, conservare il catalogo con attivazione su richiesta. Nessun servizio periodico previsto dalla bozza.
