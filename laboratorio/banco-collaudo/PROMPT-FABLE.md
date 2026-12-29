# Fable · MI50-REV03 · Screening Magazzino e banco permanente

Fable, prosegui autonomamente il lavoro già avviato sul Supermicro. L'obiettivo immediato è confrontare sei configurazioni sullo stesso caso in pochi passaggi, mantenendo i pesi in RAM. L'obiettivo permanente è integrare questo metodo nella pipeline di auto-ottimizzazione, così che ogni modifica futura possa essere misurata e confrontata con il proprio controllo.

## Ordine di lavoro

1. Leggi il diario e verifica processi, lock, prove concluse e campagna in corso. Conserva la fase 1, gli hash verificati e la regressione già osservata del 4,3% con tutto in VRAM. Lascia terminare la prova attiva. Al primo confine utile passa allo screening al posto dei 18 passaggi completi. Recupera i risultati già equivalenti, senza rilanciare o duplicare il lavoro di altri agenti.
2. Usa il percorso di replay esistente se è adatto. Realizza prima il minimo necessario per misurare i sei bracci. Comunica subito la tabella e la decisione per ciascun braccio. Completa poi il banco permanente e le repliche selezionate senza attendere un nuovo ordine.
3. Lavora in un checkout isolato, rispettando quote, risorse, servizi e lock. Nessun cambio in produzione, ai driver host o ai servizi. Nessun invio al manutentore. Se una fase è bloccata, registra il motivo e continua le parti indipendenti.

## Riferimento immutabile

Repository `RaffaeleSpezia/qwen4-amd-instinct-mi50`, branch `revisione-colibri-mi50`. Consulta [dossier e protocollo](../../dossier-mi50/README.md), [configurazione e SHA-256](../../dossier-mi50/prove/build.json), [richieste](../../dossier-mi50/prove/richieste.json) e [misure storiche](../../dossier-mi50/prove/misure.json). Snapshot iniziale `7543dd898ef466140e735d4ce14105b4bbb4d488`.

- Una MI50 32 GiB, Vulkan RADV, M40 esclusa. Registra driver, build, affinità, NUMA e clock effettivi. Fissa gli SHA di main e dev di JustVugg/colibri. Scegli un'unica base per la matrice, preferibilmente main aggiornato. Verifica le differenze su dev senza mescolare revisioni nello stesso confronto.
- Qwen3.8-Flash-Next GGUF UD-Q4_K_XL, revisione `f5d175de2cf7f720d45d6064019a81fcf056e986`, testa MTP originale Q8_0, fino a tre bozze adattive, contesto 262144, KV FP16 e indici QSA in RAM. Pool da 24576 esperti, mappa iniziale da 7671 posti HBM, massimo 32 promozioni per forward, geometria storica 16/2/32 dove applicabile. Temperatura 1, top-p 0,95, top-k 20, seed 42, effort high, compattazione disattivata. Verifica la resa effettiva del template e i parametri del motore.
- Riusa la verifica SHA dei quattro shard, della testa e del tokenizer finché l'identità dei file verificati è affidabile e invariata. Invalida solo le verifiche interessate dalle modifiche. I digest storici di binari e shader documentano la provenienza. Registra quelli delle nuove build separatamente.

## Un solo caso per la prima selezione

Usa esclusivamente `it-magazzino`, senza gli altri cinque prompt. La richiesta è «Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35. Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo.» Risultato atteso 278.

Recupera dal laboratorio o da [suite-base.tar.gz](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/suite-base.tar.gz) il file `it-magazzino/tokens.tsv`. Controlla il digest dell'archivio in build.json. Estrai la terza colonna in ordine. Sono **422 ID di uscita** inclusi i token di ragionamento, oltre al prompt. Verifica SHA-256 di `json.dumps(ids).encode()` con Python standard, atteso `48bd13f56377d285d96221730fcae70ee44519ddf2494c111f766f1cccdf59d7`. Non ricostruire gli ID dal solo testo visibile.

Riproduci lo stesso prefisso e la stessa sequenza di ID in tutti i bracci. Separa prefill e replay. Mantieni identici i gruppi di verifica MTP e le bozze quando la traccia lo consente. Verifica con contatori quanti passi a quattro righe, promozioni, riusi e chiamate dei kernel interessati avvengono davvero. Registra rotte e divergenze. A parità di token la sequenza interna può cambiare.

Se il replay seriale salta un percorso, contrassegnalo come non esercitato. Usa prima una traccia reale multiriga o un breve controllo naturale sullo stesso Magazzino. Non bocciare una patch che il banco non ha eseguito. La risposta imposta non certifica la qualità. Confronta uscite numeriche e logit rispetto al controllo su ingressi uguali, segnala differenze, NaN e divergenze di routing. Verifica 278 e i passaggi nella generazione libera.

## Matrice dei sei bracci

| ID | Configurazione | Confronto |
|---|---|---|
| A | Colibrì upstream pulito, parametri comuni supportati | Riferimento per l'utente del progetto |
| B | Stessa revisione, prerequisiti comuni e configurazione del laboratorio, tre modifiche disattivate | Controllo tecnico |
| C | B con sola Q51-WAVE32 | C contro B |
| D | B con solo riuso dei tre buffer gate/up/down | D contro B |
| E | B con solo calcolo anticipato O021 integrato in O024, esclusa O022 | E contro B |
| F | Migliore combinazione compatibile individuata dopo C, D ed E | F contro B, miglior singolo e A |

Verifica le funzionalità già integrate upstream. Se A e B coincidono riusa la misura dimostrando l'equivalenza. Se F replica un singolo braccio dichiaralo senza rieseguirlo. Quando una modifica richiede un prerequisito assente in B, aggiungi il controllo abbinato indispensabile e distinguilo nella tabella. Registra flag e conteggi di attivazione. Conserva la regressione di E in HBM come limite anche se Magazzino migliora.

## Pesi sempre in RAM

- Una sola preparazione del modello per campagna. Preferisci un processo persistente per i bracci compatibili, pesi immutabili condivisi, pipeline Vulkan preparate prima del cronometro e flag indipendenti. Mantieni A realmente pulito. Misura il costo del banco con tutte le opzioni spente.
- Se servono eseguibili diversi, conserva un unico backing dei file tramite mapping in sola lettura e page cache condivisa, oppure un pool condiviso già supportato. Evita copie private integrali, doppio caricamento, pressione eccessiva sulla RAM e svuotamento delle cache di sistema. Una mappatura aperta da sola non garantisce la residenza.
- Prima della serie verifica MemAvailable, margine per KV, pool, buffer e sistema. Controlla pagine residenti dove possibile, letture fisiche del processo e del dispositivo, major fault, swap e page-out anche durante i cambi. Obiettivo zero riletture fisiche dei pesi dopo il primo caricamento. Se non è sostenibile, riporta il motivo e separa le misure contaminate. Non forzare il blocco di tutta la RAM.
- A ogni cambio attendi il completamento GPU e svuota le code del caricatore. Ripristina la stessa mappa esperti con verifica del digest, contenuto valido degli slot, metadati di sostituzione, KV logica, MTP, RNG, sampler e contatori. Riusa le allocazioni compatibili. Trasferisci soltanto ciò che serve a ristabilire lo stato iniziale. Ripeti il controllo B dopo un cambio per escludere effetti residui.
- Cronometra separatamente lettura iniziale, preparazione, cambio braccio, ripristino, prefill, replay e fine sincronizzata. Riporta anche la durata totale reale della campagna e i byte fisici riletti. Non attribuire al modello il risparmio ottenuto dal banco.

## Risultato immediato e selezione

Per ogni braccio riporta tempo di replay, numero di posizioni effettivamente elaborate, tempo per posizione, variazione percentuale rispetto al controllo, attesa CPU, tempo GPU, copie RAM–VRAM, byte PCIe, hit HBM, promozioni, errori numerici e copertura del percorso. Distingui grandezze misurate, stimate e indisponibili. Evita di sommare intervalli sovrapposti. La velocità del replay non equivale ai token/s visibili.

Usa come indicatore primario il tempo a parete sincronizzato a lavoro equivalente. Risparmio percentuale = 100 × (tempo controllo − tempo variante) / tempo controllo. Stima il rumore con le ripetizioni del controllo. Ripeti brevemente Magazzino se il vantaggio è vicino alla variabilità. Se il segnale resta dubbio, indica quale test mirato può chiarirlo.

Comunica la tabella appena pronta. Passa alla suite completa soltanto con il controllo pertinente e le modifiche o combinazioni che mostrano un vantaggio credibile e superano i controlli di correttezza. Se nessuna supera la selezione, documenta l'esito senza avviare le 18 esecuzioni. Per le candidate usa mele separato, cinque prompt a caldo, tre coppie alternate, generazione naturale, fedeltà del verbale, sei casi Python, TTFT, primo testo, decode totale, token/s visibili e dispersione. Mantieni distinti i risultati storici a processo nuovo e quelli del banco persistente.

## Strumento permanente della pipeline

Integra il banco nel ciclo esistente di misura, modifica, confronto, selezione, replica e ripristino. Mantieni il motore del banco indipendente dalle tre modifiche. Usa un adattatore Colibrì e manifesti versionati per modello, casi, bracci, dipendenze, flag, reset, metriche e criteri di selezione. Una nuova variante deve potersi aggiungere senza riscrivere il coordinatore.

Consegna nel branch di revisione sotto `laboratorio/banco-collaudo/` codice, configurazione dei sei bracci, istruzioni italiane con comandi realmente eseguiti, test e report JSON/CSV/Markdown. Conserva il prompt. Mantieni fuori dal dossier dati di lavoro, log sensibili e artefatti pesanti. Registra gli hash e i percorsi relativi delle prove. Nessun peso o segreto nel repository.

Prevedi checkpoint per braccio, ripresa dopo interruzione, invalidazione dei risultati incompatibili e ripristino del controllo in caso di errore. Verifica il reset con B → variante → B, il rilevamento di un percorso inattivo, il riuso dei risultati validi e la ripresa. Esegui una prova reale dell'integrazione riutilizzando questa campagna. Aggiorna il diario, indica cosa funziona davvero, cosa resta aperto e comunica commit e posizione dei risultati. Nessuna promozione automatica in produzione.
