# Serie HIP con primo tocco NUMA

Su quattro casi con uscita naturale, i token nativi/s visibili sono 9,13 (magazzino), 11,13 (acqua), 10,00 (Python) e 8,77 (richiamo). Warm-up escluso. Il verbale è stato interrotto per protezione del margine sul nodo 1, con 839.804 KiB immediatamente liberi. Zero page-out sull'host, zero swap del gruppo, servizi attivi. Il minimo, la mediana e l'aggregata su cinque risposte sono indisponibili.

I 52 buffer KV/indici, 9.160.366.592 byte in RAM, avevano superato la verifica per nodo all'allocazione. Nelle osservazioni successive delle pagine anonime del processo queste passano, fra il primo e l'ultimo campione, da 5,11 a 2,65 GiB sul nodo 0 e da 11,53 a 14,09 GiB sul nodo 1. La popolazione delle pagine GGUF mappate resta stabile. Il conteggio aggregato non identifica quali matrici siano migrate. L'iniziale collocazione non basta a garantire il margine per l'intera serie.
