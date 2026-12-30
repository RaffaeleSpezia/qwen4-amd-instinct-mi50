# REV03 · Confronto sulla MI50, 30 dicembre 2026

[Indice](README.md) · [Richieste e criteri](protocollo.md) · [Misure per sessione](../laboratorio/banco-collaudo/rapporti/suite-dossier/esiti/) · [61 turni in CSV](prove/turni-rev03.csv) · [Verificatore](prove/verifica-rev03.py)

**Il riuso dei tre buffer è il risultato più solido.** Sul motore locale il tempo medio per token scende dell'11,87% rispetto al controllo. Con tutte e tre le modifiche scende del 14,35%. La differenza fra i due risultati è piccola rispetto alla variabilità. Proponiamo di valutare prima il riuso e di mantenere il calcolo anticipato disattivabile.

## Generazione naturale sul modello completo

Tre repliche alternate per configurazione, con mele escluso e cinque richieste successive. Ogni colonna di prompt riporta la media dei token/s complessivi delle tre repliche. L'ultima colonna è il risparmio medio di tempo per token in coppie con B. Il cronometro include il prefill e il conteggio comprende il ragionamento.

| Variante | Magazzino | Acqua | Python | Richiamo | Verbale | Risparmio |
|---|---:|---:|---:|---:|---:|---:|
| B · controllo locale | 11,07 | 10,91 | 10,14 | 9,37 | 9,16 | riferimento |
| D · riuso | 11,32 | 12,05 | 12,47 | 9,50 | 11,40 | 11,87% |
| DC · riuso e WAVE32 | 11,64 | 12,68 | 12,37 | 9,67 | 11,29 | 12,86% |
| F · tutte e tre | 11,81 | 12,82 | 12,60 | 9,90 | 11,58 | 14,35% |

| Variante | Media delle 3 velocità di suite | Mediana | Minimo | Token totali / secondi totali | Promozioni saltate per suite, media |
|---|---:|---:|---:|---:|---:|
| B | 10,163 | 10,124 | 10,078 | 10,160 | 317.055 |
| D | 11,533 | 11,529 | 11,460 | 11,533 | 0 |
| DC | 11,664 | 11,647 | 11,586 | 11,666 | 0 |
| F | 11,867 | 11,842 | 11,714 | 11,881 | 0 |

**Rettifica del campione.** Il rapporto originale chiamava “cinque richieste” la selezione `turni[2:]`, che omette sia mele sia Magazzino. Il 16,1% per F si riferisce ai quattro casi da Acqua a Verbale. Qui usiamo `turni[1:]`. Il verificatore ricontrolla anche i quattro casi rispetto al [file storico](../laboratorio/banco-collaudo/rapporti/suite-dossier/suite-per-token.json). I rapporti d'archivio rimangono inalterati.

**Qualità.** Tutte le 12 risposte Magazzino danno 278 con gli stessi 422 ID. Il controllo Python fallisce in B alla prima replica per un refuso. Le altre 11 sessioni superano i sei casi. Nel verbale D aggiunge dettagli privi di riscontro in due repliche. In DC compare un francesismo. Il controllo automatico da solo non rileva tutti i problemi. Le lunghezze variabili degli altri quattro testi limitano il confronto.

## Perché il riferimento upstream richiede un altro test

[Unica misura A](../laboratorio/banco-collaudo/rapporti/upstream/A-r1.json) · [Opzioni ignorate](../laboratorio/banco-collaudo/rapporti/upstream/variabili-ignorate.txt) · [Prima replica B](../laboratorio/banco-collaudo/rapporti/suite-dossier/esiti/B-r1.json)

A è Colibrì v2.5.0 main `250de8c` pulito. B usa il motore sperimentale basato su `3f367b9` con prerequisiti locali, geometria 16/2/32 e staging attivi. Disattivare le tre modifiche in B lascia attivi questi prerequisiti. L'unico turno A di Magazzino produce 530 token in 377,46 s, cioè **1,404 token/s complessivi**, con risposta corretta. B nella prima replica produce 422 token in 37,92 s. La diversa lunghezza non spiega il divario per token.

| Indicatore su Magazzino | A | B, replica 1 |
|---|---:|---:|
| Primo evento / primo testo, s | 36,97 / 185,90 | 6,62 / 27,45 |
| Tempo CPU cumulato del processo, s | 3.993,01 | 29,56 |
| CPU equivalenti medie, secondi CPU / durata | 10,58 | 0,78 |
| Copie RAM → VRAM riportate | n.d. | 2.376 |
| Volume riportato, GiB | n.d. | 6,93 |
| Letture fisiche del processo nel turno, byte | 0 | 0 |

Il processo A accumula molto più tempo CPU per token (7,53 s contro 0,070 s). Il tempo CPU può includere attesa attiva. Le due versioni possono aggregare diversamente i contatori. A non riconosce 15 variabili, fra cui geometria MoE, staging, KV e indici host. Non sappiamo quali opzioni equivalenti abbia attivato automaticamente. Nessuna lettura fisica del processo durante il turno indica che il caricamento iniziale va trattato separatamente.

**Errore di interpretazione dei timer.** Nel [lettore storico](../laboratorio/banco-collaudo/adattatori/colibri_mi50/analizza_log.py) il campo `decode_s` è ricavato dalla riga `resident-mm`. Nel [sorgente upstream](https://github.com/JustVugg/colibri/blob/250de8cee0a18a2fb5c4fb6ce5cf5a0d8532b5ca/c/qwen38_core.h) è un singolo contatore con sovrapposizioni. I 44,87 s di A non sono l'intero decode. La finestra fra primo delta e ultimo testo dura 340,47 s. Anche `prefill_s` si riferisce alla sola riga resident-mm. 

**Probabile sfasamento di un turno.** In A il primo blocco di statistiche è vuoto. Nel secondo, 56 passi più 62 bozze accettate danno 118 token, esattamente il riscaldamento Mele. Su B, invece, 26 + 51 corrisponde ai 77 token di Mele e 172 + 250 ai 422 di Magazzino. Il lettore associa i blocchi per posizione e sottrae zero se manca il contatore precedente. Perciò escludiamo dal confronto le 26.831 copie e i 79,29 GiB di A, insieme ai timer interni e ai contatori di routing. Verificare nel log grezzo l’ordine fra statistiche e `turn_closed`. Il tempo e i token di A vengono dal client e restano validi.

Per isolare la causa ripetere A con opzioni native confermate nei log, stessa mappa effettiva, stesso numero di thread, stessa politica NUMA, medesimo contesto e MTP verificato. Registrare backend per operatore, affinità, occupazione HBM, tempi CPU in lavoro e attesa, timeline GPU e trasferimenti. Variare un solo fattore alla volta. Nessun fattore di accelerazione upstream è dimostrato.

## Cosa coprono le tre patch

[Diff per main e dev](../revisione-mi50-rev03/02-nuova-base/) · [Microprove](../revisione-mi50-rev03/03-microfixture/) · [Replay](../laboratorio/banco-collaudo/rapporti/screening-magazzino/RAPPORTO.md)

- Riuso e WAVE32 sono stati portati e compilati. WAVE32 richiede la geometria corretta. O024 dipende dallo staging locale. Sul modello completo le varianti sono state provate soltanto sulla base di laboratorio. Il controllo di main con quattro core ha registrato otto fallimenti e quattro errori. La validazione upstream resta aperta.
- Su 48 coppie per confronto la microprova WAVE32 riduce il tempo del 25,2% con tutto in HBM e del 15,1% in modalità mista. O024 peggiora del 4,3% con tutto in HBM e migliora dell'11,9% nel misto. I risultati numerici coincidono nella prova isolata.
- Su 422 token imposti, primo turno, tempo risparmiato rispetto a B per C (solo WAVE32) 2,1%, D 3,4%, E (solo O024) 2,4%, DC 5,7%, F 8,4%. Stessi argmax e 844 valori dei logit verificati. Non è un confronto dell'intero vocabolario. C ed E non hanno sessioni autonome in generazione libera. A non supportava questo replay.

## Solo testo visibile

[60 risposte in CSV](prove/velocita-visibile.csv) · [Verifica offline](prove/verifica-rev03.py)

Misuriamo la velocità di scrittura dal primo all’ultimo frammento visibile. Il conteggio esclude il ragionamento e il tempo di attesa iniziale. Per ciascuna risposta dividiamo il numero di intervalli fra token visibili per la loro durata. Per la suite sommiamo gli intervalli e dividiamo per la somma delle durate all’interno della stessa replica. La tabella riporta le mediane delle tre repliche in token/s, con il minimo della suite a destra.

| Variante | Magazzino | Acqua | Python | Richiamo | Verbale | Suite | Minimo suite |
|---|---:|---:|---:|---:|---:|---:|---:|
| B · controllo | 14,05 | 12,78 | 11,47 | 12,19 | 10,48 | 11,73 | 11,57 |
| D · riuso | 15,56 | 15,16 | 15,22 | 16,26 | 13,94 | 15,02 | 14,94 |
| DC · riuso e WAVE32 | 16,06 | 16,48 | 15,40 | 15,89 | 14,98 | 15,66 | 15,45 |
| F · tutte e tre | 16,67 | 15,66 | 15,68 | 16,49 | 15,21 | 15,97 | 15,82 |

**Cosa vede chi aspetta la risposta.** Su Magazzino i 147 token visibili sono identici e coprono 146 intervalli. Da B a F la velocità di scrittura cresce del 18,7%. La durata mediana dell’intera richiesta scende da 38,11 a 35,78 s (−6,1%). Il primo testo arriva dopo 27,71 e 26,85 s rispettivamente. Sulla suite la velocità visibile cresce del 36,1%, ma cambiano anche lunghezza e contenuto. A manca del registro nativo dei token. C ed E hanno solo il replay imposto. Per questi tre casi la velocità visibile è indisponibile.

**Provenienza e limiti.** Sul server lo script `velocita.py` del 21 dicembre (prefisso SHA-256 `7806c7a03eaf5f5d`) ha elaborato i registri dei token, il flusso SSE e i tempi di arrivo. Per 60 risposte su 60 risultano uguali i byte ricostruiti dal tokenizer, il testo salvato e il contenuto dello stream. Il conteggio complessivo coincide con usage. Il verificatore qui incluso controlla l’impronta del CSV, le durate, gli intervalli e i riepiloghi rispetto alle 12 sessioni. Per ripetere il confronto dei byte servono gli originali conservati sul server. Il CSV riporta millisecondi e velocità arrotondate.
