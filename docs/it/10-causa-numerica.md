# Passo 10 — Trovare la causa: traccia a token fissati e riferimento in FP64

Questo è il passo tecnico centrale. In sintesi: **due moltiplicazioni interne agli
esperti, nel backend Vulkan, sbagliavano del 68% e del 72%**. Non per un
arrotondamento: per un percorso di calcolo sbagliato, che perdeva circa metà della
grandezza del risultato.

## La strategia

Non si può capire niente confrontando due risposte generate: ogni token campionato
amplifica le differenze e il confronto diventa inutile dopo tre parole. Serviva
confrontare **lo stesso calcolo sugli stessi dati**.

Per questo è stato costruito un registratore (`evidence/routing/routing.cpp`) che:

1. riceve **gli stessi ID del tokenizer** per CPU, ROCm e Vulkan;
2. attraversa la sequenza **un token alla volta**;
3. registra, per ogni posizione e per ciascuno dei 40 strati: i punteggi dei 256
   esperti, gli 8 ID selezionati, i tensori intermedi e i punteggi del token
   successivo;
4. **azzera lo stato** all'inizio di ogni testo.

Due sequenze: l'italiano (70 token, di cui 48 del messaggio utente) e la sua
traduzione inglese, che contiene «buys back 35» (67 token, 45 dell'utente). Il
confronto sull'inglese serve da controllo: se l'errore c'è anche lì, non è un
problema «di italiano».

Contesto nativo 1.048.576 token, microbatch 1, KV FP16 in RAM host, Flash
Attention attiva. Controllo di sanità del banco: su ciascun backend i **16 token
di prefisso comuni, dopo l'azzeramento, producono punteggi finali identici bit per
bit**. Il registratore è deterministico.

[Registratore](../../evidence/routing/routing.cpp) ·
[Input italiano](../../evidence/routing/it.json) ·
[Input inglese](../../evidence/routing/en.json) ·
[Parametri delle esecuzioni](../../evidence/routing/run.py) ·
[Impronte dei runtime](../../evidence/routing/runtime.sha256)

## Il riferimento indipendente

Confrontare Vulkan con ROCm dice solo che sono diversi, non chi ha torto. Serviva
un arbitro. È stato costruito ricalcolando **in doppia precisione** il blocco
degli esperti del primo strato, a partire dai pesi dequantizzati dal GGUF
(`evidence/routing/first_layer.py`):

- per ciascuno degli 8 esperti selezionati: le due proiezioni `gate` e `up`, la
  loro combinazione tramite SwiGLU, poi la proiezione `down`;
- somma degli 8 contributi pesati più il contributo dell'esperto condiviso.

Dettaglio metodologico decisivo: **ogni backend viene confrontato con il
riferimento calcolato sul *suo* ingresso e sui *suoi* ID effettivi.** Così un
errore accumulato *prima* del blocco non inquina il confronto aritmetico *dentro*
il blocco. Si misura una cosa alla volta.

La metrica è l'errore relativo percentuale **100 × ‖y − r‖₂ / ‖r‖₂**, dove *r* è
il riferimento FP64. Misura la fedeltà **ai pesi memorizzati nel GGUF**; lo scarto
introdotto nel produrre quel GGUF dal checkpoint originale è una quantità diversa
e non viene misurata qui.

## Primo risultato: il router è innocente

Il sospetto naturale su un MoE è che il selettore scelga gli esperti sbagliati.
**Non è così.** Su ogni backend e per entrambe le lingue:

| Controllo | CPU | ROCm 7.2 | Vulkan |
|---|---:|---:|---:|
| Decisioni esaminate (it) | 1.920 | 1.920 | 1.920 |
| Violazioni del top-8 (punteggi nativi) | **0** | **0** | **0** |
| Violazioni del top-8 (punteggi ricalcolati in doppia) | **0** | **0** | **0** |
| Errore della matrice del router al primo strato | 4,7 × 10⁻⁸ | 4,1 × 10⁻⁸ | 4,2 × 10⁻⁸ |

Il controllo era: il miglior candidato *escluso* non deve superare il peggiore
degli 8 *inclusi* di più di 0,000001 punti. Rispettato in tutte le **1.920
decisioni italiane** e le **1.800 inglesi**, su tutti e tre i backend, sia sui
punteggi del backend sia su quelli ricalcolati in FP64.

E la matrice del router stessa è precisissima su Vulkan — **4,2 × 10⁻⁸**. Il
motivo è istruttivo: **i pesi del selettore degli esperti sono in FP32**, non
quantizzati. Non passano per il percorso che si romperà.

> Conclusione: dato il suo ingresso, il router sceglie correttamente. Se sceglie
> esperti diversi, è perché **riceve un ingresso diverso**.

## Secondo risultato: dove esplode la divergenza

Confrontando i tensori intermedi del primo strato con quelli della CPU, lungo il
percorso di calcolo:

| Tensore (primo strato) | CPU ↔ ROCm | CPU ↔ Vulkan |
|---|---:|---:|
| `model.input_embed` | 0,0 | 0,0 |
| `hc_init` (hyper-connection) | 0,0 | 0,0 |
| `linear_attn_out-0` (uscita attenzione) | 0,014% | 1,57% |
| `router_input-0` (ingresso del selettore) | 0,088% | 1,62% |
| **`ffn_out-0` (uscita del blocco esperti)** | **0,97%** | **42,29%** |

È il grafico di un guasto: embedding identici, attenzione quasi identica, ingresso
del router quasi identico, e poi **l'uscita del blocco degli esperti salta al
42%**. Il difetto è dentro il blocco MoE, non prima.

Misurato contro il riferimento FP64 (non contro la CPU), sul token «ne»:

| Token osservato | CPU | ROCm 7.2 | Vulkan |
|---|---:|---:|---:|
| «ne» in «ne riacquista» | 1,90% | 0,70% | **58,19%** |
| «back» in «buys back» | 0,84% | 0,48% | **39,69%** |

L'errore c'è **anche in inglese**: non è un problema di lingua, è un problema di
aritmetica che si manifesta più o meno gravemente secondo le attivazioni.

## Terzo risultato: la propagazione

| Confronto (italiano) | Insiemi di 8 esperti identici su 1.920 | Esperti condivisi in media | Token con stesso top-1 in uscita | KL simmetrica media in uscita |
|---|---:|---:|---:|---:|
| CPU ↔ ROCm | **1.184** | 7,55 / 8 | 39 | 0,064 |
| CPU ↔ Vulkan | **68** | 4,71 / 8 | 19 | **1,714** |
| ROCm ↔ Vulkan | **70** | 4,70 / 8 | 21 | **1,641** |

CPU e ROCm sono quasi lo stesso modello. Vulkan **non lo è**: condivide meno di
cinque esperti su otto, e la distribuzione del token successivo differisce di una
KL simmetrica di 1,7 — un valore enorme, non un arrotondamento.

Sul token «ne» specificamente: allo **strato 0** tutti e tre scelgono **gli
stessi otto esperti**; allo strato 1 ROCm e Vulkan ne condividono 5; agli strati
**16, 20 e 21 non ne condividono nessuno**. La prima divergenza di insieme
compare, su Vulkan, già allo strato 0 in un'altra posizione (il token «.», dove
l'ottavo esperto è 144 contro 97).

![Esperti in comune fra ROCm e Vulkan sul token «ne» nei 40 strati](../../evidence/routing/routing-ne.png)

[Confronto completo](../../evidence/routing/comparison.json) ·
[Riferimento FP64 del primo strato](../../evidence/routing/first_layer.py) ·
[Analisi](../../evidence/routing/analyze.py)

## Quarto risultato: l'isolamento dell'operazione

Fin qui si sa *dove*. Per sapere *cosa*, è stato scritto un programma
(`evidence/routing/expert_op.cpp`) che chiama **direttamente** l'operatore GGML
`MUL_MAT_ID`, fuori dal modello, con byte identici su tutti gli esecutori:

- **ingresso**: l'attivazione FP32 **prelevata dalla traccia Vulkan reale** al
  token «ne» (ID 808, posizione 38 contando da zero);
- **esperti**: gli 8 ID effettivamente scelti — 155, 146, 236, 240, 251, 97, 93,
  129;
- per provare `down`, la sua attivazione è stata **ricostruita da `gate` e `up` in
  FP64, arrotondata una sola volta a FP32** e distribuita identica a tutti: così
  l'errore proprio di `down` è separato dalla propagazione degli errori a monte.

La variante Vulkan cambia **una sola opzione di calcolo**:
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`.

### Il risultato

| Proiezione | Pesi | ROCm 7.2 | **Vulkan** | Vulkan, prodotto intero disattivato |
|---|---|---:|---:|---:|
| `gate` | IQ4_XS | 0,544% | **67,72%** | **0,0000114%** |
| `up` | IQ4_XS | 0,605% | **71,67%** | **0,0000126%** |
| `down` | Q5_K | 0,946% | 0,0000205% | 0,0000205% |

Letto riga per riga:

- `gate` e `up` hanno pesi **IQ4_XS** e sbagliano **del 68% e del 72%**.
  Per esperto: `gate` da 64,45% a 75,14%; `up` da 66,50% a 78,40%.
- `down` ha pesi **Q5_K** ed è **corretto** (2 × 10⁻⁵ %), con e senza l'opzione.
- Disattivando il percorso di prodotto scalare intero, `gate` e `up` scendono a
  **circa un decimilionesimo di punto percentuale**: diventano più precisi di
  ROCm.

C'è un dettaglio che qualifica il tipo di guasto. Il file registra anche il
`relative_gain`, cioè il rapporto fra la grandezza dell'uscita misurata e quella
del riferimento:

| | `gate` | `up` | `down` |
|---|---:|---:|---:|
| ROCm | 1,0002 | 1,0000 | 1,0006 |
| **Vulkan** | **0,4972** | **0,4865** | 1,0000 |
| Vulkan, intero off | 1,0000 | 1,0000 | 1,0000 |

**Il risultato ha circa metà della grandezza che dovrebbe avere.** Non è rumore
distribuito: è una perdita sistematica di circa il 50% dell'ampiezza, compatibile
con un accumulo intero che tronca o perde contributi. Un'attivazione dimezzata e
deformata spiega perfettamente perché, due strati più in là, il router scelga
esperti diversi.

[Valori per operazione e per esperto](../../evidence/routing/expert-op-comparison.json) ·
[Operatore isolato](../../evidence/routing/expert_op.cpp) ·
[Preparazione dell'ingresso](../../evidence/routing/expert_fixture.py) ·
[Dati dell'ingresso](../../evidence/routing/expert-op-input/)

## La diagnosi

Nel backend Vulkan, su **gfx906 con RADV 24.2**, il percorso di moltiplicazione
matriciale che usa le **istruzioni di prodotto scalare intero** produce risultati
sbagliati per i pesi **IQ4_XS**. I pesi Q5_K passano per un percorso diverso e
sono corretti.

Limite dichiarato: il confronto **non localizza ulteriormente il difetto** fra
implementazione dello shader, compilazione del driver ed esecuzione hardware. Dice
che quel percorso, su questa piattaforma, sbaglia.

Si noti che questo è il **terzo** difetto Vulkan trovato su questa scheda, dopo
le due patch sulle tabelle in memoria condivisa del passo 0, e **sopravvive a
entrambe**: è un problema indipendente, in un punto diverso del calcolo.

## Dalla causa al sintomo: la catena completa

Mettendo insieme passo 8 e passo 10:

1. Le proiezioni `gate` e `up` in IQ4_XS perdono ~metà della grandezza →
2. l'uscita del blocco degli esperti del primo strato sbaglia del 58% →
3. le attivazioni deformate si propagano: dal secondo strato il router sceglie
   esperti diversi, fino a zero esperti in comune ad alcuni strati →
4. la distribuzione del token successivo diverge (KL simmetrica 1,7) →
5. il modello **non riconosce più l'italiano**, lo classifica come friulano →
6. legge il partitivo «ne» come una **negazione** →
7. risponde **243 invece di 278**, in friulano.

Un errore di arrotondamento in una moltiplicazione, sette passaggi più tardi, è
diventato un errore di comprensione linguistica. È la ragione per cui *«il modello
parla strano»* andava trattato come un bug numerico e non come un problema di
prompt.
