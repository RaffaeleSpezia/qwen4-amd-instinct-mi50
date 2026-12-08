# Passo 1 — Il riferimento di partenza

Prima di misurare Qwen4 serviva un metro di paragone sulla **stessa** macchina,
con le **stesse** consegne. Senza questo, qualunque numero su Qwen4 sarebbe stato
privo di significato: 20 token/s è un buon risultato o un disastro? Dipende da
cosa faceva la macchina il giorno prima.

## Il modello di confronto

Il modello già in produzione sulla MI50, chiamato internamente **pippo38**: pesi
`Q4_K_M`, cache KV `Q8_0`, backend HIP su ROCm 7.2, contesto nativo 262.144 token.

## Le tre consegne del banco di prova

Sono le stesse che verranno usate su Qwen4 in tutti i passi successivi, e sono
definite in `scripts/probe.py`:

1. **`screen`** — il problema aritmetico di magazzino (70 token di prompt). Serve
   da controllo rapido: ha una risposta verificabile a mano.
2. **`coding`** — implementare una cache LRU con i suoi test (77 token di prompt).
   Serve a misurare una generazione lunga e a valutare la qualità del codice.
3. **`long-context`** — ritrovare una nota precisa dentro un testo di circa 16.000
   token. Serve a misurare la lettura del prompt e il recupero di un fatto.

## I numeri del riferimento

Misura del 6 dicembre 2026, una esecuzione per consegna:

| Consegna | Token generati | Generazione | Lettura prompt | Durata |
|---|---:|---:|---:|---:|
| Codice | 7.516 | **23,52 token/s** | — | 320,6 s |
| Testo lungo (15.970 token) | — | **21,45 token/s** | 229,1 token/s | — |

Il recupero della nota è andato a buon fine. Da qui la soglia operativa: **Qwen4
doveva stare sopra 10 token/s per essere considerato utilizzabile, e sopra ~20
per essere competitivo con ciò che c'era già.**

[Risultato della misura](../../evidence/perf/20261206-103009-pippo38/result.json) ·
[Revisione di qualità](../../evidence/perf/20261206-103009-pippo38/review.json)

## Un avvertimento registrato subito

Nello stesso file di studio è annotato un limite delle misure storiche su CPU
dello stesso server (GLM: 4,6 / 5,4 / 4,5 / 1,1 token/s secondo la disposizione
NUMA e il numero di thread):

> Modello diverso; le cifre su CPU non predicono la velocità di un MoE come
> Qwen4. Il vecchio `confronto_runtime.py` imponeva tetti all'uscita: i risultati
> di qualità e completamento che ne derivano vanno rivalutati.

È un dettaglio metodologico che conta: **un benchmark con un tetto all'uscita non
misura la qualità di un modello**, perché gli tronca il ragionamento. Per questo
tutti i profili di Qwen4 girano con `--predict -1` e `--timeout -1`.

## Le fonti consultate prima di cominciare, e perché sono state scartate

| Fonte | Valutazione registrata |
|---|---|
| `strata-gfx906` (binari precompilati) | Linea di base AVX2: **incompatibile** con questi Xeon. Servirebbe una build AVX verificata a parte. |
| `llama.cpp-rdna-lab` | Kernel specifici per RDNA, hardware diverso, precisione di cache alterata. Nessuna affermazione sulle prestazioni MI50. |
| Fork `MI50-llama.cpp` di Martin1701 | Possibile confronto successivo; contesto, precisione e frequenze pubblicati sono diversi da questo server. |
| `moe-cache.md` di llama.cpp (cache nativa degli esperti MoE) | Già presente nel sorgente installato; il supporto effettivo a Qwen4 su HIP e la velocità restavano da verificare in locale. |

[Elenco delle fonti e valutazione](../../evidence/perf/study.json)
