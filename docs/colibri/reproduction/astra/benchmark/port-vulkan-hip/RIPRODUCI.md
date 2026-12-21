# Riprodurre il port HIP su MI50

Usare la variante `hip-uscita` e il commit upstream indicato in `exchange-id.json`. Serve l'immagine ROCm con il digest della ricetta, un host AVX compatibile e, per l'esecuzione, una MI50 gfx906. Il compilatore usa l'ISA Ivy Bridge senza AVX2/FMA, senza rocWMMA. Le build girano anche senza dispositivo GPU.

## Build in ordine

Impostare `ASTRA` alla radice del pacchetto di riproducibilità, `PORT` al percorso assoluto di questa cartella, `UPSTREAM` al clone Colibrì e `TREE` a una directory nuova. Per ogni passaggio nel container montare `$TREE/c` su `/src/c` in lettura/scrittura e una copia stabile di `$PORT` su `/work` in sola lettura. Usare l’immagine indicata in `exchange-id.json`.

1. Ripristinare la base sul sistema host con `python3 "$ASTRA/ricette/ripristina-serie.py" hip-uscita "$UPSTREAM" "$TREE"`. Prima delle patch eseguire nel container `bash /work/build-cu-xb-original.sh`. L'oggetto standalone cu_xb originariamente usato viene compilato dagli header della variante hip-uscita.
2. Applicare sul sistema host `for p in "$PORT"/0[0-7]*.patch; do git -C "$TREE" apply --whitespace=nowarn "$p" || exit 1; done`. Eseguire nel container `bash /work/build-clean.sh`. Conservare il binario `qwen38` e confrontarlo con `exchange-id.json`. Le patch 00–05 documentano la prima variante con backing completo. La serie 06–07 introduce gli scambi HBM/RAM compatti e i contatori. La build storica del cu_xb standalone e la verifica dei sei oggetti sono documentate in `clean-build-result.json`.
3. Per la KV con collocazione verificata per nodo, applicare `git -C "$TREE" apply "$PORT"/08-*.patch && git -C "$TREE" apply "$PORT"/09-*.patch`. Eseguire nel container `bash /work/relink.sh`. Verificare il nuovo binario e l'oggetto della catena con `placed-id.json`. La patch 08 da sola è il controesempio archiviato in PORT-TF-03.
4. Le fixture numeriche, di ordine tile e visibilità sono descritte in [PORTING.md](PORTING.md) e [EXCHANGE.md](EXCHANGE.md). Il digest del tokenizer, la revisione del modello, gli hash dei quattro shard e della testa MTP sono nel pacchetto. I pesi originali devono essere disponibili sul sistema di prova.

## Esecuzione

Ogni tentativo contiene il suo `recipe.json` con l’argv Docker originale e la tabella delle destinazioni. Preparare una nuova directory in tmpfs. Eseguire `python3 "$PORT/prepara-input.py" "$ASTRA/baseline" "$RAM" suite` per i turni oppure sostituire `suite` con `tf` per la fixture numerica. `RAM` è il mount in `/ram`. Usare un solo processo con accesso alla GPU e lo stesso file di lock dei profili operativi. Impostare separatamente MOUNT_1 e successivi come da ricetta, usando il runner, gli shard, il tokenizer e la fixture corretti. Per la suite, `/cli` contiene la CLI Colibrì della revisione archiviata e `/turno.py` corrisponde a `serie.py`. L'autenticazione locale si passa tramite LOCAL_AUTH_ENV, esterno al pacchetto.

Il comando di replay è `python3 "$ASTRA/benchmark/hip20/ripeti.py" "$PORT/$ID/recipe.json"`. Raccogliere stdout/stderr per intero in `motore.log` e conservare insieme agli output tutti i file in tmpfs. Il wrapper di laboratorio monitora durante l’esecuzione container, servizi, memoria disponibile, pressione, swap, OOM, temperature, clock e consumo HBM/GTT. Il controllo della variante per nodo interrompe il processo sperimentale anche sotto 1 GiB immediatamente libero su uno dei due socket. Il programma `ripeti.py` esegue l’argv e il lock. Gli originali dei tre wrapper di monitoraggio sono in `monitor-laboratorio`. I loro percorsi relativi descrivono il layout del banco. Su un altro host adattare soltanto la scoperta dei mount e la lista dei servizi da proteggere.

Per verificare le pagine eseguire `python3 "$PORT/verifica-pagine.py" "$RUN" "$(getconf PAGESIZE)"`. Per la fixture numerica confrontare i quattro array con il controllo immutabile tramite `hip20/verifica-tf.py` e l’inventario dei tipi. Per la serie, `verifica-turni.py` richiede directory dei risultati, tokenizer, baseline e revisione della fedeltà legata agli hash dei testi. `sintesi-port.py` ricalcola mediana, minimo e aggregata, decode, TTFT e contatori. La funzione Python generata è eseguita separatamente sui sei input archiviati. Un nuovo testo richiede una nuova lettura integrale per la fedeltà.

### English quick start

Restore the hip-uscita source, build the original standalone cu_xb object, apply patches 00–07 and build the compact-exchange runner. Apply 08 and 09 together, rebuild the HIP chain and compare the binary hash in `placed-id.json`. Prepare a fresh RAM workspace with `prepara-input.py`, use one MI50 with the shared lock and pass the local mount variables to `hip20/ripeti.py`. Check the placement of every KV mapping, the four teacher-forced arrays, physical reads and the full responses before interpreting the speed measurements.

