# Colibrì · Buffer circolare degli esperti con predittore attivo

**21 dicembre 2026 · Proposta sperimentale di Raffaele Spezia**  
[Registro del laboratorio](README.md) · [Hardware di riferimento](HARDWARE-IT-EN.md)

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
