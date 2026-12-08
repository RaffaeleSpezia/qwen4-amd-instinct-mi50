# Passo 2 — Acquisizione del modello e verifica dell'integrità

Prima di dare la colpa a un runtime bisogna sapere con certezza *quali byte* si
stanno eseguendo. Questo passo è interamente lavoro di verifica: non produce
velocità né risposte, ma è ciò che ha permesso, al passo 10, di escludere i pesi
come causa del problema linguistico.

## Il modello scelto

**`SC117/Qwen4-35B-A3B-abliterated-UD-GGUF`**, revisione
`e37cb4dda0a125f1c3e62d882235c7513ee670f6`.

È una variante *abliterated* (senza rifiuti) del Qwen4-35B-A3B quantizzato da
Unsloth. La scelta di una variante abliterata è una decisione d'uso di Lele, non
tecnica; ha però una conseguenza metodologica che va dichiarata: **i pesi non sono
quelli ufficiali Qwen**, quindi un problema linguistico non può essere attribuito
al modello originale senza un confronto esplicito (vedi passo 16).

## Cosa è stato scaricato e verificato

Sono stati scaricati **due** livelli di quantizzazione, per poterli confrontare:

| Pacchetto | Dimensione pesi | Esito |
|---|---:|---|
| `UD-Q4_K_M` (2 shard) | 23,66 GB + 11,52 GB | completo, SHA-256 verificato |
| `UD-Q5_K_XL` | 43,20 GB | completo, SHA-256 verificato |
| `mmproj-BF16.gguf` (proiettore visivo) | 0,90 GB | completo, SHA-256 verificato |

Per riferimento, il `Q8` sarebbe stato 62,29 GB: fuori discussione su una scheda
da 32 GiB con contesto nativo.

Le impronte del pacchetto Q4, poi diventato quello di produzione:

| File | Byte | SHA-256 |
|---|---:|---|
| `…UD-Q4_K_M-00001-of-00002.gguf` | 23.664.328.800 | `2289d497f1037acc3880248f80f426b38cbde6ffaac2a7ca833c2c031b4c053b` |
| `…UD-Q4_K_M-00002-of-00002.gguf` | 11.520.258.240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `mmproj-BF16.gguf` | 902.822.144 | `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e` |

Lo script di prova **rifiuta di partire** se il manifest non è completo o se la
dimensione sul disco non corrisponde (`scripts/probe.py`, ramo `else`): è un
controllo che impedisce di misurare per sbaglio un download interrotto.

[Manifest Q4](../../evidence/perf/download-UD-Q4_K_M.json) ·
[Manifest Q5](../../evidence/perf/download-UD-Q5_K_XL.json) ·
[Metadati del repository](../../evidence/perf/source-metadata.json) ·
[Scaricatore](../../scripts/download.py)

## L'architettura, letta dal GGUF

Non dalla scheda del modello: dai metadati del file che si sta davvero eseguendo.
Conoscere questi numeri è indispensabile per capire il passo 3 (memoria) e il
passo 10 (dove sta l'errore).

| Chiave | Valore |
|---|---|
| `general.architecture` | **`qwen4exp`** |
| `qwen4exp.block_count` | 41 (40 strati + 1 testa MTP) |
| `qwen4exp.context_length` | **1.048.576** |
| `qwen4exp.embedding_length` | 2.048 |
| `qwen4exp.expert_count` | **256** |
| `qwen4exp.expert_used_count` | **8** |
| `qwen4exp.expert_feed_forward_length` | 512 (più un esperto condiviso da 512) |
| `qwen4exp.attention.head_count` / `head_count_kv` | 16 / 2 |
| `qwen4exp.attention.key_length` / `value_length` | 256 / 256 |
| `qwen4exp.attention.recurrent_layers` | alternanza: 3 ricorrenti, 1 di attenzione piena |
| `qwen4exp.full_attention_interval` | 4 |
| `qwen4exp.attention.indexer.top_k` | 2.048 (attenzione sparsa indicizzata) |
| `qwen4exp.ssm.*` | stato 128, conv 4, 16 gruppi, interno 4.096 |
| `qwen4exp.hyper_connection.count` / `low_rank` | 4 / 256 |
| `qwen4exp.nextn_predict_layers` | **1** → la testa MTP *esiste* nel file |
| `general.sampling.temp` / `top_p` / `top_k` | 1,0 / 0,95 / 20 |

Tre conseguenze pratiche:

1. **È un MoE con 256 esperti di cui 8 attivi**: ~3,4 miliardi di parametri
   attivi su 35. Questo spiega perché può essere veloce *se* i pesi giusti sono
   raggiungibili, e perché la banda di memoria conta più della potenza di calcolo.
2. **Attenzione ibrida ricorrente + indicizzata**: la cache KV non è solo chiavi
   e valori, c'è anche un **indice** che occupa memoria per conto suo (5 GiB sui
   25 totali, vedi passo 3).
3. **La testa MTP è presente nel file ma va tenuta spenta** di default
   (`speculative: none`): va misurata a parte prima di fidarsi.

[Metadati estratti](../../config/qwen4-gguf-metadata.json)

## Le verifiche di identità, una per una

Tutte eseguite il 7 dicembre, quando è comparso il problema linguistico, proprio
per escludere che la colpa fosse dei file o del tokenizer.

| Controllo | Esito |
|---|---|
| **Integrità** | SHA-256 ricalcolata sui due shard Q4 e sul proiettore visivo. Tutti e tre coincidono sia con la revisione scaricata `e37cb4d` sia con la revisione pubblicata il 7 dicembre `d6cec19`. Nessuna modifica silenziosa a monte. |
| **Tabella PLE e MTP** | Lo shard 2 contiene `per_layer_token_embd.weight` in IQ4_NL ed è **identico byte per byte allo shard 2 di Unsloth**. Lo shard 1 di SC117 ha un'impronta **diversa** da quello di Unsloth e contiene una testa MTP. Il profilo di produzione usa la PLE e genera con MTP disattivata. |
| **Tokenizer e template** | Gli ID coincidono con l'encoder Python e il vocabolario ufficiali su 8 testi di prova. Coincidono anche i prompt interi: la domanda diretta (**70 token**) e la sessione OpenCode di controllo (**10.668 token**, schemi degli strumenti compresi). |
| **Avvio e ragionamento** | Il gateway serve l'alias richiesto. Il template apre `<think>` con livello `high`. Temperatura 1, top-p 0,95, top-k 20, min-p 0, penalità di presenza 0 e di ripetizione 1: coincidono con la ricetta *thinking* pubblicata da Qwen. |
| **Trasporto** | Tutti i **412 caratteri** della risposta visibile in OpenCode coincidono con il testo inviato dal backend. Il ragionamento arriva in un campo separato, non è testo perso o inventato dalla CLI. |
| **Istruzioni di OpenCode** | La prima richiesta registrata conteneva 23.284 caratteri di istruzioni e 12 strumenti. L'agente `build` chiede **due volte** di restare sotto quattro righe. Nel prompt principale **non c'è nessuna preferenza per l'italiano standard**. |

Quest'ultima riga è importante: parte del testo scadente osservato in OpenCode è
spiegabile con una richiesta di *brevità* ripetuta e con l'assenza di qualunque
indicazione di lingua, non con un difetto del modello. È un fattore confondente
che va isolato (passo 9) prima di cercare un bug.

[Impronte dei GGUF](../../evidence/italian/gguf-integrity.json) ·
[Tensori letti dai file](../../evidence/italian/gguf-structure.json) ·
[Confronto degli ID del tokenizer](../../evidence/italian/tokenizer-comparison.json) ·
[Proprietà effettive del processo](../../evidence/italian/runtime-props.json) ·
[Verifica del trasporto](../../evidence/italian/historical-transport.json) ·
[Impronte di binari e librerie](../../evidence/italian/runtime-integrity.json)
