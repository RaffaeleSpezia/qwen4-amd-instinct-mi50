# Portabilità della ricetta Flash su MI50

Checkpoint PORT-01 del 21 dicembre 2026. Profilo manuale e misure Vulkan in [baseline](../../baseline/confronto.json), [ambiente](../../manuale/flash.env) e [serie di patch](../../series.json). Il runner HIP di partenza è HIP20-QSA-ATTIVO, SHA256 d03869350b0d6ae451e031d3d2727bf373c2e9ce125c4e6d88449374b1a284a1. Le colonne descrivono lo stato **prima** dei nuovi port.

| Parte | Comportamento verificato in servizio | Stato HIP e decisione |
|---|---|---|
| Modello e router | Revisione f5d175de2cf7f720d45d6064019a81fcf056e986, UD-Q4_K_XL originale, routing esatto. | Condivisi. Hash dei quattro shard, tokenizer e testa in [pesi.json](../../pesi.json). |
| Avvio e storia | Mappa italiana SHA256 7873370e4fb1f067026c795f0b1f425d4208f6a5d4f054e86e01ca5df1dc9444. | Condivisa, verificata byte per byte. Placement fisico diverso per classi di dimensione. |
| Residenza e promozioni | 26 GiB, capacità 7.671 posti. Da 7.639 a 7.658 occupati a fine turno, 20.071 promozioni cumulative con warm-up, hit cumulativo finale 81,4%. Storia scalata per layer, calore dimezzato ogni 256 righe. Worker asincrono, riuso gate/up/down della vittima compatibile. | Blocco della configurazione attuale. HIP ha arena per classe e copia con ticket, ma il pool GTT immutabile copre solo i 17.788 esperti fuori HBM. Il ramo di promozione richiede backing anche per la vittima. Il ramo parziale da file contraddice il requisito. Occorre un backing RAM e pubblicazione dell’indirizzo solo a evento concluso. |
| Budget HBM e prefill | 512 righe per chunk di prefill, contesto 262.144. Secondo heap Vulkan abilitato. | 512 già adattato. Con MTP originale si osservano 6.788 residenti (21.269.708.800 byte), massimo oltre 30 GiB di HBM. Il secondo heap RADV è specifico Vulkan. Stabilire la capacità su byte realmente allocati. |
| KV e QSA | KV FP16 e indici QSA integralmente in RAM. | Già adattato. 13 layer, 9.160.366.592 byte host mappati. Kernel QSA cooperativo gfx906 verificato per contesti oltre 2.048. |
| Decode su miss | Shader gate/up 9dc5781207a39a05c9a42dcc970fdc6784bf804f. Q4_K/Q5_1 (43 layer) copia gate e up, down resta in RAM. Con down Q8_0 (5 layer) copia anche down. Route duplicate condividono la copia. | Da adattare. HIP copia tutte le matrici che entrano in 16 posti. Distinguiamo il profilo del servizio dall’esperimento gate/up soltanto anche nei 5 layer Q8_0. |
| Geometria e tile | 16 righe gate/up, 2 passi, 32 righe down per Q4_K/Q5_1. Shader ba341e010ebc5fbcff158f8e7ac252c440663a49 intercala due tile down per route a 2–4 righe. | Da adattare nella griglia gfx906. Preservare ordine di riduzione HIP e confrontare con l’oracolo. |
| MTP | Tre draft massimi della ricetta, profondità adattiva in base alle probabilità, testa originale Q8_0. | Condivisa la decisione nel core. Già adattate proiezioni selettive e aritmetica della testa, 512 esperti Q8_0 e vocabolario intero; nessuna ricodifica dei pesi. |
| Percorso host e I/O | PLE in RAM, esperti in RAM/HBM, letture fisiche del processo nulle nelle cinque risposte. | Già adattato con pool GTT e lettura GPU, nessun calcolo di esperti sulla CPU nel riferimento. Ricontrollare per ogni nuovo turno. |

Upstream 3f367b9bd0b426db1856948c0df94219e1b1a0b7. Eseguibile Vulkan dalla variante stage-misto ca87125078222de1a2172ce275fb32795665e2bd, SHA256 a06b8b7a9340dcf5d68ac271c0717cd9fc9b49e0d1bf51e4933428bff23aa932. SPIR-V gate/up e down effettivamente montati, rispettivamente e92213c3df2c9b77390be7c6f805fe795a5963a507a945771711ac0049227008 e 4871569522ee579b00fa38b194c5379860c84679f4fea0da731c5cd157466a4f.

Le cinque misure storiche Vulkan danno mediana 15,40, minimo 13,17 e aggregata 14,91 token/s di testo visibile. Nel verbale compare un cambio di sede assente dalla fonte. La velocità grezza comprende questo controesempio.

## Esito del port

| Componente della ricetta | Stato HIP dopo le verifiche |
|---|---|
| GGUF UD-Q4_K_XL, tokenizer, router e campionamento | Condivisi. Le fixture registrano le scelte del router e gli array numerici integrali. |
| Mappa italiana e riscaldamento | Condivisi. Stesso file di storia iniziale e stessi byte delle richieste. |
| Sostituzione degli esperti e riuso delle tre matrici | Adattati alle classi HBM/GTT e agli eventi HIP. L'ammissione usa frequenza, recenza e margine. Il port compatto riserva 48 posti, sostituisce entro la stessa classe e copia la vittima in RAM. La variante con backing completo è stata fermata per pressione di memoria. |
| Prefill e HBM | Adattati. Chunk di 512 righe e staging prefill di 128 MiB sul banco HIP. Il secondo heap RADV è specifico Vulkan. Con MTP il banco HIP ha avviato 7.311 residenti principali; i 7.671 posti fisici Vulkan restano un budget diverso. |
| KV FP16, indici QSA e contesto | Portati. 262.144 posizioni. Le varianti 08–09 verificano le pagine registrate all'avvio. La 10 usa BO in GTT di sistema con riscontro del driver. QSA cooperativo e verifica dei quattro array sono riutilizzati dalla serie precedente. |
| Staging di decode | Portato per tipo effettivo. I 43 layer Q4_K/Q5_1 copiano gate/up e leggono down dalla RAM; nei cinque layer con down Q8_0 la ricetta di servizio copia anche down. La fixture separata documenta la variante che lascia in RAM tutte le down. |
| Geometria e ordine tile | Portati per il formato Q4_K/Q5_1. Gruppi da 16 righe gate/up, iterazioni appaiate e tile down da 32. Due tile per route nei casi 2–4 righe. Riduzione HIP con lo stesso ordine della versione di controllo, fixture FP32 e oracolo CPU. |
| MTP | Profondità per probabilità condivisa nel core, tre draft, vocabolario intero; adattate e già verificate le proiezioni indicizzate. La testa carica tutti i 512 esperti originali Q8_0 sulla MI50. |
| PLE, fallback e letture | PLE bloccata in RAM. Il pool host e i residenti contengono tutti gli esperti, il router rimane autoritativo e l'inferenza resta sulla MI50. I turni completi misurano il contatore fisico del processo. |

Il [confronto finale sui cinque prompt](PORT-SUITE-03/CONFRONTO.md) riporta tempi, qualità, residenza effettiva e limiti di comparabilità.
