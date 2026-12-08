# Errore numerico nelle proiezioni degli esperti di Qwen4 su AMD Instinct MI50

Studio di un caso italiano con llama.cpp, ROCm e Vulkan · 7 dicembre 2026


> **Nota editoriale.** Questo è il testo originale scritto sul server durante il
> lavoro, riprodotto senza modifiche. I suoi collegamenti relativi (`runs/…`,
> `download-…json`) puntano all'albero dell'esperimento sul server e qui non si
> aprono. Gli stessi file sono conservati in [`evidence/`](../../evidence/); la
> [traduzione inglese](paper-1-numerical-error-en.md) ha i collegamenti
> ricollegati. Per il racconto passo per passo vedi l'[indice](../it/INDICE.md).

## Sintesi

Alla domanda sulla giacenza di un magazzino, lo stesso Qwen4-35B-A3B ha trattato «ne riacquista 35» come un ingresso di 35 pezzi su ROCm e come un ingresso di zero pezzi in una risposta Vulkan. Per individuare dove divergono le due esecuzioni, abbiamo registrato la lettura del prompt sulla stessa GPU e ricalcolato alcune operazioni dai pesi quantizzati. Sul token «ne» i due backend scelgono gli stessi otto esperti nel primo strato. Eppure l’uscita del blocco si discosta dal suo riferimento in doppia precisione dello 0,70% su ROCm e del 58,19% su Vulkan. Riproducendo due moltiplicazioni interne agli esperti con input identici, l’errore Vulkan raggiunge il 67,72% e il 71,67%. Disabilitando il percorso di prodotto scalare intero, entrambi gli errori scendono sotto lo 0,000013%. Nel confronto sul prompt completo, la risposta Vulkan passa da 243 alla giacenza corretta di 278 e riconosce i 35 pezzi come un rientro. Conserva un errore di italiano e una falsa giustificazione matematica. Il cambiamento del risultato è osservato su un solo problema e l’opzione numerica agisce sull’intero processo.

## 1. Il caso del magazzino

> Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35. Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo.

La giacenza attesa è **278 pezzi**. Le casse contengono 391 pezzi, la vendita ne lascia 243 e il riacquisto ne aggiunge 35. Nel testo «ne» riprende «pezzi». Il 6 dicembre, su ROCm con microbatch 1 e cache KV in memoria host, il modello ha esplicitato che i 35 pezzi entrano in magazzino e ha calcolato 278. Il 7 dicembre, su Vulkan con microbatch 1 e KV mappata, ha assegnato al riacquisto un movimento pari a zero e ha risposto 243. Nella stessa risposta ha mescolato forme dell’italiano, forme dialettali e due caratteri cinesi. Una precedente risposta Vulkan a microbatch 32 aveva invece restituito 278 in lingua mista. Queste osservazioni distinguono due criteri verificabili separatamente, il segno del movimento e l’uso dell’italiano standard. [Risposta ROCm](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json) · [Controesempio Vulkan](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/screen-message.json) · [Risposta Vulkan a microbatch 32](../../evidence/perf/20261206-141838-qwen4-UD-Q4_K_M-gpu/screen-message.json)

## 2. Materiali e metodo

**Configurazione.** Una AMD Instinct MI50 da 32 GiB, architettura Vega 20 (`gfx906`), esegue entrambe le build di llama.cpp derivate da `74e7f44`. Il percorso Vulkan usa RADV e la build locale con supporto per la KV mappata. Il sistema riporta Linux `6.11.0-29-generic` e il pacchetto Mesa Vulkan `24.2.8-1ubuntu1~24.10.1`. Il confronto HIP usa ROCm 7.2. Tutti i processi leggono i medesimi shard SC117, revisione `e37cb4d`, formato GGUF `UD-Q4_K_M`. Tale sigla descrive una quantizzazione mista. Nel primo strato le matrici individuali `gate` e `up` sono IQ4_XS, la matrice `down` è Q5_K e i pesi del selettore degli esperti sono FP32. [Manifest dei pesi](../../evidence/perf/download-UD-Q4_K_M.json) · [Impronte del runtime](../../evidence/routing/runtime.sha256) · [Log degli operatori](../../evidence/routing/expert-op-vulkan/log.txt) · [Scheda di Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [Grafo del modello in llama.cpp](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/src/models/qwen4exp.cpp)

**Traccia a token fissati.** Abbiamo fornito alla CPU, a ROCm e a Vulkan gli stessi ID del prompt italiano. Abbiamo poi azzerato lo stato ed eseguito lo stesso procedimento sulla traduzione inglese, che contiene «buys back 35». Il test attraversa la sequenza un token alla volta e registra i punteggi degli esperti, gli otto ID scelti e i punteggi del token successivo. Il contesto è di 1.048.576 token, con microbatch 1, KV FP16 in RAM host e Flash Attention attiva. Le due sequenze complete misurano 70 e 67 token. Per l’analisi linguistica consideriamo i 48 e 45 token del messaggio utente, escluso il template. Su ciascun backend i 16 token di prefisso comuni, dopo l’azzeramento, producono punteggi finali identici bit per bit. [Input italiano](../../evidence/routing/it.json) · [Input inglese](../../evidence/routing/en.json) · [Registratore](../../evidence/routing/routing.cpp)

**Riferimento indipendente.** Per ciascun esperto, il blocco calcola due proiezioni dell’ingresso, `gate` e `up`, le combina tramite SwiGLU e applica `down`. La proiezione `gate` appartiene all’esperto già selezionato. Un’altra matrice, usata a monte dal *router*, assegna i punteggi ai 256 candidati. Per verificare l’intero blocco del primo strato abbiamo dequantizzato i pesi GGUF, ricalcolato le proiezioni in FP64 e sommato gli otto contributi pesati e il contributo dell’esperto condiviso. Ogni backend viene confrontato con il riferimento calcolato sul suo ingresso e sui suoi ID effettivi. Così un errore accumulato prima del blocco non altera il confronto aritmetico all’interno del blocco. [Ricostruzione del blocco](../../evidence/routing/first_layer.py) · [Analisi](../../evidence/routing/analyze.py)

**Isolamento delle moltiplicazioni.** Un secondo programma usa direttamente l’operatore GGML `MUL_MAT_ID`. L’ingresso è l’attivazione FP32 prelevata dalla traccia Vulkan al token «ne», ID 808, posizione 38 contando da zero. Gli ID degli esperti sono 155, 146, 236, 240, 251, 97, 93 e 129. Ogni esecuzione riceve gli stessi byte. Per provare `down`, abbiamo ricostruito la sua attivazione da `gate` e `up` in FP64, arrotondato una volta a FP32 e distribuito il medesimo input agli esecutori. Questo controllo separa l’errore proprio di `down` dalla propagazione degli errori delle due proiezioni precedenti. La variante Vulkan cambia una sola opzione di calcolo, `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`. [Preparazione dell’ingresso](../../evidence/routing/expert_fixture.py) · [Operatore isolato](../../evidence/routing/expert_op.cpp) · [Ambiente modificato](../../evidence/routing/expert-op-vulkan-float/invocation.json)

**Metrica.** L’errore relativo percentuale è **100 × ‖y − r‖₂ / ‖r‖₂**, dove *y* è l’uscita misurata e *r* il riferimento FP64. Per la prova su un’operazione, la norma è calcolata sui valori di uscita di tutti gli otto esperti concatenati. Il riferimento misura la fedeltà ai pesi memorizzati nel GGUF. Lo scarto introdotto producendo quel GGUF dal checkpoint di partenza è una quantità diversa.

## 3. Risultati

**Tabella 1. Errore relativo percentuale delle proiezioni del primo strato per «ne».** Le colonne Vulkan corrispondono ai valori `int dot: 1` e `int dot: 0` riportati dal runtime.

| Proiezione e pesi | ROCm 7.2 | Vulkan, attivo | Vulkan, disattivato |
|---|---:|---:|---:|
| gate · IQ4_XS | 0,544% | 67,72% | 0,0000114% |
| up · IQ4_XS | 0,605% | 71,67% | 0,0000126% |
| down · Q5_K | 0,946% | 0,0000205% | 0,0000205% |

Con il percorso intero attivo, l’errore di `gate` sui singoli esperti varia dal 64,45% al 75,14% e quello di `up` dal 66,50% al 78,40%. Con il percorso disabilitato tutte e otto le uscite di entrambe le proiezioni tornano entro lo 0,000015% dai rispettivi riferimenti. `down` mantiene lo stesso errore con i due percorsi. La misura isola un problema nella computazione di queste due proiezioni IQ4_XS per la configurazione osservata. Il confronto non localizza ulteriormente il difetto fra implementazione dello shader, compilazione del driver ed esecuzione hardware. [Valori per operazione e per esperto](../../evidence/routing/expert-op-comparison.json)

**Tabella 2. Errore relativo percentuale dell’intero blocco di esperti del primo strato.** Ogni riga usa i pesi del blocco e le attivazioni genuine della rispettiva sequenza. Il token inglese si trova alla posizione 39. La colonna Vulkan si riferisce al percorso intero attivo.

| Token osservato | CPU | ROCm 7.2 | Vulkan |
|---|---:|---:|---:|
| «ne» in «ne riacquista» | 1,90% | 0,70% | 58,19% |
| «back» in «buys back» | 0,84% | 0,48% | 39,69% |

Nel primo strato, sul token «ne», tutti e tre i backend selezionano gli stessi otto esperti. Nel secondo ROCm e Vulkan ne condividono cinque. A ogni posizione e per ciascuno dei 40 strati abbiamo verificato che il miglior candidato escluso non superasse il peggiore degli otto inclusi di oltre 0,000001 punti. Sia sui punteggi del backend sia su quelli ricalcolati in FP64 dal proprio ingresso, tutti i backend superano questo controllo nelle 1.920 decisioni italiane e nelle 1.800 inglesi. Gli insiemi scelti da ROCm e Vulkan coincidono in 70 decisioni italiane e in 83 inglesi. La coincidenza del gruppo e la correttezza della scelta rispetto ai punteggi misurano quindi proprietà diverse. Le decisioni appartengono a due singole sequenze correlate. [Tracce e risultati aggregati](../../evidence/routing/comparison.json)

![Esperti in comune fra ROCm e Vulkan sul token «ne» nei 40 strati](../../evidence/routing/routing-ne.png)

**Figura 1.** Sul token «ne» ROCm e Vulkan condividono 8 esperti su 8 allo strato 0, 5 su 8 allo strato 1 e zero agli strati 16, 20 e 21. Gli indici identificano gli esperti all’interno di ciascuno strato. La loro specializzazione linguistica resta indeterminata.

### Verifica sulla risposta completa

Abbiamo riproposto a Vulkan il caso fallito del 7 dicembre. Le due richieste sono identiche byte per byte, con seed 42. Gli argomenti del server coincidono, compresi microbatch 1, KV FP16 mappata, contesto nativo, thinking alto, temperatura 1, top-k 20 e top-p 0,95. Tra le variabili d’ambiente registrate cambia soltanto `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT`. Entrambe le generazioni terminano con `stop` e hanno 70 token di prompt e zero token recuperati dalla cache. [Invocazione originale](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/invocation.json) · [Invocazione con l’opzione attiva](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/invocation.json) · [Richiesta](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/screen-request.json)

**Tabella 3. Generazione sul caso storico, una risposta per configurazione.** La durata decorre dall’invio della richiesta al server già caricato. La velocità riguarda i token di uscita, incluso il ragionamento.

| Misura | Vulkan iniziale | Vulkan con percorso intero disattivato |
|---|---:|---:|
| Giacenza finale, pezzi | 243 | 278 |
| Movimento attribuito al riacquisto, pezzi | 0 | +35 |
| Token generati | 2.820 | 976 |
| Generazione, token/s | 34,96 | 37,98 |
| Durata della richiesta, s | 82,51 | 27,52 |

Con l’opzione attiva, la risposta identifica i «Pezzi riacquistati (rientro in magazzino)», calcola 243 + 35 e verifica 426 − 148 = 278. Il testo è leggibile in italiano e non presenta le forme dialettali evidenti del controesempio. Scrive però «dalla fine al inizio» e giustifica il riordino sostenendo che «somma e sottrazione sono commutative». L’espressione si può riordinare sommando le quantità con il loro segno. La sottrazione in generale non è commutativa. Nella nota conclusiva il modello accosta il riacquisto al reso di un cliente e introduce l’ipotesi estranea di un’ulteriore uscita, con risultato 208. Su questo caso il criterio di comprensione del riacquisto è soddisfatto, mentre rimangono errori nella forma e nella spiegazione. La risposta più breve contribuisce alla minore durata complessiva. Le due velocità descrivono sequenze di uscita differenti. [Risposta completa dopo la modifica](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/screen-message.json) · [Tempi prima](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json) · [Tempi dopo](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/result.json)

### Riscontro sul gateway di produzione

Abbiamo applicato l’opzione al solo profilo Vulkan di Qwen4 e inviato una richiesta all’API del gateway che serve OpenCode. Il corpo HTTP riproduce byte per byte la richiesta neutra archiviata al primo errore del gateway, con seed 42 e `cache_prompt=false`. Il processo effettivo usa microbatch 32, KV FP16 mappata e percorso intero disattivato. La chiamata esercita l’API del gateway. Il confezionamento di una nuova conversazione da parte della CLI di OpenCode rimane fuori dal perimetro di questa verifica. [Procedura di riproduzione](../../evidence/perf/verifica_gateway.py) · [Ricevuta e impronta del corpo HTTP](../../evidence/perf/receipt.json) · [Configurazione effettiva](../../evidence/perf/runner-effective.json) · [Verifica sul processo in esecuzione](../../evidence/perf/process-verification.json)

La risposta originaria aveva assegnato zero al riacquisto e indicato 243 pezzi. Il profilo modificato scrive «ingresso per il riacquisto» e ottiene **278 pezzi** con due calcoli corretti. Ha elaborato 70 token di prompt con zero token recuperati dalla cache e ne ha generati 1.248 a **36,65 token/s**, fino a `stop`. Nel testo non emergono le forme dialettali del controesempio, ma compare «Prova di parity (pari/dispari)». La dicitura «Prova di radice a 9 (dell'11 in base 9)» descrive impropriamente il successivo controllo modulo 9. Anche a microbatch 32 il modello comprende il movimento di magazzino, pur conservando imperfezioni di lingua e terminologia. [Risposta originale](../../evidence/italian/direct-message.json) · [Risposta dopo la modifica](../../evidence/perf/message.json) · [Misure del gateway](../../evidence/perf/result.json)

## 4. Interpretazione e limiti

Il selettore ha a disposizione punteggi che dipendono da tutto il calcolo precedente. Gli ID coincidenti nel primo strato, le proiezioni errate per quegli stessi ID e i gruppi diversi nello strato successivo sono compatibili con una divergenza che si propaga attraverso le attivazioni. Per attribuire ogni successivo cambio di esperti a queste sole proiezioni servirebbe un intervento selettivo all’interno del modello. Anche il controllo inglese presenta un errore numerico, pur avendo una sintassi diversa. Le due frasi non permettono di stimare l’affidabilità del modello in nessuna delle due lingue.

Il token «ne» è stato scelto dopo aver osservato l’equivoco nella risposta. In un modello causale, quando viene elaborato quel token, le parole successive «riacquista 35» non sono ancora presenti nel prefisso. I numeri misurano l’esecuzione di una moltiplicazione su un’attivazione reale. La risposta completa permette di valutare il significato attribuito all’intera frase. La disponibilità degli stessi pesi su tutti i backend controlla l’abliterazione e la quantizzazione tra le esecuzioni. Il loro effetto rispetto al checkpoint originale rimane aperto. Altri utilizzatori riportano intrusioni di lingue straniere anche con Qwen4 su configurazioni diverse. [Discussione con prove indipendenti](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)

## 5. Materiali per la riproduzione

Per verificare la tabella 1 senza ricaricare il modello, dalla cartella dell’esperimento si possono confrontare gli array FP32 salvati con il riferimento già archiviato. La procedura seguente legge i file esistenti e richiede Python con NumPy.

```python
from pathlib import Path
import numpy as np

run = Path("runs/20261207-qwen4-routing")
with np.load(run / "expert-op-input/reference.npz") as reference:
    for mode in ("rocm", "vulkan", "vulkan-float"):
        for op in ("gate", "up", "down"):
            ref = reference[op]
            data = run / f"expert-op-{mode}/{op}.f32"
            out = np.fromfile(data, dtype="<f4").reshape(ref.shape)
            error = 100 * np.linalg.norm(out - ref) / np.linalg.norm(ref)
            print(mode, op, f"{error:.8f}%")
```

Il registro degli input include gli ID e l’origine dei tensori. I file `index.tsv` di ogni backend associano posizione, nome e tipo del tensore alla porzione corrispondente di `trace.bin`. I manifest di invocazione e le impronte SHA-256 identificano gli eseguibili e le librerie da usare per una replica sulla stessa piattaforma. [Dati dell’ingresso](../../evidence/routing/expert-op-input/source.json) · [Parametri delle esecuzioni](../../evidence/routing/run.py) · [Manifest delle impronte](../../evidence/routing/runtime.sha256)

**Contributi.** Lele ha segnalato il comportamento in italiano, proposto di confrontare la selezione degli esperti e definito il criterio di arresto al primo controesempio. La strumentazione, i confronti numerici e la redazione sono stati realizzati con l’assistenza di Codex.
