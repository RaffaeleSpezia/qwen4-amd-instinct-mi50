# Usare Qwen4 e Flash sulla MI50

## Avvio rapido

Dal terminale del server, con l’utente del banco, esegui `mi50-profili stato`. Quando la MI50 è libera scegli un solo profilo. Salva questo esempio in `domanda.json`. È la domanda dello smoke test, con l’alias del modello lasciato al comando.

```json
{"messages":[{"role":"user","content":"In officina ci sono 8 scatole contenenti 7 rondelle ciascuna. Ne vengono usate 9. Spiega il conto e indica quante rondelle restano."}],"stream":true,"stream_options":{"include_usage":true}}
```

| Azione | Qwen4 · gateway esistente | Flash · server nativo Colibrì |
|---|---|---|
| Avviare | `mi50-profili qwen4 start < domanda.json` | `mi50-profili flash start` |
| Chiedere | `mi50-profili qwen4 chat < domanda.json` | `mi50-profili flash chat < domanda.json` |
| Scaricare il modello | `mi50-profili qwen4 stop` | `mi50-profili flash stop` |

L’avvio di Qwen4 **esegue già la prima domanda**. Per Flash attendi **Flash pronto. Shader wave32. Contesto 262144.** e poi esegui il comando di chat. Entrambi leggono da stdin una richiesta OpenAI Chat Completions e scrivono la risposta su stdout. Con `stream: true`, il testo visibile è in `choices[].delta.content` negli eventi `data:`. Il comando gestisce l’autenticazione locale. Un client già configurato sul gateway può selezionare l’alias Qwen4. L’interfaccia collaudata per Flash è il CLI collegato al suo server locale indipendente. La scelta del profilo è manuale.

## Ambiente e profili installati

Supermicro con due Xeon E5-2620 v2, 12 core fisici e 24 thread totali, circa 169 GiB RAM e una MI50 gfx906 da 32 GiB. Servono il launcher installato, i pesi locali, il runtime Vulkan, Docker e i servizi del banco. Le due ricette usano la KV FP16 in RAM. La M40 resta disponibile.

| Modello e revisione GGUF | Alias | Ricetta |
|---|---|---|
| SC117/Qwen4-35B-A3B-abliterated-UD-GGUF · `e37cb4dd` | `qwen4-35b-a3b-abliterated` | llama.cpp Vulkan, UD-Q4_K_M in due shard, contesto 1.048.576, KV mappata, MTP disattivata |
| unsloth/Qwen3.8-Flash-Next-GGUF · `f5d175de` | `qwen3.8-flash-next-colibri` | Colibrì RADV 26.3.2, UD-Q4_K_XL in quattro shard, contesto 262.144, testa MTP Q8_0, fino a tre bozze con profondità adattiva |

Flash usa la mappa italiana, 7.671 posti effettivi per gli esperti principali e un budget di 26 GiB. La ricetta combina staging gate/up Q8/Q5_1 e ordine dei tile della proiezione down. Le revisioni complete, le impronte e i parametri di avvio sono archiviati. [Profili e revisioni][profili] · [Ambiente Flash][env] · [Manifest di riproducibilità][manifest]

### Shader operativo di Flash

`mi50-profili flash start` avvia **wave32**. La MI50 usa wave64: lo shader elabora due righe Q5_1 per wave. Il launcher controlla l’impronta del modulo prima di montarlo. In `mi50-profili stato` verifica `flash.stato` uguale a `ok` e `flash.shader` uguale a `wave32`.

Per tornare allo shader precedente, esegui `mi50-profili flash stop`, attendi lo scaricamento e poi esegui `mi50-profili flash start --shader tile-down`. Lo stato mostrerà `tile-down`. Questa scelta vale per quel singolo avvio. Il successivo `mi50-profili flash start` seleziona di nuovo wave32.

## Stato, errori e ritorno a Qwen4

- **Scheda libera.** In `mi50-profili stato` controlla insieme `mi50_riservata: false`, `qwen4.pid: null` e `flash_container: false`. Qualche MiB di VRAM a riposo è normale. Anche Flash verifica l’assenza di processi sul dispositivo prima di partire.
- **Qwen4 attivo.** `qwen4.model_id` e `pid` identificano il runner. Se ci sono `requests`, `waiting` o uno switch in corso, lascia concludere il lavoro e ripeti `qwen4 stop`. Il gateway resta disponibile.
- **Flash attivo.** `flash.stato` indica la disponibilità, `richieste` e `in_coda` il carico. `flash stop` chiude l’ascolto e attende le connessioni accettate. Se resta in attesa, verifica anche i client HTTP persistenti inattivi. Per tornare a Qwen4 esegui `mi50-profili flash stop`, controlla lo stato e avvia Qwen4 con la prossima domanda.
- **Avvio rifiutato.** Con MI50 o porta occupata, individua il profilo attivo. Con RAM/GTT insufficienti o pressione memoria, attendi il recupero del margine. Per un’impronta inattesa, verifica runner, shader e mappa contro il manifest prima di ritentare.
- **Log.** Per il gateway usa `journalctl --user -u ai-provider-gateway.service -n 50 --no-pager`. Per Flash in esecuzione usa `mi50-profili flash logs`. Dopo lo scaricamento il log di questo avvio resta nel runtime utente, in `colibri-manuale/flash-*/avvio.log`, fino alla pulizia del runtime.

## Dopo un riavvio del server

1. Controlla `systemctl is-active docker`, `systemctl --user is-active ai-provider-gateway.service mi50-cooling.service` e `mi50-profili stato`. Con i servizi attivi, Qwen4 carica alla prima domanda.
2. Per Flash esegui `docker inspect --format '{{.State.Status}}' colibri-ram-a-20261220`. Questo helper tiene circa 36,66 GiB di pagine GGUF in RAM. Se è fermo, controlla il margine con `free -h` e, a MI50 libera, avvia l’helper esistente con `docker start colibri-ram-a-20261220`.
3. Controlla **solo il log dell’esecuzione corrente**. Dopo `READY 39362309466` puoi avviare Flash.

```bash
docker logs --since "$(docker inspect --format '{{.State.StartedAt}}' colibri-ram-a-20261220)" colibri-ram-a-20261220
```

Il controllo dei servizi e il marcatore READY sono stati verificati sul server in funzione. La procedura completa dopo un riavvio fisico resta da collaudare.

## Velocità e qualità osservate

| Stesso problema delle rondelle | Primo token | Primo testo visibile | Token/s durante il testo | Risposta |
|---|---:|---:|---:|---:|
| Qwen4, caricamento a freddo incluso | 274,11 s | 279,64 s | 38,12 | 47 |
| Flash, richiesta a server già pronto | 23,93 s | 31,60 s | 14,47 | 47 |

Per il decode complessivo di Qwen4 leggi `timings.predicted_per_second` nello stream quando presente (37,90 nello smoke). Per la velocità **visibile** di entrambi i profili, i risultati archiviati riportano `tok_s_visibili`, il conteggio e i tempi del primo e ultimo testo. Flash ha letto zero byte fisici durante la richiesta. Con wave32, sui cinque prompt la mediana visibile è **16,05**, il minimo **14,97** e l’aggregata **15,73 token/s**. Il controllo fresco con tile-down misura rispettivamente 15,09, 13,89 e 14,98. Entrambi aggiungono dettagli assenti dalla fonte nel verbale. La tabella dello smoke sulle rondelle riporta le misure precedenti alla promozione di wave32. [Smoke Qwen4][qwen] · [Smoke Flash][flash] · [Serie a cinque prompt][serie]

Con wave32 attivo, il 21 dicembre Flash ha risposto correttamente «47 rondelle». A modello pronto, il primo token è arrivato dopo 20,30 s e il primo testo visibile dopo 27,49 s. Il processo di inferenza ha letto zero byte fisici da disco durante la richiesta. [Verifica sul servizio](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/colibri/repro-v0.3/docs/colibri/reproduction/astra/smoke/flash-wave32/attivazione.json).

## English quick start

Check `mi50-profili stato` and use one column of the quick-start table. Qwen4 serves the request passed to `start`. For Flash, wait for the ready message before running `chat`. Stop the active profile and check that the MI50 is free before starting the other one. After reboot, Flash additionally requires the RAM helper’s READY marker from its current process.

[manifest]: https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/colibri/repro-v0.3/docs/colibri/reproduction/astra/ASTRA-MANIFEST.json
[profili]: https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/colibri/repro-v0.3/docs/colibri/reproduction/astra/PROFILES-STATUS.json
[env]: https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/9f7bfe84c01cda5443c91374838e94c91bd4618c/docs/colibri/reproduction/astra/manuale/flash.env
[qwen]: https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/9f7bfe84c01cda5443c91374838e94c91bd4618c/docs/colibri/reproduction/astra/smoke/qwen4/risultato.json
[flash]: https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/9f7bfe84c01cda5443c91374838e94c91bd4618c/docs/colibri/reproduction/astra/smoke/flash/risultato.json
[serie]: https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/6cf8069258c1efb4a34654581cdba2fb1f7220b9/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32/README.md
