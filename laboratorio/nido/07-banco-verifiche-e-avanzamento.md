# Protocollo del banco e comunicazioni di avanzamento

[Indice](README.md) · [Metodo M0](01-metodo-e-registro.md) · Bozza 0.3 in revisione. Nessun incarico attivo. Questo documento specifica il comportamento richiesto ai futuri agenti. Non installa un monitor, non invia messaggi e non crea una coda.

## 1 · Responsabilità e continuità

Ogni agente incaricato è responsabile dei dati e delle comunicazioni della propria unità di lavoro, anche nelle fasi CPU, di sola analisi o in attesa di risorse. Se una futura campagna ha più esecutori, ogni esecutore registra e riferisce il proprio stato al coordinatore designato. Un solo mittente per campagna riepiloga gli avanzamenti per Raffaele. Se lavora un solo agente, è anche il mittente. Un blocco urgente resta da segnalare anche se il coordinatore non è disponibile. Evitare doppi invii usando campagna, run_id e numero progressivo dell'evento.

Per ogni mandato accettato, indicare nel primo checkpoint il responsabile, il sostituto se previsto, il canale confermato, la revisione autorizzata, le fasi incluse, la prossima comunicazione e il limite oltre il quale serve una nuova decisione. Al passaggio di consegne il nuovo responsabile legge prima l'ultimo evento, il registro e il lavoro realmente attivo. Non azzera il contatore né il termine di aggiornamento.

## 2 · Riutilizzo del banco Colibrì

Fonti di riferimento nella fotografia del ramo. [LEGGIMI](../banco-collaudo/LEGGIMI.md), [coordinatore](../banco-collaudo/banco.py), [adattatore](../banco-collaudo/adattatori/colibri.py), [lettore dei log](../banco-collaudo/adattatori/colibri_mi50/analizza_log.py), [piano REV04](../banco-collaudo/ROADMAP-ASTRA-REV04.md#aggiornamenti-senza-interrompere-i-test). Prima della futura realizzazione verificare la versione operativa più recente e le correzioni successive. Tutte le estensioni della terza colonna sono da implementare o dimostrare.

| Elemento | Meccanismo Colibrì da mantenere | Adattamento richiesto per NIDO |
|---|---|---|
| Manifesto | Modello, casi, bracci, criteri, ordine | Impronte di fonte, sequenza di ID, storia, formato, intervallo, w, precisione, origine dello stato e livello cache |
| Coordinatore | Piano, impronte, riuso, esito per prova, controllo di chiusura | Distinguere le prove di ripresa dalla ripetizione del benchmark. Un hit nel registro evita una prova, un hit nella cache fa parte della misura |
| Lanciatore | Lock, guardie e ripristino | Lavori CPU, disco e GPU separati. Verificare anche la contesa su RAM, NUMA e RAID |
| Sessione e richieste | Warm-up, turno, ID, output naturale e replay | Separare avvio, lookup, ripristino, prefill residuo e salvataggio. Domande A/B con stesso prefisso e controllo con stato vuoto |
| Raccolta | Contatori, logit, argmax, timing | Copertura completa dei passi, associazione univoca al turno, stato DeltaNet, IK/QSA, MTP e provenienza degli hit |
| Rapporti | JSON, CSV, Markdown, hash dei grezzi | Aggiungere avanzamento persistente, verifiche, anomalie, costo netto, primo dato mancante e punto di ripresa |

### Prima dell'avvio futuro

1. Scrivere le sei righe previste dal metodo Nexus — risultato, prova, vincoli, permessi, limiti, dubbi. Definire variante, controllo, metrica primaria, soglia e risposta attesa prima di vedere i risultati.
2. Consultare registro, checkpoint, log locali, lavori in corso e canale aggiornato. Riusare le misure equivalenti. Se manca un dato ricostruibile, estrarlo senza rilanciare il motore. Registrare perché ogni nuova prova è necessaria.
3. Definire il denominatore del lavoro. Una unità corrisponde a caso × braccio × replica × modalità × condizione della cache. Contare separatamente i controlli finali e le attività escluse dal perimetro. Il warm-up resta fuori dalle statistiche.
4. Dopo il lock, ripetere la verifica di non duplicazione. Una GPU libera non autorizza una prova. Usare solo le risorse comprese nel mandato. Se la variante è stata già misurata mentre si aspettava, registrare il riuso e liberare il lock.
5. Congelare il manifesto e verificare la configurazione effettiva. Per riprodurre REV04 tenere traccia di Mele e Magazzino, seed 42 e top-k del campionatore 20, distinti dal router. Per NIDO validare che il warm-up non introduca il prefisso o lo stato da misurare. Una richiesta con limite forzato non è AUTO.

### Durante e dopo ciascun confronto

- Una variabile per volta. Controllo iniziale, varianti, controllo di chiusura. Invertire l'ordine delle varianti nella replica successiva. Screening breve prima delle tre coppie alternate previste per i candidati. Non eseguire il prodotto cartesiano di tutte le varianti.
- Ogni braccio parte dalla condizione dichiarata. Separare slot caldo, store RAM, file caldo nel sistema operativo e lettura fisica. Controllare che il warm-up, un precedente braccio o il ripristino non contaminino il successivo. Usare directory sacrificabili e namespace separati. Non svuotare la cache globale.
- Un solo processo può sostenere più bracci soltanto dopo dimostrazione di reset equivalente di stato, MTP, allocazioni, esperti e contatori. Le prove attraverso un riavvio richiedono processi distinti. Una modalità persistente incompletamente ripristinata resta esplorativa.
- Conservare t0–t8 di M0, ID del turno, chiusura del turno e appartenenza dei contatori. Verificare il testo visibile dai byte e distinguere conteggio effettivo, stima e dato assente. Non attribuire al prompt corrente le statistiche del warm-up. Nessuna metrica assente viene convertita in zero.
- Scrivere l'esito anche su errore o interruzione. Aggiornare incrementalmente registro, checkpoint e prossima unità. Conservare log grezzi in privato con impronta e rapporti ripuliti. Non sovrascrivere una misura negativa. Nessun riavvio automatico dopo OOM, fallback o perdita del lock.

## 3 · Ordine dei controlli prima di dichiarare un vantaggio

| Ordine | Verifica | Se fallisce |
|---|---|---|
| 1 | Corrispondenza di eseguibile, pesi, shader, parametri, ambiente, input e turno | Invalida o nuova configurazione, niente confronto improprio |
| 2 | Direzione della prova esercitata davvero. Esempi: hit da disco in C3, miss in C4, T applicata in F, MTP realmente attivo | Non giudicabile, cercare il motivo |
| 3 | Copertura, ordine e completezza dei dati, assenza di NaN e infiniti | Incompleta o invalida, recuperare prima dalle tracce |
| 4 | Criteri numerici e funzionali propri della famiglia | Divergenza documentata o variante respinta |
| 5 | Controllo finale, deriva, rumore, risparmio netto, costo di preparazione e interferenze | Inconcludente, negativa o promettente |
| 6 | Revisione indipendente nel perimetro autorizzato | Se assente, scrivere «verifica indipendente pendente» |

**Tracce numeriche.** Il lettore storico confronta fino alla lunghezza minima fra due tracce. Per il replay NIDO confrontare separatamente lunghezza prevista dal manifesto, controllo e variante. Verificare indici di turno e passo, zero duplicati e lacune, stessa fase e stessi ID imposti. Con 127 passi su 128, anche 127 coincidenze perfette restano una verifica incompleta. Specificare quali logit sono osservati. La coincidenza del logit del token imposto e del massimo non dimostra l'identità di tutto il vettore.

- **P, ripristino esatto.** Confrontare i byte persistenti attivi della stessa esecuzione e i risultati contro la deriva dei controlli. Evidenziare il primo passo divergente, delta massimo, argmax, esperti e bozze.
- **F, composizione.** Separare errore a coefficienti fissati, errore tra documenti indipendenti e qualità finale. Misurare il superamento del limite, le teste escluse, i fallback e i byte realmente evitati. Nessuna promozione tramite il solo controllo algebrico.
- **L, libreria.** Tracce cronologiche senza dati futuri, stessi budget e fonti autorizzate. Contare risposte errate, omissioni, anticipazioni inutili, ready-time e impatto sulle richieste estranee. Usare il confronto p95 previsto in L4, distinto dalle repliche brevi.

**Decisione quantitativa.** Per una durata positiva il risparmio della coppia è 100 × (C−V)/C. Per un throughput positivo l'incremento è 100 × (V−C)/C. Mostrare valori assoluti, coppie valide, media dei delta percentuali e mediane grezze separatamente. Per replicare il banco, rumore = 100 × (massimo−minimo)/media dei controlli validi inclusa la chiusura, deriva = 100 × (chiusura−apertura)/apertura per replica. Riferimento nullo, controllo mancante o chiusura mancante impediscono il verdetto corrispondente. Non usare il rumore come intervallo statistico. Sopra il maggiore tra rumore e soglia prefissata la variante può essere promettente solo dopo i controlli di qualità. Sotto il limite negativo è sfavorevole. Nei casi intermedi resta inconcludente. Applicare separatamente i criteri più restrittivi della fase.

## 4 · Comunicazioni spontanee obbligatorie nel futuro mandato

Riferimenti: [regola REV04](../banco-collaudo/ROADMAP-ASTRA-REV04.md#aggiornamenti-senza-interrompere-i-test) e [manuale Nexus](https://github.com/RaffaeleSpezia/nexus/blob/HEAD/docs/MANUALE.md). Il canale Colibrì storico è [Nexus 14](https://github.com/RaffaeleSpezia/nexus/issues/14). Alla consegna verificare il canale attivo e autorizzato. Non crearne uno o usare automaticamente quello storico. Sul bridge descritto dal manuale un messaggio spontaneo dell'agente inizia esattamente con `Per ChatGPT:` per evitare che sia riconsegnato come ordine.

| Evento | Quando riferire | Contenuto specifico |
|---|---|---|
| Presa in carico | All'inizio del mandato | Obiettivo, perimetro, riusi, totale previsto, prima unità e prossimo aggiornamento |
| Lavoro in corso | Circa ogni 30 minuti, al primo punto sicuro | Ultimo dato osservato, unità attiva, residuo e stima motivata. Anche se una sola prova è ancora in corso |
| Fine fase o decisione | Appena disponibile | Esito provvisorio o verificato, confronto col controllo, incertezza e conseguenza |
| Blocco o anomalia rilevante | Subito, appena sicuro | Impatto, prima anomalia, lavoro salvato, risorse trattenute o rilasciate, eventuale decisione necessaria |
| Pausa, ripresa o cambio responsabile | A ogni transizione | Ultimo checkpoint valido, attività realmente attiva, prossimo dato mancante e responsabile |
| Chiusura | Al termine del perimetro assegnato | Riepilogo, limiti, riferimenti, controlli mancanti, risorse rilasciate e cessazione degli aggiornamenti |

Un rapporto di fase vale anche come periodico. Nessuna attesa di risposta per il lavoro già autorizzato. Se il blocco richiede una decisione, sospendere la parte dipendente. Una pausa dichiarata riporta la condizione di ripresa e sospende i periodici. Non interrompere l'inferenza, riavviare un worker o interrogare l'agente al lavoro per produrre il rapporto. Una futura lettura di stato usa checkpoint e osservazione in sola lettura.

### Modello di messaggio breve

    Per ChatGPT: NIDO · <agente> · <fase> · <stato> · <ora e fuso> · <evento>
    Lavoro: <concluse>/<previste>, <valide nuove>, <riusate>, <non valide>, <restanti>. Ora <unità e replica>.
    Dato: <misura e unità> contro <controllo> · <copertura> · <provvisorio/verificato>.
    Blocco: <nessuno oppure causa e impatto>. Prossimo passo: <azione>.
    Stima: <intervallo o motivo dell'assenza>. Prossimo aggiornamento: <ora>. Rif. <run_id>.

**Esempio inventato, nessuna prova effettuata.**

    Per ChatGPT: NIDO · Astra · P1 · IN CORSO · 10:30 CET · evento 04
    4/7 concluse, 3 valide nuove, 1 riusata, 0 invalide, 3 restanti. C3 in lettura.
    Ultimo dato C2: 15.872 token ripresi su 16.384, origine RAM confermata. C3 ancora senza TTFT.
    Nessun blocco. Segue verifica della provenienza disco e poi C4.
    Durata residua non stimabile finché manca il primo C3. Prossimo aggiornamento 11:00 CET. Rif. ESEMPIO.

## 5 · Come rendere credibile il lavoro in corso

- Il conteggio delle concluse comprende valide nuove, riusate verificate e chiuse con esito negativo o invalido, tutte disgiunte. Un esito valido con prestazione negativa è una valida nuova e si conta una sola volta. Le prove ancora attive o bloccate appartengono alle restanti. Mostrare separatamente la copertura valida. Se cambia il piano, riportare vecchio e nuovo totale, motivo e mandato.
- Per un'operazione lunga leggere l'ultimo progresso durevole, per esempio token elaborati, byte verificati, layer completati o checkpoint pubblicato. Specificare ora e unità. Un processo vivo è distinto dall'avanzamento. Se il contatore è immobile per due finestre, segnalare «avanzamento non osservabile» e verificare in sola lettura senza dichiarare automaticamente un guasto. Un errore noto si comunica subito.
- Stimare il residuo da unità comparabili per taglia, modalità e temperatura dello storage. Separare tempo in coda, avvio, calcolo e verifica. In mancanza di dati comparabili dichiararlo e dare comunque l'ora del prossimo aggiornamento. Evitare percentuali temporali basate sul solo numero di prove.
- Per contenere i costi usare un futuro lettore leggero del registro con orologio indipendente dall'inferenza. Nessuna nuova sessione LLM per un segnale di vita. Salvataggio locale prima dell'invio, numero evento monotono, ultimo progresso distinto dall'ultimo messaggio consegnato. Su errore di rete conservare gli eventi in attesa. Prima di ritentare cercare l'ID sul canale per evitare duplicazioni. Al ripristino inviare una sintesi dei periodici arretrati, preservando blocchi e chiusura. Nessuna nuova prova per ricostruire un messaggio.
- Rapporti brevi e privi di prompt riservati, credenziali, dump, log integrali e percorsi privati. Il registro conserva l'evidenza, il messaggio comunica il risultato. Una comunicazione non autorizza il passaggio a una fase fuori perimetro.

## 6 · Collaudo futuro del protocollo prima della prima GPU

Verifica da proporre con adattatore finto, orologio simulato e destinazione locale senza invio. Nessun collaudo eseguito in questa revisione.

| Scenario | Risultato atteso |
|---|---|
| Prova simulata di 95 minuti | Presa in carico, avanzamenti a 30, 60 e 90 minuti, chiusura a 95, poi silenzio |
| Fine fase al minuto 29 | Rapporto immediato, prossimo periodico circa al minuto 59 |
| Perdita del lock al minuto 7 | Blocco immediato e checkpoint, nessun rilancio |
| Traccia accorciata a 127/128 o turno errato | Esito incompleto, nessun vantaggio dichiarato |
| Variante non attiva o controllo finale assente | Nessuna selezione del candidato |
| Esito equivalente dopo il lock | Riuso tracciato, zero esecuzioni duplicate |
| Riavvio dopo invio con risposta incerta | Riconciliazione dell'ID, nessun doppio messaggio e nessuna doppia prova |
| Canale irraggiungibile, due agenti e passaggio di consegne | Avanzamenti locali conservati, un solo riepilogo al ripristino, responsabilità esplicita |

Prima dell'eventuale incarico R3/R4 dovranno fissare responsabile, canale, permessi di scrittura, limiti e disponibilità del monitor. Finché il meccanismo non è verificato e il mandato non è attivo, nessuna comunicazione automatica è prevista.
