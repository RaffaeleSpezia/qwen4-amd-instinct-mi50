# Rapporto 024 · split misto sul turno reale · CONCLUSO (6/6 turni validi; mele bit-identico; cinque a caldo: minimo 15,14 tok/s; nessuna adozione)

24/12/2026 10:32-10:42 CET. Esecutore: Claude Code Opus 5.5 (claude-str-c07). Esperimento di laboratorio, non promozione al servizio.
- **Build e patch:** `esecuzioni/O024-split-misto-turno-reale/` (`split-misto-o024.patch`, `src/`, `build/qwen38`, `shaders/` in sola lettura, `stato.json`, `SHA256SUMS`).
- **Prova:** `archivio-vulkan-hip/STR-C07-024-SPLIT-MISTO/` (`manifest-024.json`, `esegui.py`, `suite.py`, `serie.py`, `misura.py`, `qualita-024.py`, `suite-split-misto/`, `misure.json`, `qualita-024.json`, `SHA256SUMS`, `SHA256SUMS-esito`).

## Riferimento dichiarato prima del lancio
- **P32:** profilo di servizio a tetto 32, nelle serie archiviate **R1 e R2** (`CLAUDE-WAVE32-REPLICA-01`). Binario a06b8b7a, wave 8935e15a, gate-up e92213c3, stesse sei richieste, seed 42, top-k 20, top-p 0,95, T 1, MTP originale, contesto 262144, KV FP16 in RAM, M40 spenta. Il controllo non è stato ripetuto.
- **Differenze rispetto al riferimento:**
  - binario = base ricostruita a06b8b7a (O017) + sola patch O024, con flag `COLI_LAB_SPLIT_MISTO=1`;
  - directory shader di laboratorio in sola lettura (quella di O021, con split 69764cd6);
  - contatore host su file;
  - lock posseduto all'esterno con gestione dell'helper, come in O013/O017;
  - cancello dopo mele.

## Build e guardia
- **Selezione:** lo split si attiva solo se valgono tutte le condizioni:
  - flag attivo;
  - `lab_split_verify`, impostato nell'host in `q38_spec_step` solo attorno al forward di verifica MTP;
  - S == 4;
  - gate/up Q4_K (112) e down Q5_1 (107) nel ramo di staging ordinario.
  Tutto il resto segue il percorso originale (prefill, bozze, S ≠ 4, strati Q8). Nessun readback e nessun cambio al modello.
- **Meccanismo:** identico a O020/O021. Il diff da O020 è solo guardia e contatori (`verifica-diff-da-o020.txt`); la microfixture O021 chiusa aveva dato uscite bit-identiche e non è stata ripetuta.
- **Ordine di memoria:** dato dalle barriere Vulkan (hazard SHADER_WRITE → ALL_RW prima della copia, `vkc_barrier` fra le passate, hazard su `hid` prima del down), non dal solo ordine dei comandi.
- **Binario eseguito:** `43644796…`, collegato a `backend_vulkan.o` 008ac56a e `vk_tier.o` cb5c60c2 come la base. Nel disassemblato `lab_split_verify` ha una sola scrittura a 1, una a 0 e un solo confronto (`verifica-guardia-binario.txt`).

## Risultati
- **Validità della sessione:** rc 0, nessuna guardia, servizi sani. Zero letture fisiche e zero page-out in ogni richiesta. Swap del gruppo 0, VRAM al massimo 30,69 GiB come R1/R2, temperatura al massimo 30 °C. Banco rilasciato: helper fermato, MI50 a 10 MiB, render chiuso.
- **Cancello su mele (controllo contro regressione):**
  - 77 ID identici al riferimento (R1 = R2 = P64), risposta 32, stesso `answer_sha` 4da7cd0b;
  - **645 chiamate split** = 15 forward a 4 righe × 43 strati q4-q51; 0 chiamate idonee per forma fuori dal verify; 1296 chiamate di staging in tutto.
- **Contatori a fine sessione:** 15.867 chiamate split su 35.376 di staging.

| Caso | R1 | R2 | **O024** | Intervalli O024 | Testo |
|---|---:|---:|---:|---:|---|
| Mele, primo turno (fuori dal conteggio a caldo) | 13,59 | 13,71 | **13,87** | 30 | identico a R1/R2 |
| Magazzino | 15,84 | 15,38 | **16,05** | 146 | **identico a R1/R2** (d4373e79) |
| Acqua | 14,27 | 16,06 | **16,33** | 151 | diverso (già diverso fra R1 e R2) |
| Python | 15,24 | 14,93 | **15,24** | 361 | diverso |
| Richiamo | 15,59 | 14,51 | **15,14** | 66 | diverso |
| Verbale | 14,68 | 13,85 | **15,83** | 146 | diverso |
| Cinque a caldo: mediana / minimo / aggregata | 15,24 / 14,27 / 14,93 | 14,93 / 13,85 / 15,01 | **15,83 / 15,14 / 15,64** | 870 | |

- **Denominatore:** 5 casi a caldo, tutti completati e qualificati. tok/s visibili nativi (`velocita.py`).
- **Confronti diretti** (stesso testo, stessi intervalli):
  - mele +1,2/+2,1 % rispetto a R2/R1;
  - magazzino +4,4/+1,3 % rispetto a R2/R1.
- **Gli altri quattro casi** seguono traiettorie testuali diverse, una variazione già presente fra R1 e R2. Non è un controesempio attribuibile alla patch: la patch dà uscite MoE bit-identiche e mele e magazzino coincidono token per token.
- **TTFT:** a caldo identico al riferimento (6,6-9,4 s). Su mele 33,6 s contro 27,5/27,1, con prefill del motore invariato (650 ms/forward). Lo stesso scarto era comparso in O017 senza alcuno split, e il ramo non entra nel prefill (0 chiamate fuori dal verify). Non è attribuito alla patch e resta da spiegare.

## Qualità
- **Giudizio automatico** (`giudizio-testo.py`) senza problemi su tutti e sei i casi: 32, 278, 30, richiamo Mara/Ginestra, verbale venerdì/sala verde.
- **Test Python:** `primo_unico` supera i casi in un contenitore senza rete.
- **Verbale, letto per intero:**
  - decisione, motivazione (il pianista) e sala sono corretti;
  - nessuna unanimità inventata e nessun cambio di sede;
  - aggiunge però «a partire dalla prossima riunione» e «nuovo orario», assenti dalla fonte. È una forma più lieve del controesempio P64 («dalla prossima settimana»).
  - **Qualifica:** accettabile con riserva. Non è attribuibile alla patch: il testo varia già fra le repliche P32.

## Limiti
- Un solo campione per prompt.
- La velocità a caldo non è confrontabile caso per caso dove i testi divergono.
- Le misure sul singolo strato non dimostrano da sole i 15 tok/s.
- Il costo sugli strati solo residenti (+26,5 µs in microfixture) è incluso nel turno ma non isolato.

## Esito
- **Funzionale e numerico:** il ramo è attivo dove atteso e mele e magazzino sono identici token per token.
- **Velocità:** sulla serie a caldo tutti e cinque i casi sono ≥ 15,14 tok/s visibili (R1 minimo 14,27, R2 13,85).
- **Nessuna adozione automatica:** il criterio di adozione O021/O022 resta invariato e non superato dalla microfixture tutto HBM. La decisione spetta ad Astra.
