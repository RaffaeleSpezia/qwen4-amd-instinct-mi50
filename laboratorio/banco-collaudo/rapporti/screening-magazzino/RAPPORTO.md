# Screening Magazzino a token imposti · sei bracci

Eseguito il 30/12/2026 fra le 00:03 e le 00:58 sulla MI50 del Supermicro. Una esecuzione per braccio più un secondo controllo.
File accanto a questo: `rapporto.json`, `rapporto.csv` (uscita del banco), `esiti/` (un file per braccio, con gli hash dei log), `turni-per-braccio.json` (tutti i turni).
I log grezzi restano fuori dal repository, in `modello/screening-s1-*` dell'area di lavoro.

## Risultato

Risparmio = 100 × (controllo − variante) / controllo, sul tempo a parete della richiesta. Rumore del controllo (due esecuzioni): 0,6 % sul primo turno, 0,7-1,2 % a regime.

| ID | Braccio | Turno 1 (con promozioni) | Turno 2 (regime) | Turno 3 (regime) | Percorso esercitato | Correttezza | Decisione |
|---|---|---|---|---|---|---|---|
| A | upstream pulito | — | — | — | non misurabile col replay | — | da misurare in generazione libera |
| B | controllo | 34,06 s | 26,67 s | 26,20 s | riusi 0, split 0 | riferimento | controllo |
| B' | controllo ripetuto | +0,6 % | +0,7 % | +1,2 % | come B | identico | stima del rumore |
| C | WAVE32 | +2,1 % | +3,0 % | +3,5 % | per costruzione (shader montato, 5136 passi di staging) | identico | promettente, piccolo |
| D | riuso dei tre buffer | +3,4 % | +12,8 % | +14,9 % | 3424 riusi copiati su 3426 chiesti, 0 falliti | identico | promettente |
| E | calcolo anticipato (O024) | +2,4 % | +3,4 % | +3,8 % | 4558 chiamate split su 5136 passi | identico | promettente qui, con limite |
| DC | riuso + WAVE32 | +5,7 % | +16,4 % | +18,1 % | entrambi | identico | promettente |
| F | riuso + WAVE32 + calcolo anticipato | +8,4 % | +20,8 % | +21,4 % | tutti e tre | identico | migliore; eredita il limite di E |

«Identico» significa: stessi 422 ID, stesso numero di esperti instradati (258840 nel turno 1), e a ogni posizione stesso argmax e stessi due logit registrati, bit a bit (844 valori su 844, differenza massima 0, nessun NaN).

## Grandezze per braccio, turno 1

| Braccio | parete s | replay s | ms per posizione | passi a 4 righe | attesa della GPU s | CPU s | promozioni | promozioni saltate | copie RAM→VRAM GiB | letture disco |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 34,06 | 27,00 | 64,1 | 106 | 24,77 | 23,2 | 2206 | 17987 | 6,44 | 0 |
| B' | 33,86 | 26,79 | 63,6 | 106 | 24,65 | 23,2 | 2252 | 17300 | 6,57 | 0 |
| C | 33,36 | 26,31 | 62,5 | 106 | 24,17 | 23,2 | 2234 | 16811 | 6,52 | 0 |
| D | 32,92 | 25,88 | 61,5 | 106 | 23,76 | 23,7 | 3424 | 0 | 9,96 | 0 |
| E | 33,23 | 26,11 | 62,0 | 106 | 23,89 | 23,5 | 2257 | 17313 | 6,59 | 0 |
| DC | 32,13 | 25,45 | 60,5 | 106 | 23,24 | 23,2 | 3424 | 0 | 9,96 | 0 |
| F | 31,22 | 24,48 | 58,1 | 106 | 22,37 | 23,1 | 3424 | 0 | 9,96 | 0 |

- Misurate: parete, replay (dal primo all'ultimo token), CPU del processo, contatori del motore, letture del processo.
- «Attesa della GPU» è il tempo che il motore passa ad aspettare il dispositivo: è il miglior indicatore disponibile del lavoro GPU, non il tempo GPU puro (indisponibile senza timestamp sul dispositivo).
- Copie RAM→VRAM: byte delle promozioni contati dal motore (stima del traffico PCIe in salita). Le letture degli shader dalla RAM non hanno un contatore: indisponibili qui.
- Hit HBM: nel motore ogni esperto instradato è servito dal dispositivo (258840 su 258840); circa il 73-76 % sta in VRAM, il resto è letto dalla RAM via PCIe.

## Cosa si vede

1. **Il riuso è il guadagno principale.** Senza riuso il motore salta quasi tutte le promozioni (17-42 mila richieste saltate per turno) e gli esperti caldi restano in RAM. Col riuso le promozioni scorrono e a regime il turno dura il 13-15 % in meno.
2. **WAVE32 e calcolo anticipato valgono 2-4 % ciascuno** e si sommano al riuso: F batte DC di circa 3 punti, DC batte D di circa 2-3.
3. **Nessuna differenza numerica** in nessun braccio.
4. **Limite di E**: in microfixture, con tutti gli esperti in VRAM, il calcolo anticipato costa il 4,3 % in più (oltre la soglia del 2 %). Qui il caso è misto e il saldo è positivo. Il limite resta.

## Limiti di questa prova

- La velocità del replay non è la velocità dei token visibili e non dice nulla sulla qualità: 278 e i passaggi si verificano solo in generazione libera.
- Bozze MTP imposte: 106 passi a quattro righe, accettazione 99,4 %. In generazione libera l'accettazione è circa 77 % e i passi sono di più e più corti.
- Una sola esecuzione per braccio. I vantaggi di C ed E (2-4 %) sono sopra il rumore misurato (0,6-1,2 %) ma con due soli campioni del controllo.
- Il braccio A non è misurato: upstream non ha un percorso a token imposti e, senza geometria e staging locali, WAVE32 e calcolo anticipato non si attivano.
- Altri processi di calcolo non miei giravano sul server durante le prove.

## Costo del banco

| Voce | Valore |
|---|---|
| Durata reale della serie (7 processi) | 54 minuti |
| Caricamento per processo | circa 5,5 minuti |
| Inferenza misurata per processo | circa 2 minuti (mele + tre magazzino) |
| Byte fisici letti dal disco a ogni caricamento | circa 80 GiB |
| Byte fisici letti durante i turni | 0-4 KiB |

**L'obiettivo «zero riletture dopo il primo caricamento» non è raggiunto.** Ogni processo rilegge gli esperti dal disco: la RAM non contiene insieme il pool del motore (72,5 GiB), l'helper dei pesi (37 GiB), la cache del modello di produzione e il resto. Il cambio di braccio nello stesso processo richiede una modifica al motore (ripristino di mappa, calore e code; due pipeline del down): non è ancora fatto.

## Passo successivo, già avviato

Suite del dossier in generazione libera, tre ripetizioni alternate, per B, D, DC e F. C ed E si leggono per differenza (DC − D, F − DC).
