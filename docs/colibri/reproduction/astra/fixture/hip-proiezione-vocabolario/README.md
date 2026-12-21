# HIP-MTP-PROJ-02 · costo della proiezione sui candidati

Il microbenchmark ha misurato la matrice originale output.weight Q8_0 (248.320 × 2.560) sulla MI50. Usa il vettore reale del mixer finale, posizione 15, dalla fixture teacher-forced del modello principale. La lista è costruita dal codice draft_vocab del runner con i 15 token del prompt della fixture e il primo token confermato. I 64.001 punteggi indicizzati coincidono bit per bit con i corrispondenti logit dell’intero vocabolario. Anche il token di punteggio massimo coincide. Il test copre la proiezione condivisa; il vettore di questa fixture proviene dal modello principale, non dalla testa MTP del verbale.

Dopo il riscaldamento sono state misurate sei coppie con ordine alternato ed eventi HIP sullo stream. La mediana GPU per proiezione è 0,968 ms sulla lista e 3,556 ms sul vocabolario completo. Le copie di caricamento, la costruzione degli ID, il campionamento e la generazione restano fuori dal cronometro. Il risparmio isolato è circa 2,59 ms. Nel turno reale il numero delle proposte e la loro accettazione cambiano; questi tempi non sono token/s visibili. Il confronto end-to-end rimane nel [rapporto sul modello](../../benchmark/mtp-on-verbale/completo/README.md).

## Replay

Use the HIP objects from the [indexed projection patch](../../benchmark/mtp-on-verbale/righe/README.md), the original second GGUF shard from the pinned model revision, and the recorded floating-point capture from the [HIP inventory fixture](../inventario-hbm/hip). Run with this directory writable during input preparation. The original weights are read in place. No weights are included.

```bash
python3 prepara.py "$COLIBRI_C/tools" "$SHARD" ../tf-fixture.json ../inventario-hbm/hip/ultima.bin .
C="$PATCHED_HIP_C" SHARD="$SHARD" GPU_RENDER="$GPU_RENDER" MI50_LOCK="$MI50_LOCK" bash run.sh
```

The runner takes the operator’s existing GPU lock and uses the pinned HIP image. Compare the output with gpu.jsonl and the input capture hash with input.json. GPU clocks were not fixed. Timing spread is in risultato.json.
