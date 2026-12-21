# HIP-MTP-LOC-01 · primo rifiuto della catena

Sullo stesso verbale e con la stessa maschera di residenza, la sola modifica è il log delle funzioni che restituiscono zero. La prima è cc_matmul_rows durante il calcolo dei logit dei token candidati della testa MTP. Il flag interno cc_lost() era zero sia a quel punto sia all'ingresso del recupero. Si vede un token di ragionamento e nessun testo visibile.

Con COLI_CUDA_BD_FLOAT=1 il backend archiviato, nella funzione coli_cuda_tensor_gemv_rows_async, restituisce esplicitamente zero per le righe indicizzate dei pesi GGUF. Il chiamante seleziona il percorso in base alla disponibilità generale e interpreta il rifiuto come errore di frame. Le due verifiche spiegano l'arresto osservato. Rimane da verificare una proiezione indicizzata che mantenga le attivazioni float.

Restore the archived hip-uscita source and its six objects, then use C and OUT with bash build.sh in this directory. Supply the resulting runner to the original native request. The patch only records failed operations and the recovery caller. Use the same model, host mappings, request and initial expert usage as the parent case. The archived HTTP stream contains no complete visible response.
