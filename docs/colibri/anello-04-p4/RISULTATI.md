# Ultima prova del buffer circolare

**Il controllo ha raggiunto 14,61 token/s visibili e ha risposto correttamente. L’anello al massimo dimensionato ha raggiunto 13,42 token/s e ha fallito la verifica aritmetica.** Una richiesta completa per braccio dopo lo stesso riscaldamento. La ricetta di servizio Q51-WAVE32 resta operativa.

| Misura | A · scambio diretto | B · anello |
|---|---:|---:|
| Token/s durante il testo visibile | 14,61 | 13,42 |
| Decode complessivo, token/s | 12,50 | 12,28 |
| Primo token, s | 6,60 | 6,84 |
| Primo testo visibile, s | 30,28 | 35,51 |
| Tempo completo, s | 40,29 | 48,95 |
| Token generati totali | 422 | 518 |
| Risultato del magazzino | 278, corretto | 279, errato |
| Pubblicazioni predittive | 15.851 | 17.946 |
| Copie pubblicate poi utilizzate | 5.987 | 6.690 |
| Già disponibili alla prima richiesta | 5.573 | 5.830 |
| Hit HBM nelle chiamate di decode | 86,23% | 84,17% |
| Accodamento → pubblicazione, mediana | 296 ms | 340 ms |

B ha raggiunto 809 slot occupati su 809 nei 2,37 GiB riservati. L’anello ha servito 17.946 dei 24.468 ingressi effettivi in HBM, il 73,34%. Sul medesimo denominatore, il 27,34% è passato dall’anello ed è stato effettivamente utilizzato. Il 23,83% era già disponibile alla prima richiesta. Delle 17.946 copie pubblicate, 11.256 sono rimaste senza un uso osservato nel turno. I due testi condividono solo i primi sette token generati. Nel prefisso con stesso routing di layer l’anello ha coperto 0 delle 259 chiamate servite da RAM nel controllo.

La rivalidazione prima del ritiro ha annullato 393 copie. La traccia riporta zero espulsioni in violazione della protezione P4 o della regola di stabilità. In 450 dei 17.378 ritiri predittivi osservabili per quattro token in B, l’esperto espulso è stato richiesto da RAM entro quattro token. La protezione basata sugli usi passati può quindi essere rispettata anche quando il riuso futuro arriva prima del previsto.

Nel braccio B il 90,11% del tempo delle copie predittive sul dispositivo si è sovrapposto ai frame di calcolo. Il payload delle pubblicazioni complessive del tier è stato di 71,80 GiB in B e 61,76 GiB in A su risposte di lunghezza diversa. Le due tracce di flusso sono complete. Nessuna lettura fisica durante l’inferenza, nessun OOM e zero swap nel gruppo del banco.

B ha scritto 243 + 35 = 279 e ha ripetuto l’errore con 391 − 113. Il controesempio è conservato integralmente. Questa prova non isola la causa dell’errore del modello e non stabilisce un massimo generale di velocità. La configurazione sperimentale resta esclusa dal servizio.

Il 22 dicembre 2026 alle 00:51 CET entrambe le GPU e i due lock risultavano liberi. Undici servizi protetti attivi. Banco in pausa.

