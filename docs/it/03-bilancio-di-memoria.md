# Passo 3 — Bilancio di memoria: perché 32 GiB non bastano

Questo passo non contiene misure di velocità: contiene il conto che spiega
**perché** tutti i tentativi dei passi 5 e 6 andavano male. Chi salta questo
conto perde mesi a provare combinazioni di flag.

## Il conto, con il contesto nativo

Con la finestra nativa di 1.048.576 token e cache KV in FP16, il backend Vulkan
chiede:

| Voce | Occupazione |
|---|---:|
| Pesi del modello (Q4, dopo l'offload della PLE) | ~21,15 GiB (il backend ne dichiara 21.657,75 MiB) |
| Cache KV FP16 — attenzione | 20.480 MiB (20 GiB) |
| Cache KV FP16 — indice (`cache_idx_k_l*`) | 5.120 MiB (5 GiB) |
| Stato ricorrente | ~0,25 GiB |
| Buffer di calcolo | ~2,64 GiB |
| **Totale** | **~49 GiB** |

La scheda ne ha **32**. Il disavanzo è di circa 17 GiB: non è un problema di
regolazione fine, è una configurazione che **non può entrare**.

Nota sulla stima dichiarata in `study.json`: i 25 GiB di cache FP16 sono indicati
come **stima, non misura**, e la stima *esclude* stato ricorrente, buffer di
calcolo, pesi del modello, parte visiva e MTP opzionale. La conclusione scritta
allora è ancora la frase giusta da ricordare:

> La dimensione del modello da sola non stabilisce la fattibilità.

## Il primo spostamento obbligato: la tabella PLE

Qwen4 ha una *per-layer token embedding*: `per_layer_token_embd.weight`, circa
**10,73 GiB**. È una tabella di consultazione, non una matrice su cui si fanno
moltiplicazioni intense. Va quindi sulla CPU:

```
-ot per_layer_token_embd=CPU
```

Questo libera ~10,7 GiB di VRAM al costo di un accesso in RAM per token. È
l'unico spostamento che in questo lavoro si è rivelato gratuito.

## Il secondo: il proiettore visivo

Il `mmproj-BF16.gguf` (0,90 GB) viene tenuto sul lato CPU con
`--no-mmproj-offload` (flag `--host-mmproj` del banco di prova). Qwen4 su questa
macchina non è stato valutato sulle immagini, quindi il proiettore è un costo
puro: tenerlo fuori dalla VRAM è la scelta corretta.

## Le quattro strade possibili, e cosa prometteva ciascuna

Da qui nasce la matrice di profili del passo 5. Scritta prima delle prove, in
`evidence/perf/study.json`:

| Profilo | Idea |
|---|---|
| `cpu-experts` | **Tutti** gli esperti instradati e la PLE in RAM; alla MI50 resta solo il lavoro non-esperto. |
| `gpu-cache` | Stessi pesi, ma si regola una *cache degli esperti* in VRAM e la quota di mancati accessi calcolata dalla CPU. |
| `gpu-cache-numa0` | Come sopra, con RAM e thread forzati sul socket vicino alla GPU. |
| `selective-expert-offload` / `split` | Tenere in VRAM quanti più esperti statici il contesto nativo permetta. |
| `host-kv` | Lasciare i pesi sulla GPU e spostare **la cache KV** in RAM host (`--no-kv-offload`). |
| `MTP` | Misurare la testa speculativa integrata, *se* il contesto nativo entra, a parità di precisione. |

L'intuizione che alla fine ha vinto — spostare la **cache KV**, non gli esperti —
era già nell'elenco come `host-kv`. Il passo 5 mostrerà che su ROCm quella strada
funziona ma è lentissima; il passo 7 mostrerà che su Vulkan, fatta nel modo
giusto, è la soluzione.

## Perché spostare la cache KV è la mossa giusta (in retrospettiva)

Vale la pena dirlo in chiaro, perché è la lezione trasferibile a altri modelli
MoE a contesto lungo su schede piccole:

- I **pesi** vengono letti a ogni token e in modo imprevedibile (quali 8 esperti
  su 256 servono dipende dal token): devono stare nella memoria veloce.
- La **cache KV** viene letta in modo molto più regolare e, con Flash Attention,
  in blocchi: tollera meglio una memoria più lenta ma più grande.
- La cache KV è anche la voce **che cresce col contesto**: è l'unica che si può
  spostare una volta e non ripensare più quando il prompt si allunga.

Mettere gli esperti in RAM e la KV in VRAM è la scelta opposta, ed è esattamente
quella che nel passo 5 ha prodotto 0,66 token/s.
