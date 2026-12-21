# Flash operativo con wave32 · 21 dicembre 2026

Il comando ordinario `mi50-profili flash start` ha avviato il modello. Sul servizio pronto, `mi50-profili flash chat < richiesta.json` ha prodotto lo stream archiviato. La risposta completa calcola 8 × 7 − 9 = 47. Il processo di inferenza ha letto zero byte fisici da disco durante la richiesta e il log del tier riporta zero caricamenti di esperti da disco. Al termine gli undici servizi monitorati risultavano attivi, Qwen4 era scarico e Flash aveva la MI50 in esclusiva.

Il primo token è arrivato in 20,30 s e il primo testo visibile in 27,49 s. La verifica operativa usa il profilo ordinario con la traccia interna dei token disattivata. Le velocità native sui cinque prompt provengono dal [confronto appaiato](../../benchmark/vulkan-down-q51-wave32/README.md).

Durante il caricamento il primo comando di avvio è uscito per un timeout di lettura dello stato. Il container ha continuato il caricamento e servito la richiesta. Il launcher aggiornato ripete il controllo in questo caso. Il test di regressione ha simulato lo stesso timeout e poi interrogato il servizio reale. Il rollback è stato verificato confrontando le impronte dei due montaggi generati dal launcher senza riavviare il servizio. La ricetta precedente era già stata eseguita nel braccio di controllo.
