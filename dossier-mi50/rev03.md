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

Su Magazzino le 12 risposte della matrice locale hanno gli stessi ID del dossier storico. Il [controllo del 21 dicembre](prove/misure.json) identifica 147 token visibili, quindi 146 intervalli. Dai soli riepiloghi di sessione possiamo calcolare la velocità aggregata **dal primo testo ricevuto fino alla chiusura del flusso**, pari a 438 intervalli divisi per la somma delle tre durate residue. Comprende la chiusura dello stream. È una misura lato client, distinta dal cronometro dei token nativi.

| Magazzino | B | D | DC | F |
|---|---:|---:|---:|---:|
| Token/s visibili lato client fino a DONE | 13,94 | 15,21 | 15,84 | 16,35 |

Per A il motore originale non ha prodotto tokens.tsv e non si può trasferire il conteggio di B a una risposta di 530 token. Per C ed E mancano generazioni naturali dedicate. I dati dei singoli eventi del motore sono necessari per la metrica nativa esatta.
