# Colibrì · Buffer circolare degli esperti con predittore attivo

**21 dicembre 2026 · Proposta sperimentale di Raffaele Spezia**  
[Registro del laboratorio](README.md) · [Hardware di riferimento](HARDWARE-IT-EN.md)

[Doppia predizione e apprendimento dagli errori di espulsione](#doppia-predizione-e-apprendimento-dagli-errori-di-espulsione)

[Protezione contro lo sfarfallio a 4 e 8 token](#protezione-contro-lo-sfarfallio-a-4-e-8-token)

## Regola di sostituzione

Prevedere quali esperti verranno chiamati più spesso e quali meno spesso nella **stessa finestra futura**, a partire dal prossimo token. Caricare il più richiesto fra gli assenti e liberare il meno richiesto fra i residenti. Poi abbinare il secondo di ciascuna classifica, il terzo e così via. Il router di Qwen conserva la scelta effettiva degli esperti per ogni token.

| Priorità | Entrante dalla RAM, chiamate previste ↓ | Uscente dalla VRAM, chiamate previste ↑ | Differenza | Decisione |
|---|---:|---:|---:|---|
| 1 | 98 | 0 | +98 | Precarica |
| 2 | 87 | 1 | +86 | Precarica |
| 3 | 76 | 3 | +73 | Precarica |
| 4 | 65 | 5 | +60 | Precarica |
| 5 | 54 | 8 | +46 | Precarica |
| 6 | 12 | 14 | −2 | Ferma gli scambi |

Numeri illustrativi per una sola classe di slot compatibili. Le righe indicano la priorità, indipendentemente da quante copie possono partire insieme. La differenza esprime chiamate attese. Il tempo risparmiato va misurato.

### Come costruire le due classifiche

1. Identificare ogni esperto con la coppia (strato, ID). Congelare una fotografia coerente della residenza e della previsione al token confermato t. Per la prima prova si propone H = 128 token, da t+1 a t+H.
2. Usare per entrambi i gruppi la stessa stima degli accessi futuri. Se la rete v4 restituisce solo un punteggio, verificarne il significato e la confrontabilità. Dichiarare l'eventuale uso di un punteggio come approssimazione della frequenza. La probabilità di almeno un accesso non basta a stabilire quanti accessi ci saranno.
3. Ordinare gli assenti per valore decrescente. Per ciascuno scegliere il residente compatibile rimasto di valore minimo. A parità fra entranti preferire quello atteso prima, fra uscenti preferire quello atteso più tardi. Usare strato e ID per rendere deterministiche le parità residue.
4. Escludere duplicati, slot già riservati e blocchi protetti. Una vittima ancora in lettura può essere designata per il ritiro differito, mantenendo intatti i suoi pesi. Verificare formato, dimensione e allineamento degli slot.
5. Fermarsi in ciascuna classe quando il migliore entrante rimasto vale quanto o meno del peggiore residente disponibile. Proseguire nelle altre classi compatibili. Se si esaurisce il budget di copie o di banda, rinviare le altre coppie e ricalcolare al prossimo piano.

## Come ruota lo spazio libero

L'idea centrale è **caricare B mentre A sta ancora lavorando**. Occorre almeno uno slot libero compatibile, conteggiato nel budget totale di VRAM.

| Momento | Slot 1 | Slot 2 | Azione |
|---|---|---|---|
| Inizio | A in esecuzione | Libero | Riservare lo slot 2 per B |
| Trasferimento | A resta leggibile | Copia di B dalla RAM | Sovrapporre copia e calcolo indipendente quando possibile |
| Pubblicazione | A resta valido per gli utenti esistenti | B pronto | Rendere visibile B solo dopo la sincronizzazione Vulkan |
| Rotazione | A liberabile dopo l'ultimo uso | B può essere in esecuzione | Riciclare lo slot 1 per C |
| Passo successivo | Copia di C | B resta leggibile | Ripetere il ciclo |

Il ruolo di spazio libero passa da uno slot all'altro. Una tabella aggiornata associa gli ID agli slot fisici. B resta nel punto in cui è stato caricato. Se i pesi sono immutabili e la copia in RAM è valida, rilasciare A non richiede una scrittura verso la RAM.

**Condizioni di correttezza**

- Usare un identificatore di generazione per ogni slot. Prima di pubblicare B verificare completamento della copia, visibilità delle scritture e validità del piano.
- Prima del ritiro di A rivalutare la coppia e impedire nuovi riferimenti alla vecchia generazione. Riutilizzare lo spazio soltanto dopo il completamento GPU di tutti i comandi che vi fanno riferimento, compresi quelli già accodati.
- Se la previsione cambia, annullare le prenotazioni revocabili. Lasciare terminare le copie in corso prima di riutilizzare i relativi slot. Se A torna preferibile, mantenerlo e recuperare lo slot speculativo quando è sicuro.
- Se manca spazio, la copia arriva tardi o il predittore non risponde, seguire il percorso ordinario. Nessuna attesa globale introdotta per favorire l'esperimento.

## Prova reale su MI50 e M40

**Ipotesi** — Il buffer può ridurre l'attesa quando la previsione arriva abbastanza presto da sovrapporre il trasferimento al calcolo. Riservare slot riduce però la capienza stabile della cache. Il confronto deve includere questo costo.

| Braccio | Predittore | Memoria degli esperti |
|---|---|---|
| A | v4 su M40, attivo | Sostituzione ordinaria |
| B | Stessa v4, attiva | Slot liberi a rotazione entro lo stesso budget totale |

Mantenere uguali Qwen sulla MI50, build salvo la variante, prompt, contesto, precisione, MTP, seme, riscaldamento, limiti di banda, graduatorie e criteri di ammissione a parità di stato. Se anche la politica di selezione cambia, provarla separatamente o dichiarare che il confronto misura l'effetto combinato.

- Verificare che il predittore invii davvero proposte prima della domanda del router. Per le prime coppie annotare strato, ID, valori, posizione in classifica, esito ed eventuale causa di rifiuto.
- Registrare proposta, inizio e fine trasferimento, pubblicazione, primo uso di B, ultimo uso di A e riuso dello slot. Verificare la sovrapposizione con tempi GPU. Una copia accodata può comunque essere eseguita in serie.
- Misurare copie utili, tardive e inutilizzate, ricariche degli espulsi, byte trasferiti, picco VRAM, attese effettive, token/s e tempo totale fino alla risposta corretta. Controllare qualità e divergenze del routing.
- Con zero copie l'anello non è stato esercitato. Individuare il filtro che ha respinto le coppie. Se si modifica la soglia, usare la stessa modifica per A e B.
- Confermare un eventuale guadagno invertendo l'ordine delle prove. Separare sempre i risultati misurati dall'esempio numerico.

**Stato della nota** — Specifica del meccanismo e del confronto. Nessun guadagno prestazionale è attribuito al buffer in questo documento.

## Variante temporale del buffer circolare

**21 dicembre 2026 · Idea di Raffaele Spezia · Da verificare sulla V4**

Un esperto usato una sola volta fra due token può valere più, nell'immediato, di uno usato dieci volte fra cento token. La variante temporale cerca di conservare il primo ancora per due token e di far arrivare il secondo poco prima che serva. La regola per frequenza descritta sopra resta il controllo sperimentale.

### Due classifiche aggiornate a ogni piano

- **Uscite.** Fra gli esperti residenti compatibili, privilegiare per il ritiro quello il cui prossimo uso è previsto più lontano. Proteggere quelli necessari a breve. A parità di intervallo, ritirare prima il meno richiesto. Se nessun uso è previsto nei prossimi N token, registrare «oltre N o incerto». Non assegnare un istante preciso oltre la finestra osservabile.
- **Ingressi.** Fra gli assenti che possono arrivare in tempo, dare priorità a quelli che serviranno presto e ripetutamente per una parte estesa della finestra. Per ogni candidato stimare primo uso, ultimo uso, numero di richieste e affidabilità, limitatamente ai segnali disponibili. Due accessi molto distanti, da soli, sono un indizio debole di utilità continuativa.
- **Abbinamento.** Accoppiare il primo entrante con il primo uscente compatibile, il secondo con il secondo e così via. Fermarsi quando l'attesa che si prevede di evitare non compensa copia, contesa e rischio di ricaricare l'espulso. Ricalcolare al piano successivo. A segnale temporale poco affidabile mantenere la politica di controllo.

Esempio illustrativo con N = 128 token. A è ancora in uso e la previsione ne colloca il successivo richiamo oltre la finestra. B è atteso fra 4 token, con 35 richieste distribuite fino al token 110. C è atteso fra 2 token una sola volta. Se c'è tempo per la copia, caricare B in uno slot libero mentre A termina. Conservare C per il suo uso imminente. Quando B è pronto e la GPU ha concluso ogni lettura di A, rivalidare la previsione e riciclare lo slot di A. Se A torna necessario, riesaminare lo scambio. Lo slot appena liberato può accogliere il prossimo candidato mentre B è al lavoro.

### Che cosa sa prevedere davvero la V4?

Prima della prova, esaminare obiettivo di addestramento, teste di uscita, pesi disponibili e valori effettivamente trasmessi dal worker. Per ciascun segnale distinguere **uscita nativa**, **stima derivata da verificare** e **dato indisponibile**.

| Segnale desiderato | Verifica richiesta |
|---|---|
| Tempo al prossimo uso | La rete stima il primo accesso oppure soltanto l'utilità complessiva entro un orizzonte? |
| Frequenza futura | Distinguere conteggio atteso, probabilità di almeno un accesso e punteggio di classifica. |
| Persistenza | Verificare se si possono distinguere richieste concentrate all'inizio da richieste distribuite nel tempo. |
| Affidabilità | Confrontare le previsioni con gli accessi reali registrati dopo la decisione, su casi separati dalla calibrazione. |

Se sono disponibili probabilità cumulative coerenti di almeno un accesso entro più orizzonti, la differenza tra due probabilità successive stima la probabilità del primo uso nell'intervallo. Se sono conteggi cumulativi, la differenza stima il numero di accessi nell'intervallo. Nessuna di queste operazioni su semplici punteggi arbitrari fornisce tempi esatti. Una sola classifica aggregata a 128 token non identifica l'ordine degli usi.

### Prova reale dopo la serie in corso

1. Conservare il riferimento validato con V4 attiva sulla M40 e Qwen sulla MI50. Usare due bracci con lo stesso anello, budget di memoria e copie, limiti di banda, modello, prompt completo, parametri di generazione e condizioni iniziali. Cambiare soltanto il criterio di selezione fra frequenza e previsione temporale.
2. Se la V4 consente solo una stima per intervalli, provarla come tale. Se manca qualunque informazione temporale utilizzabile, documentare cosa manca e quali dati servirebbero per aggiungerla. Evitare di attribuire alla V4 una previsione ottenuta leggendo il futuro della traccia.
3. Per ogni scambio registrare previsione e uso reale di entrante e uscente, tempo di copia, pubblicazione, ultimo uso GPU, riuso dello slot e attesa effettiva. Distinguere i casi in cui la risposta finisce prima di completare la finestra di osservazione.
4. Confrontare **espulsi richiamati dalla RAM** entro 8, 32 e 128 token, anche come quota delle espulsioni valutabili. Riportare copie puntuali e utili, copie inutili, traffico, sovrapposizione, tempo alla risposta corretta e token/s. Una riduzione dei richiami è utile se migliora il tempo netto a pari qualità.
5. In una prova separata, valutare una riserva dinamica di slot liberi per formato. Dimensionarla in base alla domanda recente di nuovi esperti e alla latenza reale fino alla disponibilità della copia. Aumentarla in presenza di picchi e ridurla nelle fasi stabili, con limiti di memoria e variazioni graduali. Misurare il costo della minore capacità residente separatamente dal beneficio della classifica temporale.

Restano validi i vincoli di sincronizzazione e integrità del buffer circolare. Il router originale decide sempre quali esperti utilizzare.

## Doppia predizione e apprendimento dagli errori di espulsione

**Proposta di Raffaele Spezia · 21 dicembre 2026 · Da verificare sperimentalmente**

Ogni scambio richiede due previsioni distinte. La prima stima il beneficio di avere B già pronto in VRAM. La seconda stima il costo di perdere A. Il sistema può prevedere correttamente l'arrivo di B e scegliere comunque la vittima sbagliata. Per imparare da questo caso bisogna conservare i due esiti separati.

### 1. Scegliere chi entra e chi esce

| Decisione | Domanda per il predittore | Priorità |
|---|---|---|
| Ingresso di B, ora in RAM | Quando servirà per la prima volta? Quante richieste e quanto riuso sono previsti dopo il caricamento? | Prima gli esperti che possono arrivare in tempo e risparmiare più attesa, considerando frequenza, prossimità e persistenza |
| Uscita di A, ora residente | Dopo l'uso in corso, per quanto tempo resterà inutilizzato? Quanto costerà richiamarlo prima del previsto? | Prima gli esperti con assenza prevista più lunga e basso rischio di ricarica. Proteggere quelli con riuso imminente anche se poco frequente |

La doppia predizione può usare una sola rete e due criteri decisionali. Verificare quali informazioni offre davvero la V4 con i pesi disponibili. Se produce solo una graduatoria aggregata, mantenere la frequenza come riferimento e valutare separatamente il rischio di espulsione stimato dai richiami già osservati. Dichiarare sempre la provenienza di ogni segnale.

1. Al token confermato t, produrre due graduatorie per classe compatibile. Abbinare il primo entrante al primo uscente, il secondo al secondo e così via, senza riutilizzare uno slot nello stesso piano.
2. Quando è possibile stimare i tempi, confrontare attesa evitabile per B, attesa aggiunta per A e costo marginale esposto della copia nella stessa unità. Contare il costo comune una volta per piano. Se il saldo è incerto o sfavorevole, mantenere la configurazione corrente.
3. Caricare B in uno slot libero mentre A termina. Prima del ritiro, verificare nuovamente generazione, domanda e validità del piano. Conservare A se torna urgente. Riciclare lo slot soltanto dopo l'ultimo uso GPU effettivo.
4. Registrare separatamente chi è stato proposto, chi è stato copiato e chi è stato realmente espulso. Una proposta respinta dal limite di banda o da un vincolo di sincronizzazione non costituisce un errore di previsione.

### 2. Attribuire correttamente l'errore

Esempio ipotetico. A è previsto inattivo per almeno 80 token. B è atteso fra 4 token, arriva in tempo e viene utilizzato. A, però, viene richiesto dopo appena 2 token e la GPU deve attenderne la ricarica. La previsione di ingresso è riuscita. La previsione di uscita ha sottostimato il rischio. Al prossimo caso simile occorre proteggere maggiormente A, mantenendo il buon segnale relativo a B.

| Esito osservato | Informazione da conservare |
|---|---|
| B usato in tempo, A assente nell'intervallo osservato | Evidenza favorevole per entrambe le decisioni, da confrontare con il costo totale |
| B usato in tempo, A richiamato presto | Correggere la stima di uscita. Separare il richiamo servito senza attesa dalla ricarica che causa uno stallo |
| B inutilizzato, A assente | Rivedere il beneficio di ingresso di B quando la finestra è completa |
| B inutilizzato, A richiamato presto | Registrare entrambi gli errori una volta per decisione e misurare il danno |
| B richiesto prima che la copia finisca | Verificare anticipo, coda e banda. La domanda di B era reale |
| La risposta termina prima della fine della finestra | Un richiamo osservato resta valido. L'assenza di richiamo fino a quel punto lascia incerto il resto della finestra |

### 3. Imparare dagli errori senza modificare Qwen

**Registro minimo.** Per ciascuno scambio salvare ID del piano, versione del predittore e della politica, strato e ID di A e B, formato, contesto operativo sintetico, previsioni iniziali, token e istante del ritiro effettivo, pubblicazione di B, primo uso di B, primo nuovo accesso ad A, provenienza dei pesi, byte e attesa misurata. Distinguere le espulsioni dell'anello da quelle della cache ordinaria. Usare token confermati per le distanze e tempi GPU per gli stalli.

**Prima versione proposta.** Affiancare alla V4 una tabella leggera e reversibile, aggiornata da uno script senza interrogare altri modelli.

- Per ogni A realmente espulso, misurare il primo riuso a partire dal ritiro. Per ciascun orizzonte di 8, 32 e 128 token, registrare una sola osservazione positiva se il richiamo avviene entro quel limite. Registrare un esito negativo solo dopo avere osservato l'intera finestra senza richiamo. Tenere separati i tre conteggi, evitando di sommarli come tre errori distinti.
- Stimare la frequenza di richiamo precoce per strato, esperto e classe di rischio prevista. Con pochi esempi usare il tasso generale dello strato come riferimento. Per esempio, con r richiami su n esiti valutabili, tasso di riferimento p e peso iniziale k positivo, usare (r + k × p) / (n + k). Fissare k sui dati di sviluppo prima del confronto.
- Aumentare la protezione degli esperti richiamati sistematicamente prima del previsto, soprattutto quando il richiamo comporta attesa. Ridurla con nuove osservazioni favorevoli e far decadere le informazioni vecchie. Limitare la correzione per evitare di rendere un esperto permanentemente inamovibile.
- Applicare la correzione solo ai piani successivi all'osservazione. Salvare la tabella separatamente per versione del modello, formato e politica. Se è assente, incompatibile o peggiora i risultati, tornare alla politica precedente. Restano invariati i pesi di Qwen e della V4.
- Le statistiche raccolte sugli espulsi descrivono le scelte della politica in uso. Per controllare eventuali distorsioni, osservare anche il riuso reale di un piccolo campione di residenti candidati ma trattenuti. Non attribuire loro costi di ricarica mai misurati.

### 4. Prova discriminante per Astra

Confrontare la stessa politica di doppia predizione prima con la correzione disattivata e poi con la correzione appresa. Riutilizzare i dati reali compatibili per inizializzare la tabella. Usare casi di verifica distinti dalla calibrazione e congelare la tabella durante il confronto appaiato. Se la V4 non offre tempi, etichettare esplicitamente la variante come frequenza più rischio storico di espulsione.

Mantenere uguali risorse, anello, limiti di copia, prompt completo, parametri di generazione e condizioni iniziali. Per ogni braccio riportare:

- richiami entro 8, 32 e 128 token con numeratore e denominatore, ricariche effettive dalla RAM e attesa associata;
- espulsioni totali, copie utili e puntuali, copie inutili, traffico e costo di aggiornamento della tabella;
- tempo fino alla risposta corretta, token/s, qualità e variazioni della lunghezza;
- un esempio di scelta cambiata dalla memoria degli errori, con previsione ed esito effettivo, se disponibile.

Il criterio finale è consegnare prima una risposta di pari qualità. Ridurre i richiami semplicemente bloccando le sostituzioni può peggiorare il risultato. Se i campioni valutabili sono insufficienti, riportare il limite senza dichiarare un miglioramento.

## Protezione contro lo sfarfallio a 4 e 8 token

**Proposta sperimentale di Raffaele Spezia · 21 dicembre 2026**

Quando un esperto serve ogni pochi token, espellerlo e ricaricarlo ripetutamente può consumare banda e rallentare la risposta. La proposta è mantenerlo residente finché il riuso resta ravvicinato. La protezione scade da sola quando l'attività si sposta verso altri esperti.

### Regola di permanenza

Identificare l'esperto con la coppia (strato, ID). Usare come orologio i **token confermati** della stessa richiesta. Prima della prova, verificare nel sorgente le protezioni già attive e la loro unità di misura. Un tick interno, un frame GPU, una bozza MTP o un aggiornamento del predittore possono coprire un numero diverso di token. Documentare la relazione effettiva.

- Dopo un utilizzo confermato al token t, proteggere il residente dalle espulsioni ordinarie e predittive per i successivi W token, fino a t + W incluso. Ogni nuovo utilizzo confermato rinnova la scadenza. La sola previsione o una copia in VRAM non rinnovano la protezione.
- Prima della scelta e di nuovo prima del ritiro, escludere le vittime protette. Fra quelle rimaste, dare priorità di uscita a chi resterà inutilizzato più a lungo secondo la migliore stima disponibile. Conservare il criterio di controllo dove il dato temporale manca.
- Se nessuna vittima compatibile è disponibile, rinviare la sostituzione e servire le richieste effettive dal percorso ordinario. Contare le rinunce. Evitare attese artificiali e mantenere sempre le garanzie di sincronizzazione GPU.
- Alla fine della finestra l'esperto torna eleggibile. L'espulsione avviene solo se conviene. Al cambio di richiesta invalidare le scadenze locali, salvo continuità esplicita e verificata del contatore.

**Esempio.** Un esperto viene usato ai token 100, 103 e 109. Con W = 4 il richiamo a 103 rinnova la protezione fino a 107 incluso. Al token 108 può essere scelto come vittima e dover rientrare già a 109. Con W = 8 resta protetto fino a 111, poi il richiamo a 109 estende la scadenza a 117. Il confronto misura se evitare questo rientro compensa lo spazio sottratto agli altri esperti.

### Confronto reale

| Braccio | Regola aggiuntiva | Domanda |
|---|---|---|
| R | Nessuna, configurazione validata | Quanto sfarfallio rimane con i controlli esistenti? |
| P4 | Permanenza rinnovabile di 4 token | Quanti rientri immediati e quanta attesa evitiamo? |
| P8 | Permanenza rinnovabile di 8 token | Il guadagno sui rientri fra 5 e 8 token compensa la minore flessibilità? |

Verificare che P4 e P8 producano decisioni realmente diverse. Se una regola di sola recenza già presente copre entrambe le finestre, isolare quel parametro nella copia sperimentale e confrontare le durate equivalenti. Conservare il riferimento originale e tutte le protezioni dei lettori GPU. Se la recenza non è separabile dalla sicurezza, segnalare il limite prima di trarre conclusioni.

Mantenere uguali V4 attiva sulla M40, Qwen sulla MI50, capacità dell'anello, memoria totale, graduatorie, limiti di copia, prompt completo, campionamento e condizioni iniziali. Riutilizzare il controllo se compatibile. Usare un caso con rientri rapidi già osservati e automatizzare le misure.

1. Per ogni espulsione effettiva, registrare ultimo uso confermato, istante del ritiro, primo richiamo successivo ed eventuale ricarica. Distinguere distanza fra due usi e distanza fra espulsione e richiamo. Contare separatamente i richiami entro 1–4 e 5–8 token dal ritiro. I casi a fine risposta senza osservazione sufficiente restano indeterminati.
2. Riportare conteggi assoluti, richiami per 1.000 token e quota sulle espulsioni valutabili. Separare espulsioni ordinarie e predittive. Misurare slot protetti, rinunce per mancanza di vittime, byte trasferiti, attese GPU, copie utili, tempo alla risposta corretta e token/s.
3. Controllare se proteggere un esperto ha semplicemente spostato le ricariche su altri. Scegliere la finestra più breve che conserva il miglior risultato effettivo a pari qualità. Se nessuna migliora il tempo netto, mantenere il riferimento.

**Estensione separata.** Dopo il confronto fisso, se gli stessi esperti continuano a uscire e rientrare, usare la memoria degli errori per estendere selettivamente la protezione da 4 a 8 token. Ridurla quando i richiami precoci cessano. Registrare quali decisioni cambiano. Tenere separato il contributo di questo adattamento da quello delle finestre fisse.
