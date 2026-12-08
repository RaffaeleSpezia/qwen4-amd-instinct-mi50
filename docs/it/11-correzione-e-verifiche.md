# Passo 11 — La correzione e le sue verifiche

La correzione è **una variabile d'ambiente**:

```
GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1
```

Applicata **solo** al profilo Vulkan di Qwen4, tramite il catalogo:

```json
"serving": {
  "vulkan_integer_dot_product": false
}
```

Il runner traduce quel campo nella variabile d'ambiente. Nessun altro modello
sulla macchina viene toccato: gli altri non usano pesi IQ4_XS su quel percorso, e
la disattivazione ha un costo prestazionale che non c'è motivo di pagare altrove.

## Verifica 1 — Il caso già fallito, in isolamento

Secondo il criterio del passo 0, la correzione va verificata **sul caso che era
fallito**, non su un caso nuovo. La prova rifà esattamente l'esecuzione da 243:

- richieste **identiche byte per byte**, seed 42;
- argomenti del server coincidenti: microbatch 1, KV FP16 mappata, contesto
  nativo, thinking alto, temperatura 1, top-k 20, top-p 0,95;
- fra le variabili d'ambiente registrate **cambia soltanto**
  `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT`;
- entrambe le generazioni terminano con `stop`, 70 token di prompt, zero token
  recuperati dalla cache.

| Misura | Vulkan iniziale | **Vulkan, percorso intero disattivato** |
|---|---:|---:|
| **Giacenza finale** | **243** ✗ | **278** ✓ |
| Movimento attribuito al riacquisto | 0 | **+35** |
| Token generati | 2.820 | 976 |
| Generazione | 34,96 token/s | **37,98 token/s** |
| Durata della richiesta | 82,51 s | **27,52 s** |

Con l'opzione attiva il modello scrive «**Pezzi riacquistati (rientro in
magazzino)**», calcola 243 + 35 e verifica con 426 − 148 = 278. Il testo è
leggibile in italiano e **non presenta le forme dialettali evidenti del
controesempio**.

I 2.820 token della prima esecuzione contro i 976 della seconda sono di per sé un
segnale: il modello sbagliato ragionava tre volte più a lungo per arrivare alla
risposta sbagliata.

[Invocazione originale](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/invocation.json) ·
[Invocazione corretta](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/invocation.json) ·
[Risposta corretta](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/screen-message.json) ·
[Tempi prima](../../evidence/perf/20261207-094700-qwen4-UD-Q4_K_M-gpu/result.json) ·
[Tempi dopo](../../evidence/perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/result.json)

### Quello che la correzione **non** ha sistemato

Va scritto, perché è il punto in cui è facile dichiarare vittoria troppo presto.
Nella stessa risposta corretta il modello:

- scrive «**dalla fine al inizio**» (dovrebbe essere *all'inizio*);
- giustifica il riordino dei termini sostenendo che «**somma e sottrazione sono
  commutative**». L'espressione si può riordinare sommando le quantità **col loro
  segno**; la sottrazione in generale **non** è commutativa;
- nella nota conclusiva accosta il riacquisto al reso di un cliente e introduce
  un'ipotesi estranea di un'ulteriore uscita, con risultato 208.

Il criterio di comprensione del riacquisto è soddisfatto. **Gli errori di forma e
di spiegazione restano.**

## Verifica 2 — Sul gateway di produzione

La prova isolata usa microbatch 1; la produzione usa 32. Serviva una verifica
sulla configurazione reale.

- L'opzione è stata applicata **al solo profilo Vulkan di Qwen4** nel catalogo.
- È stata inviata all'API del gateway una richiesta il cui **corpo HTTP riproduce
  byte per byte** quella archiviata al primo errore, con seed 42 e
  `cache_prompt=false`.
- Impronta del corpo, identica nei due audit del gateway:
  `8281e2d4bd5eb13205d939cbbc61c171eda5fc1ccbc3fa55506246bc83e181c5`.

| Misura | Valore |
|---|---:|
| **Giacenza finale** | **278** ✓ |
| Token di prompt / dalla cache | 70 / 0 |
| Token generati | 1.248 |
| Generazione | **36,65 token/s** |
| Terminazione | `stop` |

Il modello scrive «**ingresso per il riacquisto**» e arriva a 278 con due calcoli
corretti.

### La verifica sul processo in esecuzione

Non basta che il catalogo dica la cosa giusta: va controllato che il processo che
sta davvero rispondendo abbia davvero quella configurazione. Letta da `/proc`:

| Proprietà | Valore verificato |
|---|---|
| Eseguibile | `runtimes/mi50-vulkan-mapped-kv/llama-server` |
| `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` | `1` |
| `GGML_VK_MAPPED_KV` | `1` |
| `GGML_VK_ALLOW_SYSMEM_FALLBACK` | `1` |
| `n_ctx` | 1.048.576 |
| `n_predict` | −1 |
| `ubatch_size` | 32 |
| `reasoning_effort` / `reasoning_budget` | `high` / −1 |
| `inference_timeout` | −1 |
| `cache_k` / `cache_v` | `f16` / `f16` |

[Procedura di riproduzione](../../evidence/perf/verifica_gateway.py) ·
[Ricevuta e impronta del corpo HTTP](../../evidence/perf/receipt.json) ·
[Configurazione effettiva del runner](../../evidence/perf/runner-effective.json) ·
[Verifica sul processo](../../evidence/perf/process-verification.json) ·
[Risposta di produzione](../../evidence/perf/message.json)

### Quello che resta, anche qui

Nel testo di produzione compare «**Prova di parity** (pari/dispari)» — un
anglicismo — e la dicitura «Prova di radice a 9 (dell'11 in base 9)» descrive in
modo **improprio** il successivo controllo modulo 9.

## Il bilancio della correzione

| | Prima | Dopo |
|---|---|---|
| Errore `gate` / `up` in IQ4_XS | 67,72% / 71,67% | **0,0000114% / 0,0000126%** |
| Risposta al problema di magazzino | 243 ✗ | **278** ✓ |
| Comprensione del partitivo «ne» | negazione | **partitivo** ✓ |
| Forme dialettali evidenti | presenti | **assenti** |
| Intrusioni di altre lingue | presenti | **ancora presenti** |
| Errori di grammatica e terminologia | presenti | **ancora presenti** |
| Velocità | 34,96 token/s | **37,98 token/s** (+8,6%) |

La correzione ha risolto **il difetto di significato** e ha eliminato il dialetto
marcato. Non ha risolto l'italiano in generale. Il passo 12 misura quanto resta, e
il passo 14 dimostra che il residuo **non è più un problema di Vulkan**.

Nota sulla velocità: disattivare il prodotto scalare intero, su questo carico, non
è costato prestazioni — ne ha guadagnate, probabilmente perché la risposta
corretta è più breve. Non è una misura di throughput del kernel.
