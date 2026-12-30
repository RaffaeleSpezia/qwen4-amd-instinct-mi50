# Colibrì MI50 · Roadmap proposta per REV04

30 dicembre 2026 · Bozza di coordinamento. Non avvia prove e non sostituisce automaticamente gli ordini su Nexus.

**Obiettivo** — Stabilire quanto rende Colibrì originale sulla MI50, quali modifiche migliorano quel risultato a parità di qualità e quali evidenze possiamo presentare a Vincenzo.

## Stato alla revisione

- [Incarico principale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8211390853) preso in carico. Recuperate le misure naturali A0, C ed E. Rifiuto QSA localizzato. Su Mele, ridurre il budget degli esperti a 17 GiB ha ripristinato la catena GPU. La misura di Mele non vale per Magazzino.
- [Ultimo riscontro sul banco](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8215321009). Immagine iniziale acquisita, moduli Vulkan 76/76. Restano da verificare i cambi nello stesso processo. Astra coordina il lavoro su Colibrì e raccoglie i risultati del runner già in sviluppo.
- Quattro integrazioni su Nexus con ultima ricevuta in coda. I numeri sotto identificano le prove una volta sola. Verificare i risultati già disponibili prima di assegnare altro lavoro.

## Ordine proposto

| Fase | Lavoro | Quando si può chiudere |
|---|---|---|
| 1 · Banco | Terminare la verifica già avviata secondo [RIPRESA-ASTRA](RIPRESA-ASTRA.md). | B→D→B e B→DC→F→B con PID stabile, logit e stato verificati, zero riletture dei pesi, costi e memoria misurati. Se fallisce, documentare il limite e proseguire con processi freschi equivalenti. |
| 2 · Originale | Magazzino su v2.5.0 pulito 250de8c. AUTO, CTX32K, CTX262K con margine VRAM, profilo ufficiale ottimizzato. Usare il controllo 17 GiB per CTX262K se coincide. | Tabella con parametri effettivi, stato GPU, risultato 278, tempi e velocità. Confermare il migliore con altre due repliche. Distinguere il migliore assoluto dal riferimento funzionante a 262.144. |
| 3 · Interventi singoli | Sul riferimento a contesto uguale provare separatamente KV e indici host, geometria, staging selettivo e ordine down. Integrare lo screening delle tre patch già affidato, con riuso dei controlli equivalenti. | Un confronto per intervento. Se una variante richiede un prerequisito, misurare anche il solo prerequisito. Dichiarare i risultati condizionati. Tenere separati base locale e upstream. |
| 4 · MTP e conferma | Sul braccio F locale confrontare ON/OFF in tre coppie alternate. Confermare le varianti promettenti e il controllo sulla suite completa. | Delta in token/s e percentuale, variabilità, qualità e tempo fino alla risposta. Il confronto MTP non cambia le impostazioni delle fasi precedenti. |
| 5 · Dossier | Separare configurazione consigliata, eventuale difetto riproducibile e miglioramenti misurati. | Dati, hash, patch e ricette controllati. Revisione con Raffaele prima di qualsiasi invio. |

## Regole di confronto

Stesso modello e pesi, warm-up Mele e Magazzino, seed 42, top-k del campionatore verificato a 20, stessi parametri salvo la variabile dichiarata. Registrare contesto, posti effettivi, MTP e collocamento. Non chiamare AUTO una configurazione con budget forzato. Separare generazione naturale e replay. Distinguere tok/s visibili, decode, tok/s complessivi, primo testo e durata totale. Annotare divergenze degli ID e metriche indisponibili. [Analisi del controllo B](ANALISI-CONTROLLO-B.md).

## Corrispondenza con la coda

- Fase 2 · [Quattro profili](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214217608) e [riferimenti QSA e 17 GiB](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8214886807). Il nome A1 è stato usato sia per AUTO sia per 17 GiB. Classificare per configurazione effettiva.
- Fase 3 · [Quattro differenze del controllo B](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8215334082).
- Fase 4 · [MTP su F](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-8211764441).

Una sola campagna GPU alla volta. Le nuove idee si raccolgono qui per la revisione successiva. Al termine di ogni fase registrare esito, evidenze, problema aperto e prossimo passo. Nessun nuovo incarico per chiedere lo stato.
