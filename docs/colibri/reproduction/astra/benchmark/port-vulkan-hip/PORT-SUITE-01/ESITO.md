# Serie interrotta al terzo turno

Configurazione HIP exchange, testa MTP Q8_0 originale, tre draft adattivi, 7.311 residenti principali, pool 50,57 GiB, 13 layer con KV/indici mappati in RAM. Un solo processo ha servito il warm-up e il magazzino. Quest'ultimo ha restituito 278 con due calcoli corretti. Ha generato 318 intervalli visibili in 33,033 s (9,63 token/s), decode complessivo 8,67 token/s, TTFT 10,80 s e prima parola visibile a 52,66 s. Tempo alla risposta completa 85,88 s. Il processo ha letto zero byte fisici nel turno.

Durante l'acqua, la memoria immediatamente libera sul nodo NUMA 1 è scesa a 200.468 KiB. Nel campione che ha fatto scattare la protezione, il contatore globale delle pagine scritte in swap è cresciuto di 140. Tra avvio e chiusura del container l'incremento è stato di 171 pagine. Il gruppo di inferenza ha sempre segnalato zero byte in swap, i servizi sono rimasti attivi, OOM invariato. La telemetria di sistema non identifica il processo proprietario delle pagine. Sono conservati lo stream parziale e il registro nativo. Il minimo, la mediana e l'aggregata sui cinque casi restano indisponibili per questa configurazione.

La KV e l'indice mappati richiedono 9.160.366.592 byte. Nel periodo che include l'inizializzazione della KV, il margine del nodo 1 è sceso di diversi GiB mentre il nodo 0 conservava oltre 11 GiB liberi. Questo motiva una prova distinta con collocazione verificabile delle pagine della KV e riserva per nodo. La serie interrotta non misura la distribuzione effettiva delle singole pagine della KV.

