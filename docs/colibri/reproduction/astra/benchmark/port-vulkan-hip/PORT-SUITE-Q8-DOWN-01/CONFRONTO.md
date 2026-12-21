# HIP su MI50, down Q8_0 letta dalla RAM

**Decisione del 21 dicembre 2026: conservare la politica HIP di controllo e il servizio Vulkan.** Nella nuova prova i cinque layer con down Q8_0 leggono direttamente dalla RAM mappata anche durante il decode. I 43 con down Q5_1 usavano già questa politica. Il runner e gli hash dei pesi sono identici a PORT-SUITE-03. Flash-Next UD-Q4_K_XL, testa MTP Q8_0 originale, KV FP16 tutta in RAM, contesto 262.144, una MI50 e M40 inattiva. Stessa mappa iniziale di 7.311 residenti e stesso stato di processo a freddo, seguito dal riscaldamento mele escluso.

| Cinque prompt | Controllo HIP | Variante HIP |
|---|---:|---:|
| Mediana visibile, token/s | 10,36 | 9,76 |
| Minimo visibile, token/s | 9,39 | 9,19 |
| Aggregata visibile, token/s | 10,38 | 9,71 |
| Decode complessivo aggregato, token/s | 9,28 | 8,75 |
| TTFT mediano, s | 10,32 | 12,66 |
| Primo testo visibile mediano, s | 43,04 | 46,59 |
| Aggregata sui quattro casi fedeli, token/s | 10,41 | 9,70 |
| Qualità fedele alla fonte | 4/5 | 4/5 |

Con entrambe le configurazioni coincidono tutti gli ID dei token generati, ragionamento incluso, e i byte delle sei risposte. La funzione Python supera i sei casi eseguibili. Il verbale attribuisce alla decisione benefici qualitativi assenti dalla fonte. Il controllo è la serie precedente, non alternata con la variante. I contatori di collocamento dinamico possono differire. I cinque turni passano da 511,88 a 467,75 GB decimali di copie logiche fra fine prefill e fine risposta (−8,6%). Questi contatori escludono le letture dirette da RAM. Il volume fisico totale su PCIe e l'attribuzione del rallentamento fra lettura diretta e kernel restano da misurare. Il tempo end-to-end peggiora su tutti e cinque i prompt. Nessun byte letto da disco dal motore durante le richieste, zero swap del gruppo, zero nuovi page-out e OOM. I servizi protetti sono rimasti attivi.

## Riproduzione

Usare la [ricetta HIP](../RIPRODUCI.md) con lo stesso runner, le dipendenze e i mount di [PORT-SUITE-03](../PORT-SUITE-03/CONFRONTO.md). Il solo parametro sperimentale è `COLI_HIP_FLASH_STAGE=gate-up` al posto di `service`. L'argv completo è in recipe.json. Estrarre evidenze.tar.gz in una cartella vuota per consultare i log, gli stream, i tempi, gli input, gli output, le route di residenza iniziale e il controllo di fedeltà. L'impronta dell'archivio è in ab.json. Le velocità sono ricalcolabili con verifica-turni.py e sintesi-port.py della directory superiore. I valori per singola risposta sono in confronto.csv.
