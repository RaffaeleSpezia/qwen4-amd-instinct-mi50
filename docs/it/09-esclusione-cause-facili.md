# Passo 9 — Escludere le spiegazioni facili, una per una

Prima di andare a cercare un errore numerico dentro un backend grafico, vanno
escluse tutte le cause più probabili. Questo passo è interamente fatto di
**risultati negativi**: nessuna di queste verifiche ha risolto il problema, e
ciascuna ha eliminato un sospettato.

## 1. I file, il tokenizer, il template, il trasporto — tutti puliti

Già descritti al passo 2, eseguiti il 7 dicembre proprio per questo scopo:

- SHA-256 dei due shard Q4 e del proiettore: coincidono con `e37cb4d` **e** con
  la revisione pubblicata il 7 dicembre `d6cec19`.
- Gli ID del tokenizer coincidono con l'encoder ufficiale su 8 testi e sui prompt
  interi (70 e 10.668 token).
- Il template apre `<think>` al livello `high`; il sampler corrisponde alla
  ricetta *thinking* di Qwen.
- Tutti i 412 caratteri visibili in OpenCode coincidono con quanto inviato dal
  backend.

**Sospettato eliminato:** non è un file corrotto, non è una tokenizzazione
sbagliata, non è la CLI che rovina il testo.

## 2. Gli stessi pesi su ROCm danno la risposta giusta in italiano corretto

Il 6 dicembre, backend HIP/ROCm 7.2, microbatch 1, cache KV in RAM host, stesso
GGUF, stesso prompt: il modello scrive **«Pezzi riacquistati (entrano in
magazzino)»** e calcola **278**.

**Sospettato eliminato:** non sono i pesi, e non è l'abliterazione. Gli stessi
byte, sulla stessa scheda, hanno già risposto bene.

[Risposta ROCm](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json)

## 3. Il prompt: quattro tentativi di istruzione linguistica, nessuno sufficiente

Tutti su copie della richiesta registrata, con seed 42:

| Intervento | Esito |
|---|---|
| Prompt OpenCode completo, nessuna istruzione di lingua | «**Gjacence** finale» |
| + regola multilingue aggiunta | «Carichi **reçevù**» |
| + italiano standard come lingua predefinita, con un esempio | Titolo corretto, ma nel corpo compare «**Merci receipts**» |
| Francese, con la stessa preferenza it-IT | Corpo comprensibile, ma la chiusura **mescola più lingue** |
| Rimuovendo solo le istruzioni di brevità | La prova si chiude al primo turno con una richiesta di strumento e **nessun testo finale valutabile** |

**Parzialmente efficace, e vale saperlo:** anteporre alla propria domanda
`Rispondi in italiano standard (it-IT).` ha prodotto italiano leggibile **e il
totale corretto di 278**:

> **Calcolo della giacenza finale**
> 1. Magazzino iniziale: 0
> 2. Carico: 17 casse × 23 pezzi = 391
> 3. Vendite: −148
> 4. **Resi: +35**
> 5. **Giacenza finale: 391 − 148 + 35 = 278 pezzi**

Resta un errore di terminologia: ha chiamato «**Resi**» (restituzioni dei clienti)
i pezzi *riacquistati* dal magazzino. Il conto è giusto, la storia no.

**Sospettato ridotto, non eliminato:** un'istruzione di lingua aiuta, ma una prova
positiva su una domanda non dice niente sulle altre. E soprattutto: **un bug non
si chiude con un prompt**.

[Risposta con it-IT esplicito](../../evidence/italian/explicit-user-it-message.json) ·
[Richiesta esatta](../../_materiale-155/qwen4-20261206/runs/20261207-opencode-italiano/explicit-user-it-request.json)

Nota importante emersa qui: il prompt di sistema di OpenCode contiene 23.284
caratteri di istruzioni, l'agente `build` chiede **due volte** di stare sotto
quattro righe, e **non c'è alcuna indicazione di lingua**. Parte della scarsa
qualità del testo in OpenCode è attribuibile a questo, non al modello.

## 4. Il campionamento: la temperatura zero **peggiora** le cose

Prova registrata sulla domanda del magazzino riprodotta in OpenCode, 10.667 token
di ingresso, temperatura zero:

- Il modello ha trattato «ne» **anche come una negazione**, oscillando fra 243 e
  278 all'interno della stessa generazione.
- Lo stream è andato in **ciclo**: 20.969 frammenti esaminati, un blocco di
  **460 frammenti ripetuto identico 20 volte**, per uno span periodico di 9.470
  frammenti consecutivi, iniziando dal frammento 11.499.
- **Nessun contenuto finale è arrivato.**

In questa versione di llama.cpp la temperatura zero seleziona sempre il token col
punteggio più alto: se quel punteggio è sbagliato, **l'errore si riproduce
identico ogni volta** e il modello può entrare in loop. La decodifica greedy non è
un rifugio sicuro: è un amplificatore.

[Misura del ciclo](../../evidence/italian/greedy-cycle.json)

Prove sulle temperature intermedie, sul quesito bilingue «Se lo avrei saputo,
sarei venuta» (forme attese: «Se l'avessi saputo, sarei venuta» /
«Si je l'avais su, je serais venue»), via API diretta con seed 42 e cache del
prompt disattivata:

| Temperatura | Esito |
|---|---|
| 1,0 | **Sbaglia entrambe** le frasi e cambia la persona grammaticale |
| 0,7 — prima risposta | Corregge l'italiano; **condizionale francese errato** dopo *si* |
| 0,7 — seconda risposta | Propone «fossi venuta» nella principale; stesso errore francese |
| 0,3 — prima risposta | Corregge l'italiano; in francese scrive «**Si l'avais su**», omettendo *je* |

Le due risposte a 0,7, **a parità di seed**, sono diverse: durante le due
richieste il carico simultaneo del runner era differente. È un limite pratico
documentato del seed fisso su questa macchina:

> Nei confronti di ripetibilità vanno registrati anche carico simultaneo, cache,
> backend e suddivisione in microbatch.

**Sospettato eliminato:** non è una questione di temperatura. Abbassarla cambia la
formulazione, non risolve, e a zero peggiora.

## 5. Il microbatch: cambia l'uscita, ma non è la causa

Confronto pulito: il comando della prova Vulkan del 7 dicembre differisce da
quello del 6 dicembre **per il solo valore di `--ubatch-size`**. Ambiente,
eseguibile e richiesta coincidono.

| Microbatch | Generazione | Risposta | Lingua |
|---:|---:|---:|---|
| 32 | — | **278** ✓ | dialetto |
| 1 | 34,96 token/s | **243** ✗ | dialetto + due caratteri cinesi |

Ridurre il microbatch **da solo** ha cambiato la risposta numerica e ha lasciato
intatto il difetto linguistico. In produzione il microbatch resta 32.

**Sospettato eliminato come causa, confermato come sintomo:** se cambiare quanti
token vengono elaborati insieme cambia la risposta, allora da qualche parte nel
calcolo c'è una **dipendenza numerica dal raggruppamento**. È il primo indizio
forte che il problema sia aritmetico e non linguistico.

[Risposta a microbatch 1](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/screen-message.json) ·
[Misura e comando](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json)

## 6. La testa MTP era spenta

Il server conferma `speculative.types=none`. La testa MTP, presente nel GGUF
(passo 2), **non era attiva**: il campionatore lavorava sui punteggi del modello
principale.

**Sospettato eliminato:** non è la decodifica speculativa.

## Dove siamo arrivati

Eliminati: file, tokenizer, template, trasporto, pesi, abliterazione, prompt,
temperatura, seed, MTP. Rimasti in piedi due fatti:

- Lo stesso GGUF su **ROCm** risponde bene, su **Vulkan** male.
- Su Vulkan, **cambiare il microbatch cambia la risposta**.

Entrambi puntano nella stessa direzione: **un errore di calcolo nel backend
Vulkan**. Il passo 10 va a cercarlo.
