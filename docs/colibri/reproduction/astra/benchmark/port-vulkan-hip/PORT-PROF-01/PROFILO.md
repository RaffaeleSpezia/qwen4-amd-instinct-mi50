# Costo misurato del percorso HIP su MI50

È stato profilato un solo prompt breve sul modello reale dopo la conclusione della serie prestazionale. La configurazione è PORT-SUITE-03. L'eseguibile è quello ricostruito dal checkout pulito, con SHA256 identico a quello della serie. Il prompt mele è la prima richiesta del processo, con lo stato iniziale e il testo restituito identici al warm-up. Contesto nativo, testa MTP Q8_0 e KV FP16 in RAM tramite GTT. Traccia completa di 93.805 dispatch kernel e 23.171 eventi di copia sull'intera vita del processo.

| Durante i 44 intervalli di testo visibile | Millisecondi | Percentuale dei 9.724,32 ms di parete |
|---|---:|---:|
| Staging di esperti, bd_stage_k | 3.336,81 | 34,3% |
| Proiezioni down degli esperti | 2.482,67 | 25,5% |
| Prodotti matrice-vettore dense FP32 | 2.059,64 | 21,2% |
| Gate/up degli esperti | 1.002,71 | 10,3% |
| Scoring QSA | 0,77 | <0,1% |

L’unione degli intervalli di attività kernel occupa 9.320,67 ms su 9.724,32 (95,85%). L’unione di kernel e copie esplicite tracciate occupa 9.320,99 ms. Sono stati osservati 0,33 ms di eventi espliciti di copia H2D nella finestra. I kernel di staging e down leggono dati dalla RAM mappata attraverso il bus: questo costo figura nel tempo dei kernel. Le copie gestite dagli alias GPU non sono necessariamente classificate da ROCm secondo la direzione fisica del PCIe. I tempi CPU di attesa non si sommano ai tempi GPU. La strumentazione ha ridotto la velocità di questo singolo testo da 8,30 a 4,52 token/s. Le percentuali descrivono questa finestra profilata, senza proiezione sui cinque casi.

### Decisione

Il percorso più costoso osservato è lo staging, seguito dalla down e dalle moltiplicazioni dense. Per la prossima ipotesi HIP ha senso ridurre i byte critici copiati a parità di residenti e verificare separatamente il costo delle down lette in RAM. Sui cinque casi il divario effettivo è di 31,60 ms per token visibile fra le inverse delle mediane HIP e Vulkan. Per raggiungere 20 token/s dalla mediana HIP servirebbe ridurre l'intervallo equivalente da 96,52 a 50 ms.

La decisione di servizio resta quella del confronto sui cinque prompt. Per ricalcolare i costi usare `python3 ../hip20/profilo-turno.py PORT-PROF-01` dalla cartella del port. I dati dei kernel compressi sono codificati senza perdita per le colonne normalizzate. Il dizionario conserva i nomi originali. La traccia delle copie, i digest dei CSV nativi integrali, i tempi di arrivo e il testo permettono una verifica indipendente. La normalizzazione omette handle di processo privati. Il server profilato deriva dalle due patch in hip20, profila-solo-engine.patch e chiusura-profiler.patch; la destinazione trace è in tmpfs.
