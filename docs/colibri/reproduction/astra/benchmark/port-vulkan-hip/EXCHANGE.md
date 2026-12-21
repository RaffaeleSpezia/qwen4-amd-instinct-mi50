# Gestione degli esperti fra HBM e RAM su HIP

La prima variante conservava una copia GPU-accessibile di ogni esperto in GTT. Nel controllo PORT-TF-01 ha allocato 71,73 GiB. La protezione ha interrotto il container dopo otto pagine di swap scritte sull'host. L'origine delle pagine resta indeterminata. Sono archiviati il tentativo e le uscite incomplete.

La variante `COLI_HIP_FLASH_TIER=exchange` associa a ciascuna delle tre taglie di esperti 16 posti liberi in HBM e 16 in RAM. Per promuovere un esperto copia gate, up e down nel posto HBM libero e salva le tre matrici della vittima nel posto RAM libero. Le vecchie associazioni restano valide per il router finché entrambe le copie terminano. L'evento HIP autorizza l'aggiornamento delle tabelle. I posti liberati diventano disponibili per lo scambio successivo. Questo consuma banda in entrambi i sensi. La sostituzione avviene entro la stessa classe fisica. Il port mantiene il ranking e il margine di ammissione del servizio, con 48 posti HBM di lavoro. Vulkan può anche assegnare un posto di classe più grande.

Il prefill usa gli indirizzi GPU della RAM mappata. La fusione delle copie richiede adiacenza fisica nella medesima allocazione GTT e adiacenza nella destinazione. Gli istanti di misura sono fine prefill, primo delimitatore di testo visibile e fine turno. I contatori `flash-exchange` coprono i payload delle copie richieste nelle due direzioni, comprese quelle ancora in volo. I contatori `flash-turn` coprono i kernel strumentati di staging. Le letture dirette della down e della KV non sono incluse nel loro conteggio dei byte.

## Verifiche

La fixture A/B/A su MI50 ha verificato per ogni formato tre scambi e dodici confronti binari di sorgenti e destinazioni. Gli stride reali sono 3.072.000, 3.584.000 e 3.993.600 byte. Il profilo GPU separato conserva i tempi per kernel nei tre CSV in `fixture`. Sono misure di singoli dispatch sulla fixture.

Nel controllo PORT-TF-02 il pool dei pesi era di 53.601.177.600 byte. All'avvio risultavano 7.533 esperti residenti e 17.043 indirizzabili dalla GPU nella RAM. Sono stati richiesti 172.134.400 byte in ciascun senso. A fine strumento risultavano 36 scambi completati e 16 in volo. Nei due passi teacher-forced da 15 e 1 token, i quattro array completi di routing, uscite dei layer, stato finale e logit coincidono per SHA-256 con la fixture di riferimento. Il modello non ha letto byte fisici nei due passi. Il controllo usa il modello principale e MTP spenta. Non misura token/s di testo visibile.

L'indice `exchange-id.json` contiene le impronte del binario e degli oggetti utilizzati. Applicare la serie 00–05 per la variante con backing completo, poi 06a–07 per ricostruire la variante compatta. L'ambiente è quello di `RIPRODUCI.md`. Il rollback consiste nel terminare il processo di laboratorio e selezionare il profilo Vulkan documentato nel manuale operativo.
