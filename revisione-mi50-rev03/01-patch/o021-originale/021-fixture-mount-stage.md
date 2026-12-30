# Rapporto 021 · montaggio corretto della fixture O020 e misura della variante · CONCLUSO (misto −13,6 %; criterio congelato non soddisfatto per la soglia sulla collocazione tutto HBM)

24/12/2026 CET. Esecutore: Claude Code Opus 5.5 (claude-str-c07). Materiale: `esecuzioni/O021-fixture-mount-stage/` (`stato.json`, `manifest-021.json`, `o020/` copia verificata degli artefatti O020, `shaders/`, `SHA256SUMS-shaders`, `verifica/`, `lotto/`, `analizza-021.py`, `risultati-021.json`, `SHA256SUMS`).
**Verifica (CPU):** `cd <LAB>/str-c07/esecuzioni/O021-fixture-mount-stage && sha256sum -c SHA256SUMS && (cd o020 && sha256sum -c SHA256SUMS) && python3 -I analizza-021.py lotto | cmp - risultati-021.json`

## Preparazione (senza GPU)
- **Copia degli artefatti O020:** verificata con i 22 SHA di O020, tutti OK. Binario della fixture, shader della variante, sorgenti e condizioni di misura sono invariati rispetto a O020.
- **Directory shader di laboratorio** `shaders/`, preparata prima del container e montata in sola lettura su `/src/c/shaders`, che esiste già nel mount:
  - copia completa di `worktree-vulkan-stage-misto/c/shaders` (147 file), con sole 3 differenze rispetto all'originale;
  - `chain_moe.spv` = 8935e15a (wave, servizio);
  - `chain_flash_mixed_stage.spv` = e92213c3 (gate-up, servizio);
  - in più `chain_flash_split_stage.spv` = 69764cd6 (variante).
- **Identità del lotto:** immagine `sha256:5e98c65c…`, utente 1000:1000, `--cap-drop ALL`, `--read-only`, rete assente. Nessun privilegio aggiunto.
- **Controllo dei moduli nel container, senza GPU:** stesso layout dei mount, generato dalla stessa funzione `comando()` del lotto ma senza `--device`. I 147 moduli visti dentro `/src/c/shaders` coincidono con gli SHA attesi, come `/prova` (`misura-split`) e le rotte. Moduli dei bracci:
  - in comune: `qmatmul.spv` 450457af, `chain_moe.spv` 8935e15a, `chain_fetch.spv` c0b75aed;
  - controllo: pianificatore e92213c3;
  - variante: 69764cd6.
- **Controlli statici** (`verifica/statica.json`), entrambi garantiti:
  - **Righe escluse:** con l'id mascherato −1, `wave.comp:437` (`if (e < 0 || …) return;`) esce prima di `stage()`/`barrier()`. È un'uscita uniforme nel workgroup (una coppia per workgroup, `:433`), e le sole scritture di `hid` in mode 0 vengono dopo (`:477/506/540`). Il pianificatore scrive `masked` per ogni coppia, anche non owner, prima di `if(!owner)return`.
  - **Visibilità per i residenti:** `vkc_fetch` legge `regions`, scritta dal pianificatore. `hazard()` (`vk_chain.c:1279`) impone `barrier_now(ALL_STAGES, ALL_RW)` (`:1282`), una barriera di memoria globale da SHADER_WRITE, prima della copia. `masked` e `selected` sono quindi visibili al gate/up dei residenti registrato dopo. Fra copia e residenti non c'è nessuna dipendenza; il down legge `hid` e ottiene la barriera automatica.

## Lotto (unico, MI50 sotto flock, 10:17-10:18 CET)
- **Banco:** preflight standard superato, M40 libera (0 %, 0 MiB). Durante il lotto sclk fino a 1725 MHz, mclk 1000 MHz, junction al massimo 29 °C, VRAM al massimo 490 MiB. Dopo: nessun utente del render e VRAM 10 MiB. Banco rilasciato.
- **Verifiche numeriche:** fatte prima dei tempi, su ogni (collocazione, braccio):
  - uscite bit-identiche, sha `146336d7…`, uguale alla fixture archiviata;
  - righe intermedie `hid` identiche fra i due bracci;
  - L2 contro l'oracolo CPU 3,4e-7;
  - byte copiati uguali nei due bracci: 0 / 7.372.800 (8 parti) / 55.296.000 (60 parti), come atteso.
- **Ramo split usato:** la riga `[LAB] O020 split staging: shader=1 pipeline=1 masked=1` è stampata solo dentro il ramo di staging con la variante attiva. La fixture non ha un contatore per singola chiamata: è un limite.
- **Controllo = servizio:** stesso pianificatore, stessa barriera dopo la copia, un solo gate/up. La patch tocca solo i rami della variante.

## Risultati (µs per MoE a parete, inclusi registrazione, submit e attesa; 12 giri appaiati, 8 MoE per invio)
| Collocazione | Controllo (mediana) | Variante (mediana) | Differenza appaiata (mediana, IQR) | Giri − / + |
|---|---:|---:|---:|---:|
| Tutto HBM (0/40 coppie dalla RAM) | 726,7 | 747,7 | **+26,5** [−41,6; +69,0] (+3,6 %) | 6 / 6 |
| **Misto reale (6/40 coppie, 4 esperti dalla RAM)** | 1798,8 | 1557,1 | **−244,1** [−251,5; −226,7] (−13,6 %) | **12 / 0** |
| Tutto RAM (40/40) | 9237,2 | 9236,9 | −5,7 [−31,4; +29,8] (0,0 %) | 7 / 5 |

- **Misto:** il guadagno coincide con il tetto previsto (gate/up dei residenti ≈ 0,28 ms nascosto sotto la copia).
- **Tutto RAM:** nessun effetto, come atteso (nessun residente).
- **Tutto HBM:** +26,5 µs di mediana, con segni equilibrati e un IQR che attraversa lo zero. È compatibile con il costo di un dispatch e una barriera in più (la passata dei mancanti vuota), ma non è distinguibile dal rumore.
- **Timestamp GPU per operazione:** non presi. Il protocollo congelato in O020 li escludeva, perché la marcatura dopo ogni operazione potrebbe alterare la sovrapposizione.

## Esito rispetto al criterio congelato in O020
- **Condizione sul misto:** soddisfatta (12/12 giri negativi).
- **Condizione «non peggiora 0 e 2 oltre 2 %»:** soddisfatta per tutto RAM (0,0 %), **non soddisfatta per tutto HBM** (+3,6 % di mediana, anche se non significativo).
- **Quindi il guadagno non è confermato** secondo il criterio: non preparo il comando per il turno completo e non replico il lotto.
- **Stima d'incidenza (non misurata):** con le partizioni reali del 027 a 4 righe (95 % strati misti con mediana 6/40 coppie dalla RAM, 5 % solo residenti), circa −0,23 ms per strato. Su 43 strati q4-q51 sono ~−10 ms per forward a 4 righe, contro i ~20 ms per passo necessari. Gli strati con down Q8 e le altre righe non sono stati misurati.

## Prossimo passo (decisione di Astra)
- **Opzione A:** accettare il segnale del misto e autorizzare la preparazione della patch per il turno completo.
- **Opzione B:** chiedere prima una variante che salti la passata vuota (residenti o mancanti assenti) per eliminare il costo sul caso tutto HBM, che richiede di sapere sul dispositivo se ci sono mancanti (ad esempio un dispatch indiretto), e un nuovo lotto unico.
- **Senza autorizzazione:** nessuna inferenza completa e nessuna modifica ai servizi.
