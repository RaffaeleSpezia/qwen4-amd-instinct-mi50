# Due profili manuali sulla MI50

| Profilo | Avvio | Richiesta successiva | Arresto |
|---|---|---|---|
| Qwen4 SC117 UD-Q4_K_M | `mi50-profili qwen4 start < domanda.json` | `mi50-profili qwen4 chat < domanda.json` | `mi50-profili qwen4 stop` |
| Qwen3.8-Flash-Next UD-Q4_K_XL | `mi50-profili flash start` | `mi50-profili flash chat < domanda.json` | `mi50-profili flash stop` |

`mi50-profili stato` mostra la prenotazione della scheda, il processo Qwen4, i contatori delle richieste del gateway, il container Flash e la VRAM occupata. Flash è pronto quando il comando di avvio lo conferma. `mi50-profili flash logs` legge il log del runner attivo. Entrambi i client accettano il JSON di Chat Completions da standard input e inoltrano integralmente la risposta. Il profilo imposta l'alias se manca. Esempio di domanda:

```json
{"messages":[{"role":"user","content":"Quanto fa otto per sette meno nove? Spiega il conto."}],"stream":true}
```

Per cambiare modello, chiudere il profilo attivo, controllare lo stato e avviare l'altro. Qwen4 usa il servizio già installato. Lo scaricamento passa dal controllo delle richieste attive e in coda del gateway. Flash usa il proprio endpoint locale autenticato. Il suo processo mantiene lo stesso blocco esclusivo della MI50 per tutta la vita del runner. L'arresto chiude l'ascolto e attende le connessioni accettate prima di liberare il motore. Chiudere i client HTTP persistenti inattivi se prolungano lo scaricamento. Il rollback consiste nello scaricare Flash e inviare la richiesta successiva a Qwen4.

Flash riutilizza la mappa italiana, i pesi originali e la testa MTP Q8_0. Il profilo ha 262.144 posizioni, KV FP16 in RAM, tier configurato a 26 GiB e 7.671 posti effettivi. La M40 resta libera. Il profilo Flash avvia wave32, con 16,05 token/s visibili di mediana, 14,97 di minimo e 15,73 aggregati nella serie del 21 dicembre. Il verbale contiene dettagli privi di riscontro. Lo stato del profilo attivo riporta il nome dello shader. Per Qwen4 il contesto è 1.048.576 e la KV FP16 è mappata in RAM. La disponibilità del servizio e la latenza del primo token sono misure separate dalla velocità durante la risposta.

Per ripristinare lo shader Flash precedente, arrestare Flash con `mi50-profili flash stop` e usare `mi50-profili flash start --shader tile-down`. Il successivo avvio senza opzioni usa wave32. Durante l’installazione del launcher copiare anche `manuale/flash-down-wave32.spv` nella sua stessa directory, insieme a flash.env e drain.patch. Per ricostruire il modulo a partire dai sorgenti seguire la [ricetta wave32](benchmark/vulkan-down-q51-wave32/README.md).

## Uso del lotto su un'altra macchina

1. Recuperare Colibrì alla revisione indicata in `series.json`. Per ricostruire una variante, partire da un checkout pulito di quella revisione e applicare con `git apply` i file elencati in `apply_in_order` nell'ordine dato. Ripartire dalla base per ogni altra variante. `verifica-serie.json` registra i confronti del sottoalbero sorgente C, compresi gli shader versionati.
2. Verificare contro `pesi.json` i quattro shard Flash, la testa MTP e il tokenizer. `baseline/manifest-lab.json` conserva la configurazione effettivamente osservata. La richiesta, la risposta, lo stream e i timestamp di ciascun prompt sintetico sono in `baseline`. Il caso mele era il riscaldamento.
3. Il comando operativo presuppone che il banco Flash, il contenitore con le pagine GGUF residenti, il runtime RADV e il provider Qwen4 siano installati. Il comando trova l'archivio rispetto alla propria installazione oppure tramite `COLIBRI_ARCHIVE`; `COLIBRI_MODEL_LAB` e `MI50_PROVIDER` individuano i due ambienti locali. Il profilo è specifico della topologia del banco. I segreti restano nei gestori locali. Lo stato di riproducibilità degli altri componenti è in `ASTRA-MANIFEST.json`.
4. Dal checkout del dossier eseguire `python3 docs/colibri/reproduction/verify_bundle.py`. Il controllo verifica impronte e inventario. Il registro distingue questa verifica dalla ricostruzione dell'ambiente e da una nuova inferenza sugli stessi pesi.

## English operator notes

Use the start, chat and stop commands in the table. Supply an OpenAI Chat Completions JSON request on standard input. Qwen4 loads on its first request through the existing gateway. Flash starts an independent loopback server and reports readiness. Check the shared GPU lock and request counts with `mi50-profili stato`. Stop the currently selected profile before starting the other one. Flash shutdown drains accepted connections; close idle persistent HTTP clients if they keep a connection open. To roll back, stop Flash and send your next request to Qwen4.

For source reproduction, check out the upstream revision in `series.json`, then apply each patch in the selected variant's ordered list to a clean tree. Verify the model and tokenizer hashes, compare the effective environment with the measured manifest, and use the synthetic request and stream for each test. The operational launcher expects the lab layout, preloaded host pages and the installed local runtimes. See the manifest for missing build or hardware validation steps. Run the repository's verification script to check file integrity.

## Verifica operativa del 21 dicembre

| Smoke su 8 × 7 − 9 | Primo token | Primo testo visibile | Token/s visibili | Risposta |
|---|---:|---:|---:|---|
| Qwen4, richiesta con avvio a freddo | 274,11 s | 279,64 s | 38,12 | 47 |
| Flash, richiesta dopo che il server ha dichiarato disponibilità | 23,93 s | 31,60 s | 14,47 | 47 |

Per Qwen4 il conteggio visibile usa il tokenizer del runner. Il motore ha registrato 37,90 token/s di decode e 1,008 s di prefill. Per Flash i byte degli 84 intervalli di token nativi misurati corrispondono al testo ricevuto. Il processo ha letto zero byte fisici durante la richiesta. L'attesa di caricamento di Flash precede il TTFT riportato in tabella.

Nel primo tentativo di passaggio da Qwen4 a Flash l'host ha iniziato a scrivere in swap durante il caricamento. Il banco ha interrotto quel tentativo prima della generazione. Il comando operativo segnala al kernel che può rilasciare le pagine pulite dei soli GGUF di Qwen4 dopo lo scaricamento, con il blocco MI50 acquisito. I file possono essere riletti al successivo avvio di Qwen4. Nel successivo monitoraggio del caricamento e delle risposte di Flash il contatore host dei page-out è rimasto fermo. Lo swap del container era zero e il minimo di memoria disponibile osservato era 37,2 GiB.

Abbiamo chiesto l'arresto durante una seconda richiesta Flash. La risposta completa è arrivata 24,11 s dopo. Il lock si è liberato a 30,67 s. Qwen4 ha rifiutato l'avvio durante la richiesta Flash. Gli undici servizi monitorati e Astra erano attivi dopo lo scaricamento. I due smoke della tabella riguardano modelli diversi.

## Ripresa dopo un riavvio del server

Il contenitore preesistente delle pagine Flash resta registrato dopo l'arresto della macchina. Alloca 39.362.309.466 byte di pagine GGUF in RAM. Sull'host del banco, dopo il riavvio, verificare che la MI50 sia libera e che la RAM possa contenere queste pagine con margine per i servizi. Se il contenitore è fermo, il comando manuale è `docker start colibri-ram-a-20261220`. Per leggere la conferma della sola esecuzione corrente:

```bash
docker logs --since "$(docker inspect --format '{{.State.StartedAt}}' colibri-ram-a-20261220)" colibri-ram-a-20261220
```

Dopo `READY 39362309466` si può usare `mi50-profili flash start`. Il launcher verifica questo messaggio prima di caricare Flash. La disponibilità è stata verificata sul contenitore in esecuzione. Il riavvio della macchina non faceva parte dello smoke.

After a host reboot the pre-existing Flash page helper may be stopped. Check GPU availability and allow enough host memory for its 36.66 GiB of locked pages and the other services. Start the existing helper with the Docker command above and wait for its current READY message. Flash start checks the marker from the current helper process. Qwen4 can use its existing gateway independently.
