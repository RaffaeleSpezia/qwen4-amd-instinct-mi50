# M40 · Ammissione degli esperti per convenienza

Il replay P0 utilizza le catture Vulkan già archiviate. Il lavoro hardware che precede la prossima fase M40 è il controllo numerico dei kernel nel prefill. La serie storica con protezione di otto frame è conclusa. Si riutilizzano i suoi log per valutare eventuali differenze sulla baseline successiva.

## Riproduzione di P0

Dalla radice del banco, scegliere una directory di lavoro in RAM e un file per il risultato. `punteggi.py` richiede il Python già validato con PyTorch CPU, gli altri due programmi richiedono NumPy. Le tre invocazioni accettano questi argomenti.

```sh
export CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$PY_TORCH" ricette/replay_m40/punteggi.py "$RAM_WORK"
"$PY_NUMPY" ricette/replay_m40/replay.py "$RAM_WORK" "$RAM_WORK/riepilogo-validato.json"
"$PY_NUMPY" ricette/replay_m40/verifica.py "$RAM_WORK" "$RESULT_JSON"
```

La prima cattura calibra il punteggio. La seconda serve alla valutazione. Per ciascun caso il calibratore esclude l'identità della richiesta di test e tutti i casi esterni. La rete ricostruita utilizza il forward FP32 archiviato. Il confronto con gli output M40 riguarda i 192 candidati registrati a ogni piano. Il punteggio degli altri esperti viene ricalcolato. Sono separati i conteggi cumulativi e le EMA osservate, la stima di impiego futuro e l'ammissione in cache. Il selettore CPU usa soltanto conteggi, prior del prompt ed EMA da 8, 32, 64 e 512 righe; la combinazione varia con l'errore dei precedenti pronostici. Le statistiche ricevono solo le righe confermate. La domanda che determina hit e miss include anche le righe MTP verificate e poi scartate.

Ogni turno parte dalla maschera delle 24.576 residenze acquisita al termine del prefill. Si preservano le capienze per classe e i byte dei posti anche con prenotazioni in volo. Il modello di promozione ordinaria usa frequenza, recenza, dimezzamento a 256 righe e fino a 32 ammissioni per frame. La coda simulata ha un ritardo di pubblicazione tratto dalla serie precedente. I due scenari usano p50 e p95. Le azioni della politica vedono una previsione solo dopo l'adozione temporale registrata. Il replay simula i trasferimenti entro la stessa classe di dimensione. L'allocatore reale può utilizzare anche posti più grandi compatibili. Il simulatore ricostruisce il calore iniziale dalla mappa e dal prefill. Le tempistiche delle code reali e la concorrenza per PCIe restano da misurare sul banco.

Il gate simmetrico usa per candidato e vittima il conteggio atteso dei frame che richiederanno quell'esperto nei successivi 128 token confermati. Gli estremi conservativi provengono da prompt di calibrazione distinti, con astensione nei bin insufficienti. Il valore marginale combina il costo minimo per miss rilevato sul singolo operatore e il costo di copia a 6,57 GiB/s addebitato per intero. Il tempo pendente in coda comprende sovrapposizioni e non viene sommato a quel costo. La prima decisione del piano deve anche ripagare la stima di overhead del relativo worker. Il calcolo è un'approssimazione della convenienza sul percorso critico. Il punteggio finale è il confronto fra cache simulate. I byte di promozione sono separati dai byte logici degli esperti richiesti dalla RAM e dalle transazioni PCIe reali.

Sono distinti il gate simmetrico semplice, la protezione fino al primo uso per al massimo otto frame e una quota volatile di 1/64 dei posti per classe, con prenotazione temporanea di 32 token e rilascio pigro. La domanda ha precedenza e può riutilizzare i posti. Un budget adattivo limita byte e copie per finestra. Si controllano anche uguali tetti di due copie per piano e il passaggio archivio → battello → archivio mantenendo la collocazione. In quest'ultimo controllo le tracce di richieste autonome sono concatenate; la residenza viene trasportata, il calore viene reinizializzato per richiesta. Sono conservati i log reali, i casi con costo netto negativo, i contatori delle vittime a 1/4/8/16/32 frame e i denominatori dei periodi interamente osservati.

Due confronti separati hanno accesso al futuro. Il primo cerca la migliore mappa fissa per blocchi da 16 posizioni, a spostamenti gratuiti. Il secondo rilassa i vincoli e anticipa fino a 34 caricamenti arbitrari per frame per un limite superiore ai miss distinti evitabili. Nessuno dei due fornisce score alle politiche causali. L'audit tronca la domanda e i piani successivi e verifica che le decisioni già prese restino identiche.

## Prossima serie hardware

Usare lo stesso eseguibile sperimentale per tutti i bracci. Congelare prima baseline, GGUF, testa MTP, mappa iniziale e capienza effettiva in byte e per classe. La configurazione prevede una MI50, intero contesto 262.144 e KV FP16 in RAM. Registrare configurazione attiva e stato dei servizi. Il router esatto decide ogni esperto e conserva il fallback RAM. Le copie facoltative non devono imporre un'attesa alla sottomissione GPU.

1. M40 spenta e sole promozioni ordinarie.
2. Classifica CPU incrementale con gate simmetrico. Inviare solo variazioni significative del piano. Il calcolo CPU usa gli ID confermati e non richiede tensori nascosti dalla MI50.
3. M40 in sola previsione con piani registrati, nessun prefetch.
4. M40 con ammissione attuale, con incremento temporaneo del solo candidato. La frequenza viene ripristinata dopo il tentativo.
5. M40 con gate simmetrico e budget identici al braccio CPU. La M40 calcola l'utilità di candidati e residenti. Il messaggio contiene shortlist di ID, punteggi per orizzonte ed epoca; sulla MI50 ricontrollare residenza effettiva, classe, uso recente, operazioni in volo e spazio in coda. Scartare piani obsoleti o insufficientemente vantaggiosi senza attese. Misurare separatamente il costo dell'emissione del piano e il costo effettivamente non sovrapposto della copia.

Confrontare ciascun braccio su cinque prompt di riferimento e prompt nuovi esclusi dalla calibrazione, includendo il cambio di argomento. Usare richieste intere, a parità di sampler, riscaldamento e stato iniziale. Scambiare l'ordine dei bracci nella verifica di un vantaggio. Misurare mediana, minimo e aggregata dei token nativi/s visibili, latenza p50/p95, prefill, TTFT, tempo alla risposta corretta. Registrare separatamente byte delle promozioni ordinarie/speculative, byte di staging, H2D per token, coda e sincronizzazione. Controllare copie inutilizzate, ri-miss delle vittime per orizzonte e miss netti contro M40 spenta. Conservare input, output integrali, esito matematico, codice eseguito, richiamo e fedeltà del verbale. Verificare anche la correttezza numerica sui prefissi uguali, swap e letture fisiche in generazione. Isolare la protezione temporanea solo se modifica il risultato del gate sulla baseline scelta. Adottare una politica quando migliora ripetibilmente l'intera risposta conservando qualità e servizi. Conservare le patch del predittore separate dalle prove sui kernel.
