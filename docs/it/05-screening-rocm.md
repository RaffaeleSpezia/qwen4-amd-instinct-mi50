# Passo 5 — Lo screening dei profili su ROCm: qui «girava male, era lento»

Questo è il passo che l'utente ricorda come «prima girava male, era lento». I
numeri spiegano perché: **sedici profili provati, uno solo arrivato in fondo, a
0,66 token/s.** Con la soglia minima a 10 token/s, il verdetto di quel pomeriggio
fu di *non* mettere Qwen4 in produzione.

Ogni profilo ha avuto **una** esecuzione, con la consegna `screen` (il problema di
magazzino, 70 token di prompt), contesto nativo, KV FP16, backend HIP su ROCm 7.2.

## Primo giro: Q5 — nessun profilo completato

Sette profili su `UD-Q5_K_XL`, tutti terminati con codice di uscita 1:

| Profilo | Argomenti |
|---|---|
| `experts-ram` | `--profile cpu-experts --ubatch 128` |
| `cache-1GiB` | `--profile gpu-cache --cache-mib 1024 --ubatch 128` |
| `cache-2GiB-numa0` | `--profile gpu-cache-numa0 --cache-mib 2048 --ubatch 128` |
| `cache-2GiB-numa0-cpu50` | idem `--cpu-share 0.5` |
| `layers-split` | `--profile split --gpu-layers 24 --host-expert-layers 30 --ubatch 128` |
| `kv-ram` | `--profile host-kv --ubatch 128` |
| `kv-ram-partial-experts` | `--profile host-kv --host-expert-layers 12 --ubatch 64` |

Stato registrato: **`no_profile_completed_inspect_runtime_logs`**. Con 43,2 GB di
soli pesi e 25 GiB di cache, il Q5 non ha mai avuto una possibilità su questa
scheda. È stato abbandonato qui, e questo lascia aperto un confronto di qualità
Q4/Q5 che non è mai stato fatto (vedi passo 16).

[Esiti Q5](../../evidence/perf/comparison.json)

## Secondo giro: Q4 — nove profili, un solo arrivo

| # | Profilo | Argomenti | Esito |
|---:|---|---|---|
| 1 | `experts-ram` | `cpu-experts --ubatch 128` | **crash**: `ROCm error: out of memory` durante il calcolo (`ggml-cuda.cu:117`) |
| 2 | `cache-1GiB` | `gpu-cache --cache-mib 1024 --ubatch 128` | **crash**: `GGML_ASSERT(buffer) failed` in `ggml-backend.cpp:329` |
| 3 | `cache-2GiB-numa0` | `gpu-cache-numa0 --cache-mib 2048 --ubatch 128` | **crash all'avvio**: `failed to allocate compute pp buffers` |
| 4 | `cache-2GiB-numa0-cpu50` | idem `--cpu-share 0.5` | **crash all'avvio**: stesso errore |
| 5 | `layers-split` | `split --gpu-layers 24 --host-expert-layers 30 --ubatch 128` | modello caricato (**29,38 GB** di VRAM), poi morto al primo prefill |
| 6 | `kv-ram` | `host-kv --ubatch 128` | modello caricato (22,29 GB), poi morto al primo prefill |
| 7 | `kv-ram-partial-experts` | `host-kv --host-expert-layers 12 --ubatch 64` | caricato, **2 token a 0,61 token/s**, poi morto |
| 8 | `experts-ram-ubatch16` | `cpu-experts --ubatch 16` | caricato (**33,96 GB** di VRAM: oltre i 32 della scheda), poi morto |
| 9 | **`kv-ram-ubatch1`** | **`host-kv --ubatch 1`** | **completato** |

Nei casi 5–8 il client registra sempre lo stesso errore:

```
RemoteProtocolError('peer closed connection without sending complete message body')
```

e il `server.log` finisce su una riga normale (`launch_slot_: processing task`),
senza messaggio d'errore. Significa che il processo è stato terminato di colpo —
compatibile con l'esaurimento della memoria, non con un errore gestito. Il caso 8
lo dice in chiaro: **33,96 GB occupati su una scheda da 32 GiB**.

## L'unico profilo che è arrivato in fondo

`host-kv --ubatch 1`: cache KV interamente in RAM host (`--no-kv-offload`),
microbatch 1.

| Misura | Valore |
|---|---:|
| Token generati | 1.381 |
| **Generazione** | **0,66 token/s** |
| Lettura del prompt | 0,80 token/s |
| Primo testo visibile | **895,6 s** (quasi 15 minuti) |
| Durata totale | **2.163,8 s** (36 minuti) |
| Terminazione | `stop` (risposta completa) |
| **Risposta** | **278 — corretta** |

Due annotazioni registrate nello stesso file, ed entrambe importanti:

> La media ROCm include la contesa con il compilatore; senza il compilatore, una
> finestra di 20 secondi ha misurato 1,00 token/s.

Cioè: 0,66 token/s è pessimista per contesa, il valore pulito è ~1,0. Cambia
poco: è 10-15 volte sotto la soglia minima.

> Il backend GPU ha richiesto 21.657,75 MiB di pesi e 25.600 MiB di KV FP16,
> indice compreso. La prova **non ha attribuito il tempo di esecuzione per
> kernel**.

Questa seconda nota è una dichiarazione di limite: si sapeva *che* era lento, non
ancora *dove* si perdeva il tempo.

## Il dato che tornerà utile al passo 9

**Questa risposta lenta era in italiano corretto.** Il modello ha scritto
«Pezzi riacquistati (entrano in magazzino)» e ha calcolato 278. Quando, due
giorni dopo, lo stesso GGUF su Vulkan avrebbe risposto 243 in un italiano
sgangherato, questa esecuzione è diventata la prova che **i pesi non erano la
causa**: gli stessi byte, sulla stessa scheda, avevano già dato la risposta giusta
nella lingua giusta.

[Risposta ROCm](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/screen-message.json) ·
[Misure](../../evidence/perf/20261206-132459-qwen4-UD-Q4_K_M-host-kv/result.json) ·
[Riepilogo dei nove profili Q4](../../evidence/perf/comparison-q4.json)

## La decisione presa alle 14:10 del 6 dicembre

Scritta in `study.json` sotto `q4_decision`:

- soglia minima 10 token/s, desiderata 15;
- carico: un solo prompt aritmetico, contesto nativo, KV FP16;
- coda di inferenza automatica: **fermata**;
- **scelta di produzione: mantenere Pippo38.**

Qwen4 era, a quel punto, un modello che funzionava e rispondeva giusto, a una
velocità inservibile. Il passo 6 prova l'altro backend; il passo 7 ribalta la
decisione in otto minuti.
