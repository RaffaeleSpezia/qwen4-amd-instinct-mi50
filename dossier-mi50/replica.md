# Provenienza e replica

[Indice](README.md) · [Dati e limiti per intervento](modifiche.md)

## 1. Verifica senza GPU

Dalla radice del dossier, con Python 3 e senza il flag di ottimizzazione `-O`, eseguire `python3 prove/verifica.py`. Il programma verifica corrispondenza delle impronte, conteggi, velocità e giudizi registrati. L'uscita attesa per mediana, minimo, aggregata e casi fedeli è

```text
base mediana, minimo, aggregata, fedeli 15.09 13.89 14.98 4
wave mediana, minimo, aggregata, fedeli 16.05 14.97 15.73 4
```

[misure.json](prove/misure.json) deriva dagli archivi suite-base e suite-wave. Per ogni turno conserva tempi, numero di token, giudizio, SHA-256 dei byte della risposta e della lista degli ID, serializzata con Python json.dumps standard. [suite.json](prove/suite.json) e [casi.csv](prove/casi.csv) sono i prospetti originali. [build.json](prove/build.json) contiene le impronte delle due raccolte, dei pesi, dell'immagine, del tokenizer, della mappa, del binario e degli shader. Lo script confronta gli estratti. Non esegue codice generato né rivaluta semanticamente le risposte.

## 2. Replica del confronto Q51

Gli originali sono nella [raccolta fissata al commit fa21391](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/reproduction/astra), in particolare nella [cartella del confronto](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32). Per una replica integrale servono accesso a questi artefatti, pesi originali, tokenizer, SDK Vulkan, toolchain compatibile e hardware wave64. L'immagine locale è identificata dal digest. Non è allegata. Il dossier può essere letto autonomamente.

1. Recuperare la revisione [Colibrì 3f367b9](https://github.com/JustVugg/colibri/tree/3f367b9bd0b426db1856948c0df94219e1b1a0b7). Seguire [RIPRODUZIONE.md](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/reproduction/astra/RIPRODUZIONE.md) e [series.json](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/reproduction/astra/series.json) per ricostruire gli alberi vulkan-stage-misto, vulkan-stage-gu e vulkan-ordine-tile. Il riferimento storico contiene già modifiche locali.
2. Partire da vulkan-ordine-tile, applicare [01-wave32.patch](patch/01-wave32.patch) soltanto alla variante. Usare il build.sh della cartella del confronto, che applica già il diff col nome wave32.patch. Non applicarlo due volte. Il compilatore glslc usa Vulkan 1.2 e COLI_FLASH_TILE_DOWN_ORDER. Verificare le impronte dei due SPIR-V nel file build.json.
3. Preparare gli input seguendo [la prova a quattro posizioni](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/reproduction/astra/benchmark/vulkan-r4-fetch8). Eseguire fixture.sh dalla cartella del confronto in una directory risultati vuota. Richiedere uguaglianza di tutte le uscite e verificare la collocazione degli esperti.
4. Per il modello intero usare replay-suite.py e le ricette nei due archivi secondo il README del confronto. Separare processi e directory di uscita. Verificare le sei richieste con [richieste.json](prove/richieste.json). Registrare anche i token di ragionamento e ripetere la verifica di fedeltà sui nuovi testi. Per il ricontrollo integrale degli originali usare verifica.py della raccolta con il tokenizer originale.

Il controllo locale `git apply --check` della patch Q51 è riuscito su [chain_moe.comp di dev](https://github.com/JustVugg/colibri/blob/db94e336f967309e16c40a5bfccea81757460bfb/c/shaders/chain_moe.comp) alla revisione `db94e336f967309e16c40a5bfccea81757460bfb`. Conferma il contesto testuale. Nella revisione del 30 dicembre il port con la geometria richiesta compila su main. I file interessati coincidono con dev. Rimane da verificare il modello completo con le modifiche su upstream.

## 3. Provenienza del riuso

[02-riuso.patch](patch/02-riuso.patch) è la copia del file `patches/c1b5dc8935aac741f5c23e3d0e133cfe306584ba.patch`, ottavo elemento della serie vulkan-ordine-tile. Non applicarlo sopra l'intera serie. Sulla revisione di partenza indicata sopra sono stati applicati in ordine i primi otto diff limitatamente ai tre file interessati. Gli identificativi Git dei risultati corrispondono alle destinazioni nel diff.

| File sotto c/ | Git blob dopo l'ottavo diff |
|---|---|
| backend_vulkan.c | 1aa097b449e5177167a92925f0c0f3632ce55369 |
| backend_vulkan.h | f5405b90c0dbe7b31453dcacc7ece7c6536d1a87 |
| vk_tier.c | 851343178a06e57edc243145046061c666dce49a |

Le misure storiche provengono dal registro C01/C02 del 20 dicembre. Per ricostruire un confronto isolato occorre preparare due build identiche salvo il riuso e controllare formati, copie fallite, chiusura con coda pendente e assenza di lettori GPU prima del riciclo. L'applicazione testuale dei diff non dimostra questi requisiti.

## 4. Prove ancora aperte

I dati sul calcolo anticipato sono trascritti dai consuntivi del 24 dicembre, O021 ore 10:20, O022 ore 10:26 e O024 ore 10:42 italiane. Le misure CPU provengono da O013 e O017. I controlli R1/R2 sono quelli riesaminati il 23 dicembre. Il 30 dicembre sono stati recuperati la [serie originale](../revisione-mi50-rev03/01-patch/) e i [diff per main e dev](../revisione-mi50-rev03/02-nuova-base/). La patch 03 usa nomi src/ relativi alla copia di laboratorio. Richiede lo staging locale vulkan-stage-misto. Usare anche il [diff shader](patch/03-stage-split.patch) su chain_flash_q8_stage.comp con COLI_FLASH_STAGE_SPLIT per produrre chain_flash_split_stage.spv. Il diff lato host O024 incorpora già la logica O020, quindi evitare di applicare anche vk_chain-split.patch. Per il port Q51 occorre anche il diff della geometria. Le build della base locale e di O024 sono risultate identiche ai rispettivi originali. I percorsi di laboratorio negli script archiviati sono segnaposto.

Per una nuova prova alternare più volte controllo e variante sulla stessa macchina. Mantenere fissi pesi, mapping, limiti di promozione, CPU, affinità, memoria e sampler. Prima imporre le stesse rotte e gli stessi token per misurare il costo meccanico, poi lasciare terminare le risposte naturali. Pubblicare distribuzione delle differenze appaiate, fedeltà, token accettati per passo, byte sul bus e tempi separati di attesa e lavoro GPU. Per una proposta upstream servono inoltre build pulita e test previsti dalle [regole di contribuzione](https://github.com/JustVugg/colibri/blob/dev/CONTRIBUTING.md).

## 5. Ricalcolo REV03

Dal checkout completo del ramo di collaudo eseguire `python3 dossier-mi50/prove/verifica-rev03.py`. Il programma legge le 12 sessioni e la prova A. Controlla anche la corrispondenza fra i quattro casi escluso Magazzino e il precedente aggregato. I risultati rettificati e le limitazioni sono in [rev03.md](rev03.md).
