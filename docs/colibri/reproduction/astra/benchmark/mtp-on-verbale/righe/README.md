# HIP-MTP-ROWS-01 · proiezione float sui token candidati

Il calcolo indicizzato della testa MTP ora legge soltanto le righe richieste dal kernel GEMV float, conservando pesi Q8_0, ordine dei candidati, attivazioni e ordine delle somme. La chiamata a vocabolario completo usa la medesima aritmetica. Gli ID non validi restituiscono meno infinito, come nel percorso indicizzato intero. I pesi e il router del modello restano quelli del caso AB-ON-01.

La fixture sintetica sulla MI50 usa una matrice Q8_0 di 79 righe per 2.560 colonne. Le nove letture valide, incluso un ID ripetuto e gli estremi, coincidono bit per bit con i logit completi alle stesse posizioni. Due ID fuori intervallo danno meno infinito. Errore assoluto massimo sulle 79 righe contro il riferimento CPU in doppia precisione: 0,000012334. La fixture verifica l'operatore; il turno sul modello completo ha un esito separato.

## Reproduction

Restore the archived hip-uscita source and its object files. Work on a private copy with its entire c directory including shaders/blockdec_table.h. The first compilation attempt lacked that generated include; restoring the archived header resolved the build. Apply the inventory patch from the [HBM fixture](../../../fixture/inventario-hbm/hip/qwen38.patch) and then correzione.patch from the project root using patch -p1 --fuzz=0. In the archived HIP image, mount the source c directory at /src/c and run bash build.sh. Copy fixture.cpp into that directory. With the MI50 exclusively reserved, run fixture.py inside the same image with C=/src/c. The measurements in fixture.json are from that device. The native run uses the same archived GGUF, tokenizer, prior, prompt, context, seed and sampler as AB-ON-01.

### Turno sul modello (HIP-MTP-E2E-01)

187 intervalli visibili in 27,23184 s, 6,87 token nativi/s; TTFT 34,73 s a runner pronto, primo testo visibile 62,92 s. Il contatore del processo ha letto zero byte fisici durante la richiesta. Testa Q8_0 originale: 547 righe calcolate sulla MI50, 175 proposte accettate su 248. Stessa maschera di 4.864 esperti principali del tentativo interrotto. Nessun nuovo page-out, OOM o interruzione dei servizi. Il testo coincide byte per byte con HIP MTP OFF e introduce ancora una «nuova sede». Un solo prompt. La correzione risolve l'arresto della testa. Questa configurazione resta sotto la soglia operativa di 10 token/s. I due turni ON/OFF hanno budget diversi per il corpo del modello.
