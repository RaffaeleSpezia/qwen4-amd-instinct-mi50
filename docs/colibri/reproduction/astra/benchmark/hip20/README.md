# HIP gfx906 · spazio HBM e tempo di decode

Questo lotto parte dal controllo HIP a vocabolario MTP intero del [verbale](../mtp-on-verbale/completo/) e dalla [fixture di residenza](../../fixture/inventario-hbm/). Ogni directory contiene gli argomenti Docker, le destinazioni dei mount e le impronte del binario e del log originale. Sostituire ogni variabile MOUNT con il file o la directory corrispondente della ricetta di controllo, usando una directory RAM nuova e la stessa mappa esperti. Il servizio operativo deve avere rilasciato la GPU e il lock. Usare il digest immagine registrato e una sola MI50.

La fixture usa i 15 token originali e una continuazione imposta. Il numero di righe di lavoro del prefill determina la dimensione del blocco elaborato per volta. Il contesto richiesto è sempre 262.144 e la KV FP16 è mappata in RAM. La testa MTP è disabilitata nella fixture. Le prove a risposta libera usano la testa MTP originale Q8_0 in HBM, il vocabolario completo e terminano allo stop naturale.

Il comando della fixture profilata avvia rocprofv3 nella stessa immagine isolata. I CSV compressi conservano gli eventi originali. La telemetria host campiona ogni 0,65 secondi. Il tempo di attesa CPU per il dispositivo comprende le operazioni GPU in corso. Il traffico osservato dalle API di copia esclude le letture dirette della RAM mappata da parte dei kernel. Le misure sulla fixture servono ad attribuire i costi del passo e non costituiscono velocità di risposta.

Per verificare le fixture, eseguire `python3 verifica-tf.py CONTROL CANDIDATE TIPI.json` in una copia di lavoro, materializzando prima gli array identici indicati in `provenienza.json`. Usare `fixture/inventario-hbm/hip` come CONTROL e il relativo inventario dei tipi. Per ricostruire la velocità dal testo ricevuto usare lo [script dei token visibili](../mtp-on-verbale/velocita.py) con il tokenizer originale.

Il primo passo di decode profilato ha avuto 48 dispatch di staging. Il profilo indica il tempo GPU di ciascun kernel, l’unione degli intervalli GPU e le sincronizzazioni host osservate nella finestra. Per ripetere l’analisi sui CSV compressi usare `python3 profilo.py HIP20-PROF`. Il riepilogo calcola anche i byte utili degli esperti mancanti dalle rotte effettive e dalle dimensioni dei pesi del layer. Questa è una stima del payload richiesto, distinta dai byte fisici sul bus.

Per il turno a generazione libera, preparare la directory RAM con `request.json` e la mappa iniziale come `esperti.usage`. Il client di raccolta è lo [stesso client MTP](../mtp-on-verbale/client.py) e il registro [identifica i pesi](../../pesi.json). Esportare i valori di `MOUNT_n` indicati da `mount_destinations` nella ricetta ed eventualmente `LOCAL_AUTH_ENV` per il servizio locale. Eseguire `python3 ripeti.py DIRECTORY/recipe.json`. Il container usa l'identità operativa locale, senza rete esterna. Il PC terzo deve disporre dei driver, del runner corrispondente e delle dipendenze documentate. La ricostruzione e la verifica su hardware terzo restano da eseguire.

Con MTP accesa, HIP usa 6.788 posti per gli esperti principali e 512 posti separati per la testa Q8_0. Il singolo verbale con la cache iniziale più ampia passa da 7,17 a 7,69 token nativi/s visibili. Il testo coincide byte per byte con il precedente, compreso il riferimento inventato alla «nuova sede». La candidata fallisce il criterio di fedeltà. Il campione comprende una risposta per configurazione e non misura una distribuzione fra compiti.

Il confronto conclusivo usa esattamente la stessa maschera iniziale sui due backend (6.788 esperti principali, 21.269.708.800 byte utili). La mappa Vulkan rompe i pari merito della frequenza per riprodurre le scelte HIP; le promozioni sono disabilitate. Una richiesta per backend, primo turno su processo fresco, stessa richiesta grezza e stessa testa originale. HIP ha generato 7,69 token/s visibili e Vulkan 6,88. Il primo testo visibile arriva dopo 64,72 s su HIP e 39,16 s su Vulkan. I due testi hanno lunghezze differenti e falliscono la fedeltà alla fonte. Il profilo Vulkan operativo con 7.671 posti resta un riferimento distinto (15,40 mediana su cinque). Non esiste una risposta corretta cronometrata sul verbale in questo lotto.

## Diagnosi MTP sul testo visibile

Una domanda nuova chiede se la fonte dimostri che sia cambiata la sala. Conserviamo il verbale errato come controesempio. La domanda diretta riceve una risposta corretta: la sede precedente è indeterminata. Sono trascorsi 770,00 s prima del testo visibile e 827,54 s fino alla risposta completa, con 3.899 token complessivi e le impostazioni di ragionamento originali. Nel risultato grezzo il client eredita l'etichetta «val-verbale»; la richiesta integrale e la valutazione identificano il caso effettivo.

I primi due tentativi di strumentazione si fermano al controllo del backend, prima del caricamento. Nel terzo, una patch del solo lanciatore sperimentale inserisce rocprofv3 al momento di avviare il binario già riconosciuto dal server. La risposta termina spontaneamente. La chiusura del servizio interrompe la scrittura finale del CSV del profiler. Abbiamo recuperato i record persistiti prima della chiusura: ogni riga completa del CSV nativo è stata confrontata con il buffer binario; nomi e identificativi corrispondono. Il pacchetto contiene i record kernel dell'intero processo, i nomi, i record di copia esplicita persistiti, le impronte e lo script di recupero per ROCm 6.3.3. I record kernel coprono la risposta visibile. Per le copie esplicite manca la copertura verificata della coda finale. I buffer nativi con identificativi locali restano in archivio sul banco. I CSV normalizzati sono divisi in parti gzip con hash del file ricomposto.

Per ricalcolare il profilo nella copia pubblicata usare `python3 profilo-turno.py HIP20-MTP-STAGING-R2`. Per ricalcolare tutte le verifiche di questo lotto in una directory temporanea usare `python3 verifica-lotto.py ASTRA TOKENIZER_JSON`. La statistica di velocità del turno profilato comprende l'overhead della strumentazione e riguarda un prompt diverso dal confronto HIP/Vulkan.

## A/B del kernel QSA sul modello

Il controllo e la candidata usano la stessa domanda diretta, la stessa cache iniziale, il medesimo campionamento e lo stesso profiler per il calcolo e le copie. I 3.899 ID generati e il testo finale coincidono. In entrambe le configurazioni la risposta distingue la sala indicata dalla fonte dalla sede precedente, sconosciuta. L'esecuzione di una sola domanda non stabilisce un guadagno medio su altri compiti.

| Misura a processo pronto | HIP controllo | HIP + QSA cooperativo |
|---|---:|---:|
| Token nativi/s visibili | 4,74 | 6,21 |
| Intervalli visibili | 271 | 271 |
| Durata del testo visibile | 57,19 s | 43,62 s |
| TTFT incluso ragionamento | 45,35 s | 46,45 s |
| Primo testo visibile | 770,00 s | 643,87 s |
| Risposta corretta completa | 827,54 s | 687,66 s |

Il contesto è 262.144 e la KV FP16 resta in RAM. La GPU esegue sia il modello principale sia la testa MTP Q8_0. Le letture fisiche del processo nella richiesta sono zero. Il caso del verbale si conclude sotto la soglia QSA e conserva il controesempio conosciuto. I profili operativi restano Qwen4 su llama.cpp e Flash su Vulkan.

Nel secondo turno il processo ha potuto terminare l'esportazione del profiler dopo la risposta. Il pacchetto contiene tutti i record normalizzati della traccia nativa esportata. Per ricostruire il CSV kernel usare `python3 trace_delta.py HIP20-QSA-ATTIVO NUOVO_FILE.csv`. Il codice verifica l'identità SHA256 della ricostruzione. Le differenze di tempo fra spegnimenti sono esterne al cronometro della risposta.

Sul testo visibile i 1.839 dispatch del nuovo kernel riducono la spesa QSA da 61,95 a 1,20 ms per intervallo nativo. Il throughput visibile cresce del 31,1%. Il costo residuo prevalente misurato è lo staging degli esperti (48,77 ms/intervallo), seguito dalle proiezioni dense float (38,08 ms). Alla velocità di 20 token/s il tempo totale disponibile è 50 ms/intervallo. I dati si riferiscono a questa domanda sotto profiler e non stabiliscono un tetto fisico generale. La decisione è conservare la patch nel banco HIP; manca una serie di cinque risposte corrette al target. I profili operativi mantengono le ricette precedenti.

**English.** The isolated gfx906 kernel cut QSA scoring from 61.95 to 1.20 ms per visible interval on the matched profiled source-grounding question. All 3,899 generated token IDs matched. Visible throughput rose from 4.74 to 6.21 tokens/s. The working Vulkan service and the llama.cpp profile were preserved. To verify the bundle offline, run `python3 verifica-lotto.py ASTRA TOKENIZER_JSON` with the original tokenizer.
