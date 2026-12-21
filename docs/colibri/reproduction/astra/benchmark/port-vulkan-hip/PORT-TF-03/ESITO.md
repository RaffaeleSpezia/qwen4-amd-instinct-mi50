# Arresto prima del primo forward

Il controllo iniziale ha rifiutato il tipo introdotto dalla patch 08 per la collocazione NUMA delle pagine. L'identificatore del metodo di allocazione era arrivato fino all'audit semantico, che richiede correttamente KV mappata in RAM. La stessa confusione di tipi interessava il calcolo preventivo della memoria host. Il processo è uscito prima di allocare la KV e produrre logit. I servizi erano attivi.

La patch 09 conserva il tipo logico originale per audit e stima di memoria. Seleziona l'allocatore verificato al solo punto di creazione dei buffer. La fixture dedicata ha controllato su MI50 visibilità in entrambi i sensi su 8.388.608 byte, con verifica delle 2.048 pagine sul nodo 0. Le prove con il modello usano la medesima verifica per ogni VMA registrata. L'esecuzione 08 resta archiviata come risultato negativo.
