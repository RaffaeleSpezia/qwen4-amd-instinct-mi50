# Suite del dossier in generazione libera · controllo, riuso, riuso+WAVE32, combinazione

Eseguita il 30/12/2026 fra le 01:00 e le 02:55 col banco permanente (`manifesti/campagna-suite.json`): 12 sessioni, tre ripetizioni alternate per braccio, tutte concluse.
Ogni sessione: mele (separato, riscaldamento), poi magazzino e le quattro richieste di validazione a caldo. Seme 42, parametri del dossier.

Bracci: **B** controllo (tre modifiche spente), **D** riuso, **DC** riuso + WAVE32 (la configurazione del dossier), **F** riuso + WAVE32 + calcolo anticipato.
WAVE32 da sola si legge come DC − D, il calcolo anticipato come F − DC.

## Lettura rapida

| Confronto | Magazzino | Cinque richieste a caldo |
|---|---|---|
| Riuso contro controllo (D − B) | +2,2 % (1,7…2,9) | +14,0 % (12,2…15,6) |
| Riuso + WAVE32 contro controllo (DC − B) | +4,9 % (3,7…5,6) | +14,6 % (12,5…15,6) |
| Tutte e tre contro controllo (F − B) | +6,3 % (5,5…6,7) | +16,1 % (15,0…16,9) |
| Dispersione del controllo (tre esecuzioni) | 1,1 % | 2,5 % |

Risparmio = tempo per token risparmiato rispetto al controllo della stessa ripetizione. Su magazzino i 422 token sono identici in tutte le 12 sessioni, quindi lì il lavoro è davvero uguale. Sulle altre richieste le risposte hanno lunghezze diverse da una sessione all'altra (anche fra due controlli): il confronto è per token ed è più rumoroso.

- **Riuso**: confermato, soprattutto a caldo. Senza riuso il motore salta circa 300 mila promozioni nelle cinque richieste e ne fa 32; col riuso ne fa 13-14 mila.
- **WAVE32**: +2,7 punti su magazzino (DC − D), in linea col dossier (−2,9 % di durata). A caldo l'effetto (+0,6 punti) è dentro il rumore: **inconcludente a caldo**.
- **Calcolo anticipato**: +1,4 punti su magazzino e +1,5 a caldo (F − DC), vicino al rumore: **piccolo, da confermare**; resta il limite con tutto in HBM (+4,3 % in microfixture).

## Confronto con il dossier

Magazzino, durata della richiesta: dossier «base» 37,05 s e «wave» 35,96 s. Qui D (stessa configurazione di «base») 37,15 / 37,46 / 37,22 s e DC (stessa di «wave») 36,52 / 36,01 / 36,20 s.
Gli ID di uscita (digest `48bd13f5…`) e il testo della risposta (digest `d4373e79…`) sono identici a quelli del dossier in tutte le 12 sessioni.

## Qualità

| Verifica | Esito |
|---|---|
| Magazzino = 278 con i passaggi | 12 su 12 |
| Giudizio automatico dei sei testi (strumento del laboratorio) | nessun problema in 72 risposte su 72 |
| Funzione Python, sei casi (`pepeo`, `radar`, `aabb`, vuota, `aabccdez`, `èèò`) | 11 su 12; fallisce una sessione del **controllo** (B, prima ripetizione): refuso `charattere` nel codice generato |
| Verbale riletto contro la richiesta | decisione, motivazione e promemoria presenti in tutti; nessun dato inventato (date e nomi lasciati come segnaposto) |

Piccole aggiunte senza fonte nei verbali, da conoscere: «dopo ampia discussione» (D, prima ripetizione), «sempre nella sala verde» (D, terza: la richiesta non dice che la sala fosse già quella), un francesismo «accompagnement» (DC, prima). Non dipendono dal braccio: il testo cambia a ogni sessione.

## Tabelle

## Magazzino (primo turno dopo mele)

| Braccio | n | token | token/s complessivi (media) | min…max | risparmio di tempo per token % (coppie) | decode ms/token | passi | primo evento s | primo testo s | promozioni | saltate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 3 | 422/422/422 | 11,07 | 11,01…11,13 | 0,0 (0,0 / 0,0 / 0,0) | 57,4 | 173 | 6,71 | 27,65 | 2417 | 16244 |
| D | 3 | 422/422/422 | 11,32 | 11,26…11,36 | 2,2 (2,0 / 1,7 / 2,9) | 54,6 | 174 | 6,76 | 27,68 | 4117 | 0 |
| DC | 3 | 422/422/422 | 11,64 | 11,56…11,72 | 4,9 (3,7 / 5,5 / 5,6) | 52,6 | 173 | 6,68 | 27,03 | 4117 | 0 |
| F | 3 | 422/422/422 | 11,81 | 11,78…11,85 | 6,3 (5,5 / 6,5 / 6,7) | 51,4 | 171 | 6,61 | 26,81 | 4142 | 0 |

## Cinque richieste a caldo

| Braccio | n | token | token/s complessivi (media) | min…max | risparmio di tempo per token % (coppie) | decode ms/token | passi | primo evento s | primo testo s | promozioni | saltate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 3 | 1749/1629/1830 | 9,97 | 9,85…10,10 | 0,0 (0,0 / 0,0 / 0,0) | 67,1 | 708 | 7,33 | 26,18 | 32 | 300812 |
| D | 3 | 1727/1653/1923 | 11,59 | 11,51…11,67 | 14,0 (15,6 / 12,2 / 14,1) | 51,8 | 681 | 7,39 | 23,49 | 14528 | 0 |
| DC | 3 | 1448/1554/1715 | 11,67 | 11,55…11,78 | 14,6 (15,6 / 12,5 / 15,6) | 49,5 | 601 | 7,45 | 20,75 | 12983 | 0 |
| F | 3 | 1610/2037/1451 | 11,88 | 11,69…12,09 | 16,1 (16,9 / 16,4 / 15,0) | 48,5 | 657 | 7,44 | 22,05 | 13758 | 0 |

## Per richiesta (media delle ripetizioni): token/s complessivi

| Richiesta | B | D | DC | F |
|---|---|---|---|---|
| 1-it-magazzino | 11,07 | 11,32 | 11,64 | 11,81 |
| 2-val-acqua | 10,91 | 12,05 | 12,68 | 12,82 |
| 3-val-python | 10,14 | 12,47 | 12,37 | 12,60 |
| 4-val-richiamo | 9,37 | 9,50 | 9,67 | 9,90 |
| 5-val-verbale | 9,16 | 11,40 | 11,29 | 11,58 |

«Token/s complessivi» = tutti i token generati (ragionamento incluso) diviso la durata della richiesta: non è la velocità del solo testo visibile riportata nel dossier.
«Primo evento» = primo frammento ricevuto (ragionamento); «primo testo» = primo frammento della risposta visibile.

## Limiti

- Tre ripetizioni per braccio; i controlli a caldo oscillano del 2,5 %.
- Il rapporto automatico del coordinatore su questa campagna usa la durata totale, che qui non è a lavoro uguale: per la suite vale questa analisi per token (`analizza_suite.py`).
- Bracci C (sola WAVE32) ed E (solo calcolo anticipato) non eseguiti nella suite: letti per differenza.
- Altri processi di calcolo non miei attivi sul server.
