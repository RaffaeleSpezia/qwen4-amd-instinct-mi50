# Registro delle revisioni e decisioni

[Indice](README.md) · **Bozza 0.3. Nessuna consegna ad Astra.**

## Registro iniziale

| Data | Versione | Evento | Stato |
|---|---|---|---|
| 30 dicembre 2026 | 0.1 | Prima stesura del progetto, dei criteri e del protocollo | In revisione con Raffaele. Nessuna esecuzione e nessuna approvazione operativa |
| 30 dicembre 2026 | 0.2 · R1 | [Analisi matematica](06-matematica-deltanet.md) e aggiornamento F01, F05, F06, F07 | Riesame tecnico redatto su richiesta di Raffaele. Scelte applicative aperte, nessun lancio |
| 30 dicembre 2026 | 0.3 · Metodo | [Banco, verifiche e avanzamento](07-banco-verifiche-e-avanzamento.md) | Specifica per tutti i futuri agenti. Nessun monitor installato, nessun invio, nessuna nuova prova |

Questo registro distingue le revisioni del piano dal futuro registro delle prove. Le verifiche editoriali di link e calcoli non valgono come revisioni concordate. Ogni passaggio futuro dovrà conservare decisioni, alternative respinte, motivazione, dubbi residui e collegamento al commit. Le revisioni possono tornare a un punto precedente.

## R1 · Riesame matematico redatto, in discussione

- [x] Verifica a mano scalare, rettangolare e con prodotto non simmetrico. Segni e normalizzazione confrontati con CPU e due shader Vulkan di Colibrì 250de8c. La build finale resta a R2.
- [x] Distinzione fra U da zero, riferimento con prefisso condiviso e U della sola coda dopo w. Esplicitato il rischio di usare lo stato sbagliato.
- [x] Confronto con il metodo pubblicato HYPIC e le regole documentate da Nebula per posizione, convoluzione e segmenti brevi. Il porting non è stato eseguito.
- [x] Stimati costi delle finestre, costruzione di T, applicazione, fattori ordinati, base delle chiavi e omissione per decadimento. Nessun risparmio reale assegnato alla MI50.
- [ ] Con Raffaele, definire quali attività richiedano sempre prefissi esatti e quali possano ammettere approssimazioni. R1 propone di tenere procedure critiche e identificativi sul percorso esatto.
- [ ] Decidere se approfondire prima il limite di decadimento su segmenti lunghi o le basi condivise su code corte. Proposta iniziale di priorità al decadimento per i manuali, seguita dalle code corte come controllo.

**Modifiche rispetto alla [bozza 0.1](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/2ad77985ac5ffb5819e77ee4965f39bf82eaf0f2/laboratorio/nido).** La SVD diretta passa in seconda linea perché T può avere molte direzioni intatte. Una sola variante di bordo alla volta evita di moltiplicare lo spazio. L'omissione in scrittura è ammessa come ipotesi soltanto con limite d'ingresso, controllo al riuso e recupero verificato. Restano da fissare soglie e costi sull'hardware reale. Non è stato assegnato alcun incarico.

## R2 · Riesame di Colibrì e compatibilità

- [ ] Individuare build, patch e profilo effettivamente scelti solo dopo la conclusione delle verifiche Colibrì. Aggiornare riferimenti e differenze rispetto a 250de8c.
- [ ] Rivedere percorsi RAM, disco, pin, park e fallback. Identificare un punto di osservazione per ciascun contatore mancante. Separare modifiche indispensabili da ottimizzazioni opzionali.
- [ ] Verificare gestione di QSA, RoPE, PLE, MTP e residui. Precisare quale stato è autorevole fra host e dispositivo in ogni fase.
- [ ] Decidere se tenere NIDO nel laboratorio MI50 oppure separare una futura implementazione riusabile. Nessuno spostamento in questa revisione.

## R3 · Riesame di tempi, risorse e dati

- [ ] Definire limiti di RAM, RAID, HBM, tempo di parete, energia e numero di repliche. Preparare una stima per il solo primo blocco e un tetto oltre il quale rivedere il piano.
- [ ] Scegliere sede del registro persistente, retention, protezione delle fonti, copia indipendente, coordinamento lock e rollback. Precisare i criteri di non interferenza.
- [ ] Esaminare le soglie del 5%, 20%, 25% e 2× nei rispettivi contesti. Per ciascuna fissare metrica, denominatore, motivazione e azione se non raggiunta.
- [ ] Concordare corpus, errori critici e costo massimo accettabile del primo testo. Escludere dal mandato iniziale prove che non cambiano la prima decisione.

- [ ] Confermare canale Nexus e autorizzazioni per il mandato, responsabili, criterio di stallo e costo del monitor. Verificare che un aggiornamento non diventi un ordine nel bridge.

## R4 · Simulazione della consegna sulla carta

- [ ] Riesaminare su carta gli otto scenari del capitolo 07, compresi perdita del lock, copertura 127/128 e invio incerto. Tenere distinto il futuro collaudo con adattatore finto.

Ripercorrere senza esecuzione quattro situazioni. Un test equivalente è già disponibile nei log locali. Il checkpoint non viene scritto per dimensione. Il ripristino è fedele ma la fusione perde un fatto decisivo. L'agente riprende dopo interruzione con ramo aggiornato. In ciascun caso il testo deve consentire di individuare fonte, decisione, motivo di arresto e prossima azione autorizzabile senza deduzioni implicite.

- [ ] Confermare chiusura di tutte le ottimizzazioni e verifiche precedenti, anche successive a REV04. La sola disponibilità della GPU non basta.
- [ ] Esaminare con Raffaele la versione precisa da consegnare, fasi incluse, attività escluse e primo punto di arresto. Proposta iniziale limitata a M0 e P1.
- [ ] Preparare soltanto a decisione avvenuta un incarico distinto dalla roadmap. Fino a quel momento nessun messaggio operativo, issue di assegnazione, attività pianificata o avvio automatico.

## D · Forma del futuro rapporto di decisione

Ogni fase termina con una pagina leggibile e rimandi ai dati grezzi privati. Indicare ipotesi, configurazione e confronto, risultato con incertezza, primo errore osservato, costo netto, campo di validità, decisione e punto di ripresa. Esiti ammessi: riuso di evidenza precedente, confermato nel perimetro misurato, respinto, inconcludente o bloccato. Tenere visibili anche i risultati negativi.

Ritorno previsto in ambiente di prova: cessazione delle sole attività NIDO, rilascio dei riferimenti, ripristino della configurazione sperimentale precedente, verifica del controllo iniziale e conservazione delle evidenze. Nessuna cancellazione automatica dei dati altrui. Il passaggio in produzione rimane fuori dal perimetro.
