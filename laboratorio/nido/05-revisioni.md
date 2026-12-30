# Registro delle revisioni e decisioni

[Indice](README.md) · **Bozza 0.1. Nessuna consegna ad Astra.**

## Registro iniziale

| Data | Versione | Evento | Stato |
|---|---|---|---|
| 30 dicembre 2026 | 0.1 | Prima stesura del progetto, dei criteri e del protocollo | In revisione con Raffaele. Nessuna esecuzione e nessuna approvazione operativa |

Questo registro distingue le revisioni del piano dal futuro registro delle prove. Le verifiche editoriali di link e calcoli non valgono come revisioni concordate. Ogni passaggio futuro dovrà conservare decisioni, alternative respinte, motivazione, dubbi residui e collegamento al commit. Le revisioni possono tornare a un punto precedente.

## R1 · Riesame matematico

- [ ] Rifare il caso scalare F01 e un caso rettangolare a mano. Verificare ordine, dimensioni, normalizzazione e segni contro la versione finale dei kernel CPU e Vulkan.
- [ ] Distinguere inizializzazione zero, sistema comune e stato dopo segmento. Stabilire quali dati servono per la coda dopo le finestre di correzione.
- [ ] Esaminare in HYPIC e Nebula il trattamento della convoluzione, delle posizioni e dei segmenti brevi. Attribuire chiaramente risultati pubblicati e ipotesi nostre.
- [ ] Decidere quali approssimazioni ammettere per famiglia di attività e quali escludere. Valutare se il costo delle varianti di bordo annulla il beneficio.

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

## R4 · Simulazione della consegna sulla carta

Ripercorrere senza esecuzione quattro situazioni. Un test equivalente è già disponibile nei log locali. Il checkpoint non viene scritto per dimensione. Il ripristino è fedele ma la fusione perde un fatto decisivo. L'agente riprende dopo interruzione con ramo aggiornato. In ciascun caso il testo deve consentire di individuare fonte, decisione, motivo di arresto e prossima azione autorizzabile senza deduzioni implicite.

- [ ] Confermare chiusura di tutte le ottimizzazioni e verifiche precedenti, anche successive a REV04. La sola disponibilità della GPU non basta.
- [ ] Esaminare con Raffaele la versione precisa da consegnare, fasi incluse, attività escluse e primo punto di arresto. Proposta iniziale limitata a M0 e P1.
- [ ] Preparare soltanto a decisione avvenuta un incarico distinto dalla roadmap. Fino a quel momento nessun messaggio operativo, issue di assegnazione, attività pianificata o avvio automatico.

## D · Forma del futuro rapporto di decisione

Ogni fase termina con una pagina leggibile e rimandi ai dati grezzi privati. Indicare ipotesi, configurazione e confronto, risultato con incertezza, primo errore osservato, costo netto, campo di validità, decisione e punto di ripresa. Esiti ammessi: riuso di evidenza precedente, confermato nel perimetro misurato, respinto, inconcludente o bloccato. Tenere visibili anche i risultati negativi.

Ritorno previsto in ambiente di prova: cessazione delle sole attività NIDO, rilascio dei riferimenti, ripristino della configurazione sperimentale precedente, verifica del controllo iniziale e conservazione delle evidenze. Nessuna cancellazione automatica dei dati altrui. Il passaggio in produzione rimane fuori dal perimetro.
