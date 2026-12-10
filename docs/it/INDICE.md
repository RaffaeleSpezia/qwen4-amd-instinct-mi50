# Qwen4 sulla MI50 — documentazione a passi

Ricostruzione passo per passo del lavoro svolto sul server, dalle prime prove
lente fino alla configurazione di produzione. Ogni pagina descrive che cosa è
stato fatto, quali prove sono state eseguite, quali risultati hanno dato e quali
verifiche li sostengono — compresi i tentativi falliti, che sono la maggior parte.

## Il percorso in una riga

**0,66 token/s su ROCm → 3,36 su Vulkan → 37,59 con la cache KV mappata in RAM →
risposta sbagliata in friulano → due moltiplicazioni IQ4_XS sbagliate del 68% →
una variabile d'ambiente → 278 corretto a 36,65 token/s.**

## Preparazione

| | Passo | In sintesi |
|---|---|---|
| 0 | [Hardware, sistema e vincoli](00-hardware-e-sistema.md) | MI50 32 GiB gfx906, Xeon **senza AVX2**, RADV 24.2. Due patch Vulkan già necessarie prima di cominciare. I vincoli di Lele. |
| 1 | [Il riferimento di partenza](01-riferimento-di-partenza.md) | Pippo38: 23,52 token/s sul codice. La soglia da battere: 10 minimo, 20 desiderati. |
| 2 | [Modello e integrità](02-modello-e-integrita.md) | SC117 `e37cb4d`, Q4 e Q5 verificati con SHA-256. L'architettura letta dal GGUF. Sei verifiche di identità. |
| 3 | [Bilancio di memoria](03-bilancio-di-memoria.md) | ~49 GiB necessari su una scheda da 32. Perché la cache KV è la cosa giusta da spostare. |
| 4 | [Compilare llama.cpp](04-compilazione.md) | Tre build dal commit `74e7f44`. Il fallimento per un `rg` mancante. La modifica allo shader per gfx906. |

## Prestazioni: dal lento all'ottimo

| | Passo | In sintesi |
|---|---|---|
| 5 | [Screening su ROCm](05-screening-rocm.md) | Sedici profili, uno solo arrivato in fondo: **0,66 token/s**. Qui «girava male». |
| 6 | [Vulkan, primo tentativo](06-vulkan-primo-tentativo.md) | **3,36 token/s**. VRAM satura al 98%, bus PCIe usato allo 0,4%. La GPU aspettava. |
| 7 | [**La cache KV mappata in RAM**](07-ottimizzazione-kv-mappata.md) | **37,59 token/s: 11,2×**, risposta identica byte per byte. La patch, il meccanismo, la diagnostica. |

## Il problema italiano: dal sintomo alla causa

| | Passo | In sintesi |
|---|---|---|
| 8 | [La regressione italiana](08-regressione-italiana.md) | «Magnazîn al ricev», **243 invece di 278**. Il ragionamento interno rivela: il modello crede che l'input sia friulano e legge «ne» come negazione. |
| 9 | [Escludere le cause facili](09-esclusione-cause-facili.md) | File, tokenizer, prompt, temperatura, microbatch, MTP: sei sospettati eliminati. La temperatura zero **peggiora**. |
| 10 | [**La causa numerica**](10-causa-numerica.md) | Traccia a token fissati, riferimento in FP64, isolamento di `MUL_MAT_ID`: `gate` e `up` in IQ4_XS sbagliano del **67,72%** e **71,67%**, perdendo metà della grandezza. |
| 11 | [La correzione e le verifiche](11-correzione-e-verifiche.md) | `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`: errori a 0,00001%, **278** corretto, in isolamento e sul gateway. Quello che **non** ha risolto. |

## Validazione dopo la correzione

| | Passo | In sintesi |
|---|---|---|
| 12 | [Validare l'italiano](12-validazione-italiano.md) | Cinque consegne, protocollo e valutazione cieca: **15 criteri su 17**, intrusioni di lingua in 4 risposte su 5. `xhigh` non cura. |
| 13 | [La cache KV a 32k, 64k, 128k](13-cache-kv-lunga.md) | Lettura a freddo da 3,5 a 23,75 minuti; generazione da 30,1 a 23,3 token/s; riuso del prefisso **esatto** (88 token nuovi). |
| 14 | [La testa finale e la controprova ROCm](14-testa-finale-e-controprova-rocm.md) | «entro» al **98,73%** di probabilità, aritmetica corretta a 10⁻⁶: il residuo **non è più Vulkan**. ROCm muore in rocBLAS. |

## Conclusioni

| | Passo | In sintesi |
|---|---|---|
| 15 | [**La configurazione finale**](15-configurazione-finale.md) | Comando completo, ambiente, catalogo, impronte, tutte le prestazioni, come ripetere una prova. |
| 16 | [Questioni aperte e riscontri esterni](16-questioni-aperte.md) | Le intrusioni di lingua sono documentate su RTX 5080, BF16, FP8 e greedy: **non sono della MI50**. Sette controlli ancora da fare. |
| 17 | [Metodo e lezioni](17-metodo-e-lezioni.md) | Le sette regole che hanno funzionato, le cinque trappole, e perché un difetto «linguistico» va trattato prima come un bug numerico. |
| 18 | [Era il driver](18-verifica-driver.md) | Mesa RADV 24.2.8 sbaglia IQ4_XS sul prodotto intero; 25.2.8, 26.3.1 e 26.3.2 sono corretti con la stessa build. Usate Mesa ≥ 25.2.8. |

**La storia intera in forma didattica:** [Lezione](LEZIONE.md) · **Controlli riutilizzabili:** [suite di validazione](../../scripts/validation/LEGGIMI.md)

*Separata dalla storia di Qwen4:* [Appendice — MI50 e driver Mesa, per altri modelli](APPENDICE-MI50-ALTRI-MODELLI.md)

## I due paper originali

Scritti sul server durante il lavoro, in italiano:

- [**Errore numerico nelle proiezioni degli esperti di Qwen4 su AMD Instinct
  MI50**](../papers/paper-1-errore-numerico-it.md) — lo studio della causa
  numerica. [PDF](../papers/paper-1-errore-numerico-it.pdf)
- [**Italiano, ragionamento e cache KV di Qwen4 sulla MI50 dopo la correzione
  Vulkan**](../papers/paper-2-italiano-cache-kv-it.md) — la validazione
  applicativa. [PDF](../papers/paper-2-italiano-cache-kv-it.pdf)

## Per chi vuole solo installare

[**Il vademecum**](../../VADEMECUM-it.md) — la procedura essenziale, senza la
storia.
