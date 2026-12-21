# Correttezza dopo il posizionamento per nodo

La patch 09 conserva il contratto KV in RAM e seleziona il metodo di allocazione per le quattro matrici di ciascun layer di attenzione. La fixture usa MTP spenta, contesto 262.144 e 7.533 esperti residenti. Il processo ha verificato 48 registrazioni, per complessivi 8.455.723.008 byte. Le pagine assegnate al nodo locale coprono 7.348.426.240 byte di payload. I rimanenti 1.107.296.768 byte risiedono sul nodo 1. Al minimo risultavano liberi 3.141.280 KiB sul nodo 0 e 8.969.640 KiB sul nodo 1.

I digest coincidono integralmente con i quattro array del controllo immutabile. Il primo forward da 15 righe, che comprende l'allocazione al primo uso, ha impiegato 32,286 s. La successiva riga imposta ha impiegato 0,144 s. Entrambi riportano zero byte fisici letti. Il gruppo di inferenza ha avuto zero swap, e sull'host i contatori di page-out e OOM sono rimasti fermi. La verifica su questi input abilita la prova a risposta libera. Non attribuisce una velocità di risposta al modello.

