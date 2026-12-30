# Rapporto 022 · split senza passata vuota (dispatch indiretti) · CONCLUSO (funzionale OK; criterio O021 non superato sul caso tutto HBM; O023 non avviato)

24/12/2026 CET. Esecutore: Claude Code Opus 5.5 (claude-str-c07). Materiale: `esecuzioni/O022-split-senza-passata-vuota/` (`stato.json`, `manifest-022.json`, `vk_chain-split-indiretto.patch`, `stage-split-indiretto.patch`, `src/`, `build/`, `shaders/` in sola lettura, `verifica/`, `lotto/`, `analizza-022.py`, `risultati-022.json`, `SHA256SUMS`).
**Verifica (CPU):** `cd <LAB>/str-c07/esecuzioni/O022-split-senza-passata-vuota && sha256sum -c SHA256SUMS && python3 -I analizza-022.py lotto | cmp - risultati-022.json`

## Variante (una sola)
- **Base:** O020, cioè gate/up dei residenti accanto alla copia e quello dei mancanti dopo la barriera.
- **Novità:** **due dispatch indiretti** di gate/up. Il pianificatore (`-DCOLI_FLASH_STAGE_SPLIT`, modulo 3a320812) scrive per ogni strato `{gx,gy,1}`, oppure `{0,gy,1}` se la passata non ha coppie:
  - lo scrive solo il workgroup 0, quindi un solo scrittore, nessuna corsa e nessun azzeramento esterno;
  - gli argomenti stanno a offset 0 (residenti) e 16 (mancanti) di un buffer di 32 byte.
- **Dipendenze** (`verifica/statica.json`):
  - subito dopo il pianificatore c'è una barriera globale da shader/transfer-write verso shader read/write e indirect-command-read (stadio DRAW_INDIRECT), registrata **prima** della copia;
  - i dispatch indiretti non hanno la barriera interna di `record_indirect`, che farebbe attendere la copia anche ai residenti;
  - fra strati e forward l'ordine scrittura-dopo-lettura è garantito da `vkc_barrier` all'inizio di ogni strato.
- **Nessun readback dalla CPU.** I gruppi calcolati sull'host sono confrontati con quelli passati al pianificatore, con errore se diversi. Senza il define il pianificatore è bit-identico a e92213c3.
- **Controllo:** `lab_stage_split=0`, con gli stessi comandi del servizio.

## Preparazione (senza GPU)
- **Layout:** directory shader completa in sola lettura (`shaders/`), identica a quella di O021 salvo il modulo split. Stesso preflight, stessa immagine (`sha256:5e98c65c…`) e stessi diritti di O021.
- **Moduli nel container:** i 147 moduli visti, il binario della fixture e lo split coincidono con gli hash attesi.

## Lotto unico (MI50 sotto flock, M40 libera; al termine nessun utente del render e VRAM 10 MiB)
- **Verifiche funzionali,** tutte superate:
  - uscite bit-identiche in 3 collocazioni × 2 bracci (sha `146336d7…`), `hid` identiche, L2 3,4e-7 contro l'oracolo;
  - byte copiati uguali nei due bracci;
  - **argomenti indiretti letti dopo ogni riscaldamento della variante:** tutto HBM residenti 1600 / mancanti 0, misto 1600/1600, tutto RAM 0/1600, cioè le passate vuote partono con 0 workgroup;
  - l'alternanza tutto HBM → misto → tutto RAM sulla stessa memoria si ripete a ogni giro, senza argomenti stantii.

| Collocazione (µs per MoE a parete, 12 giri appaiati) | Controllo | Variante | Differenza (mediana, IQR) | Giri − / + | O021 |
|---|---:|---:|---:|---:|---:|
| Tutto HBM | 741,7 | 773,2 | **+33,9** [−18,9; +66,8] (+4,6 %) | 4 / 8 | +26,5 (+3,6 %) |
| Misto reale (6/40 coppie) | 1570,4 | 1354,1 | **−214,5** [−217,8; −211,5] (−13,7 %) | 12 / 0 | −244,1 |
| Tutto RAM | 8470,3 | 8482,1 | +11,5 [−17,9; +54,5] (+0,1 %) | 5 / 7 | −5,7 |

## Esito rispetto al criterio congelato
- **Misto:** soddisfatto (12/12 giri).
- **Tutto RAM:** soddisfatto (+0,1 %).
- **Tutto HBM:** **non soddisfatto**, +4,6 % contro un massimo di +2 %.
- **Conseguenza:** **O023 (turno completo) non avviato**, come previsto dall'ordine.

## Collo di bottiglia (che cosa i dati dicono e che cosa no)
- **Non sono i workgroup vuoti:** la passata dei mancanti è ora lanciata con 0 workgroup (verificato), eppure il costo sul caso tutto HBM resta (+26,5 in O021, +33,9 qui).
- **Restano differenze fisse per strato** rispetto al servizio:
  - un secondo dispatch, ora indiretto;
  - il ciclo seriale del workgroup 0 del pianificatore su 40 coppie (letture dipendenti in VRAM), che sta prima della barriera da cui dipende tutto lo strato;
  - le scritture di `masked`.
  Il ciclo seriale è il candidato più probabile, perché anche il misto peggiora di ~30 µs rispetto a O021 e il tutto RAM di ~17 µs. È un'ipotesi: non ci sono timestamp GPU per operazione, esclusi dal protocollo perché altererebbero la sovrapposizione.
- **Separare queste cause richiederebbe un'altra variante,** che questo ordine non autorizza.

## Stima di incidenza (non misurata)
- **Dati:** partizioni reali del 027 a 4 righe, cioè 95 % di strati misti e 5 % di strati solo residenti.
- **Per strato:** circa −0,20 ms.
- **Per forward:** ~−9 ms a 4 righe sugli strati q4-q51. Non dimostra i 15 tok/s.

## Prossimo passo (decisione di Astra)
- **Opzione 1:** una variante che calcoli gli argomenti in parallelo (riduzione nel workgroup invece del ciclo di una sola lane) o che li derivi da conteggi già prodotti, con un nuovo lotto unico.
- **Opzione 2:** accettare il costo sul caso tutto HBM, raro a 4 righe (4,9 % degli strati) ma frequente a 2 righe (28,8 %), che richiede di rivedere il criterio.
