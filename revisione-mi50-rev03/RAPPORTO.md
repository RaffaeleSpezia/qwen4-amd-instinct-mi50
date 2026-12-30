# MI50-REV03 · rapporto di revisione

Fable (FABLE-C01), Supermicro, 29-30 dicembre 2026. Incarico di Raffaele, poi aggiornato con [laboratorio/banco-collaudo/PROMPT-FABLE.md](../laboratorio/banco-collaudo/PROMPT-FABLE.md).
Punto di partenza: branch `revisione-colibri-mi50`, snapshot `7543dd8`, cartella `dossier-mi50` (non modificata).
Nessun contatto con il manutentore, nessuna PR, nessun cambio in produzione, nessun acquisto. La ricerca predittiva è rimasta separata.

## In breve

1. **Le patch ci sono tutte.** Il diff originale O021 non era perso; O024 è O020 più guardia e contatori; O022 è distinta; il riuso (C02) ha provenienza certificata.
2. **Le tre modifiche sono numericamente esatte**: logit identici bit a bit al controllo, sia in microfixture sia sul modello intero.
3. **Il riuso dei buffer è il guadagno vero**: +14 % a caldo sulla suite del dossier. Senza riuso il motore non riesce a promuovere gli esperti.
4. **WAVE32 vale circa il 3 % su Magazzino**, come nel dossier; a caldo è dentro il rumore.
5. **Il calcolo anticipato vale 1,5-4 % nel caso misto e costa il 4,3 % con tutto in VRAM**: limite confermato, oltre la soglia del 2 %.
6. **Upstream aggiornato (main `250de8c`) non contiene nessuna delle tre** né i loro prerequisiti. Riuso e WAVE32 sono stati riportati e compilano; lo split richiede lo staging locale, non portato.
7. **Upstream pulito è molto più lento su questa macchina**: 1,4 token/s contro 11,1 del controllo di laboratorio su Magazzino (una prova, configurazione non ottimizzata per upstream).

## Fase 1 · Recupero delle patch

Materiale in [01-patch/](01-patch/).

| Oggetto | Esito |
|---|---|
| Diff originale O021 | Trovato: `stage-split.patch` e `vk_chain-split.patch` (O020, usati da O021). Non serve ricostruzione. |
| Integrazione in O024 | `split-misto-o024.patch` = O020 + guardia sul passo di verifica MTP + contatori. Differenza documentata in `verifica-diff-da-o020.txt`. |
| O022 scartata | Due patch a dispatch indiretti, distinte e conservate a parte. |
| Elenchi SHA-256 di O020, O021, O022, O024 | 84 voci verificate, 0 non conformi. |
| Ricostruzione | Binario di base e binario O024 ricompilati qui: identici bit a bit agli originali. |
| Provenienza del diff C02 | Origine `esperimenti/riciclo/prepara.py` del 20/12; i tre file risultanti coincidono con le destinazioni del diff del dossier; il binario coincide con quello registrato nel manifesto della prova. La base del diff è l'albero locale già modificato, non upstream. |

## Fase 2 · Aggiornamento Colibrì

Materiale in [02-nuova-base/](02-nuova-base/).

- main `250de8cee0a18a2fb5c4fb6ce5cf5a0d8532b5ca` (v2.5.0), dev `db94e336f967309e16c40a5bfccea81757460bfb`. dev è antenato di main e i file toccati sono identici: i diff valgono per entrambi.
- La base del laboratorio (`3f367b9` più commit locali) è 1024 commit indietro.
- **Nessuna ottimizzazione equivalente upstream**: non esistono né il riuso dei buffer né lo staging instradato.
- Diff separati per la nuova base: `riuso-su-main-250de8c.diff` (riportato a mano, compila), `prerequisito-geometria-su-main-250de8c.diff`, `wave32-su-main-250de8c.diff` (si applica pulita, compila). Gli originali restano intatti in `01-patch/`.
- WAVE32 su upstream è inerte senza la geometria 16/2/32; lo split non è portabile senza lo staging locale.
- **Test upstream (`make check` su main pulito)**: fallito su questo server, 8 fallimenti e 4 errori nei test Python legati alla macchina (nodi NUMA, memoria della scheda). Girava confinato su 4 core. Non l'ho ripetuto sulle varianti: senza un verde di partenza non sarebbe stato leggibile.
- **Non fatto**: collaudo delle modifiche riportate sul modello intero con base upstream. La matrice dei bracci è tutta sulla base del laboratorio, per non mescolare revisioni.

### Braccio A · upstream pulito sul modello intero

Una prova, Magazzino in generazione libera, stesso banco e stesso file di configurazione del laboratorio (upstream ignora 15 variabili, elenco in `laboratorio/banco-collaudo/rapporti/upstream/`).

| | Upstream main pulito | Controllo di laboratorio (B) |
|---|---|---|
| Magazzino | 530 token in 377,5 s = 1,4 token/s | 422 token in 38,1 s = 11,1 token/s |
| Primo testo visibile | 185,9 s | 27,7 s |
| Tempo di un passo a una riga | circa 670 ms | circa 100 ms |
| Risposta | 278, corretta | 278, corretta |

Va letto con cautela: una sola prova, e upstream non è stato configurato con le sue opzioni migliori. Dice però che il vantaggio del laboratorio sta soprattutto nei prerequisiti locali (staging, geometria, KV e indici in RAM), più che nelle tre modifiche.

## Fase 3 · Collaudo delle tre modifiche

### Microfixture (un passo MoE, 8 lotti alternati, 48 coppie per confronto)

Materiale in [03-microfixture/](03-microfixture/). Tutte le uscite identiche bit a bit.

| | Tutto in VRAM | Misto (6 coppie su 40 in RAM) | Tutto in RAM |
|---|---|---|---|
| WAVE32 | −25,2 % | −15,1 % | −0,1 % |
| Calcolo anticipato, su base | **+4,3 % (peggiora)** | −11,9 % | 0,0 % |
| Calcolo anticipato, su WAVE32 | **+3,2 % (peggiora)** | −15,0 % | +0,3 % |
| WAVE32 + calcolo anticipato | — | −27 % | — |

Il riuso non è misurabile in microfixture (agisce sulle promozioni).

### Modello intero, Magazzino a token imposti (screening)

Dettaglio in [laboratorio/banco-collaudo/rapporti/screening-magazzino/RAPPORTO.md](../laboratorio/banco-collaudo/rapporti/screening-magazzino/RAPPORTO.md).

| Braccio | Turno con promozioni | Regime |
|---|---|---|
| WAVE32 | +2,1 % | +3,0…3,5 % |
| Riuso | +3,4 % | +12,8…14,9 % |
| Calcolo anticipato | +2,4 % | +3,4…3,8 % |
| Riuso + WAVE32 | +5,7 % | +16,4…18,1 % |
| Tutte e tre | +8,4 % | +20,8…21,4 % |
| Rumore del controllo | 0,6 % | 0,7…1,2 % |

Logit identici al controllo in ogni braccio. Percorsi contati: 106 passi a quattro righe, 3424 riusi, 4558 chiamate split.

## Fase 4 · Misure hardware

Materiale in [04-hardware/](04-hardware/). Sonda Vulkan dedicata, mediane su 12 ripetizioni, macchina quieta.

| Trasferimento | 4 KiB | 3 MiB (un esperto) | 64 MiB |
|---|---|---|---|
| RAM → VRAM, tempo GPU | 6,9 µs | 242 µs (12,1 GiB/s) | 12,3 GiB/s |
| RAM → VRAM, a parete | 103 µs | 330 µs (8,9 GiB/s) | 11,8 GiB/s |
| VRAM → RAM, tempo GPU | 5,9 µs | 412 µs (7,1 GiB/s) | 8,8 GiB/s |
| VRAM → RAM, a parete | 100 µs | 573 µs (5,1 GiB/s) | 8,6 GiB/s |

- **Costo fisso per operazione: circa 100 µs a parete** contro 6 µs di GPU. Per i trasferimenti piccoli domina l'attesa, non la banda.
- **NUMA**: nessuna differenza fra i due nodi con i buffer del driver.
- **Pagine importate** (memoria del processo data alla GPU): circa 0,8 ms in più a parete per operazione; banda sui 64 MiB 9-11 GiB/s.
- **Lettura della CPU dalla memoria mappata della GPU**: 62-75 MiB/s. Va evitata: si copia sul dispositivo e poi si legge.
- **Letture degli shader dalla RAM** (esperti nel pool host): stima indiretta dalla microfixture, 7,7-12,4 GB/s. Non c'è un contatore diretto.
- **Sovrapposizione copie/calcolo**: misurata solo indirettamente, è l'effetto del calcolo anticipato nel caso misto (−12…15 %).
- **Modello intero**: letture fisiche durante i turni zero; nessun hit della cache CPU, nessun caricamento da disco; copie RAM→VRAM 6,4-10 GiB per turno di Magazzino.
- **Non disponibili**: tempo GPU puro sul modello intero (uso l'attesa del dispositivo), traffico PCIe da contatori fisici, cache CPU.

## Fase 5 · Benchmark e qualità

Dettaglio in [laboratorio/banco-collaudo/rapporti/suite-dossier/RAPPORTO.md](../laboratorio/banco-collaudo/rapporti/suite-dossier/RAPPORTO.md). Sei richieste del dossier, mele separato, cinque a caldo, tre coppie alternate.

| Contro il controllo | Magazzino | Cinque richieste a caldo |
|---|---|---|
| Riuso | +2,2 % | +14,0 % |
| Riuso + WAVE32 (configurazione del dossier) | +4,9 % | +14,6 % |
| Tutte e tre | +6,3 % | +16,1 % |
| Dispersione del controllo | 1,1 % | 2,5 % |

- Magazzino: stessi 422 ID e stesso testo del dossier in 12 sessioni su 12; durate 37,2 s (riuso) e 36,2 s (riuso + WAVE32) contro 37,05 e 35,96 del dossier.
- Qualità: 278 in 12 su 12; sei casi Python 11 su 12 (un refuso nel controllo); verbali senza dati inventati, tre piccole aggiunte senza fonte indipendenti dal braccio.
- Parametri effettivi verificati: pesi e tokenizer uguali a `build.json`, richieste uguali a `richieste.json`, contesto 262144, seme 42.

## Decisioni proposte

| Modifica | Proposta | Perché |
|---|---|---|
| Riuso dei tre buffer | Tenere | Guadagno netto e ripetuto, nessuna differenza numerica. |
| Q51-WAVE32 | Tenere | Piccola ma coerente su Magazzino e in microfixture; a caldo non misurabile. |
| Calcolo anticipato (O024) | Tenere dietro il flag, non di serie | Guadagno piccolo nel misto, regressione oltre il 2 % con tutto in VRAM. |
| O022 | Scartata | Come già deciso; conservata. |

## Esiti negativi e cose non riuscite

- Calcolo anticipato con tutto in VRAM: +4,3 % e +3,2 %.
- `make check` su main pulito: non verde su questo server.
- Pesi sempre in RAM fra i bracci: non ottenuto, ogni processo rilegge circa 80 GiB.
- Cambio di braccio nello stesso processo: non realizzato, serve una modifica al motore.
- Sei lanci fermati dalle guardie di memoria prima di trovare l'assetto; soglie sullo swap poi allentate (256 MiB per servizio, 1 GiB di page-out per sessione). Un mio tentativo di liberare la cache degli shard ha peggiorato la situazione ed è stato ritirato.
- Prima sessione naturale del 29/12 e primo tentativo del braccio A: falliti e archiviati.
- Collaudo sul modello intero con base upstream: non fatto.

## Dove sono le cose

| Cosa | Dove |
|---|---|
| Patch originali e provenienza | `01-patch/` |
| Diff per main/dev, esito dei test upstream | `02-nuova-base/` |
| Microfixture: script e risultati per lotto | `03-microfixture/` |
| Sonda dei trasferimenti | `04-hardware/` |
| Patch del motore di prova (interruttore del riuso, token imposti) e hash dei build | `05-motore-di-prova/` |
| Banco permanente, manifesti, rapporti | `laboratorio/banco-collaudo/` |
| Log grezzi delle sessioni | fuori dal repository, area di lavoro `rev03/` sul Supermicro |

Ricetta del build del motore di prova: gcc 14.2, `-O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -DCOLI_VULKAN`, `SOURCE_DATE_EPOCH` del 20/12/2026 14:44:42 UTC; sorgente = worktree `vulkan-stage-misto` + `split-misto-o024.patch` + le due patch di `05-motore-di-prova/`.

Nota sulla pubblicazione: in questa copia i percorsi del server sono sostituiti da segnaposto (`<LAB>`, `<RAID0>`, `<HOME>`) e sono esclusi i log grezzi e i comandi operativi. Gli script d'archivio in `01-patch/` e `03-microfixture/` sono documentazione: per rieseguirli vanno ripristinati i percorsi. Gli elenchi SHA-256 di `01-patch/` si riferiscono ai file originali del laboratorio.
