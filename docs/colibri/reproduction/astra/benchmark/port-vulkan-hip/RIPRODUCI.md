# Ricostruzione del runner da upstream

`ASTRA` è la radice del pacchetto di riproducibilità, `UPSTREAM` il clone Colibrì, `TREE` una directory nuova. Impostare `PORT` al percorso assoluto di questa cartella.

```bash
python3 "$ASTRA/ricette/ripristina-serie.py" hip-uscita "$UPSTREAM" "$TREE"
# A questo punto eseguire build-cu-xb-original.sh nel container indicato sotto.
# La serie completa include il posizionamento KV opzionale delle patch 08–09.
git -C "$TREE" apply --whitespace=nowarn "$PORT"/*.patch
```

La serie 00 ripristina le correzioni precedenti già validate. Le patch da 01 in poi introducono il port. Il confronto integrale di backend_cuda.cu, cuda_chain.cu, qwen38.c, qwen38_cuda_chain.h e cuda_bd.cuh da checkout pulito è passato prima della prova sul modello. Nel container di build archiviato, montare `$TREE/c` in lettura/scrittura su `/src/c` e `$PORT` in sola lettura su `/work`, quindi eseguire `bash /work/build-clean.sh`. Le GPU servono per eseguire le fixture e il modello. Verificare i sorgenti con le impronte del manifest e le patch prima del caricamento.

La fixture su MI50 ha restituito la medesima uscita binaria in tutti i bracci per ogni formato. L’errore relativo L2 massimo rispetto al riferimento CPU è inferiore a 0,0000002. Con quattro miss e 30 slot richiesti, il formato Q4_K/Q5_1 ha copiato 7.372.800 byte contro 12.288.000. Nei cinque layer down Q8_0 il profilo di servizio conserva la copia integrale. L’esperimento gate/up selettivo su questi layer è verificato soltanto a livello di fixture. Il ciclo GTT A/B/A ha controllato tre eventi e tutti i 3.072.000 byte del posto riutilizzato a ogni passaggio.


La build originaria di `cu_xb.o` utilizzava gli header della variante `hip-uscita` prima delle patch di questo lotto. Nel container di build con gli stessi mount, eseguire `bash /work/build-cu-xb-original.sh` prima di applicare le patch. Lo script produce `cu_xb.original.o` e verifica il digest utilizzato nelle prove. Poi applicare le patch sul sistema host. Per riprodurre lo scambio compatto precedente alla 08, applicare soltanto la serie 00–07. Eseguire `bash /work/build-clean.sh` per ricostruire gli altri cinque oggetti e collegare il runner. Una prima ricostruzione ha ricompilato anche cu_xb con gli header più recenti ottenendo un oggetto differente. Quella build non è stata usata per l’inferenza.
