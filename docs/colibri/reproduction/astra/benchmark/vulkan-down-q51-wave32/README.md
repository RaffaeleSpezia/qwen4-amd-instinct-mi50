# Vulkan su MI50, down Q5_1 su due gruppi di 32 lane

## Fixture VULKAN-DOWN-Q51-WAVE32

Le 640 attivazioni di una riga di uscita costituiscono 20 blocchi GGUF da 32 elementi. Nel controllo una wave64 elabora una sola riga. La patch assegna a ciascuna metà della wave una riga distinta e usa la riduzione per gruppi di 32. Il prodotto per blocco, i pesi, l'ordine dei tile, le copie gate/up e il router restano quelli della ricetta Vulkan. La specializzazione riguarda gate/up Q4_K e down Q5_1, 1–4 posizioni, geometria 16/2/32, quattro wave64 per workgroup e dimensioni native del modello.

| Quattro posizioni, 10 esperti per posizione | Controllo | Variante |
|---|---:|---:|
| Down, tempo GPU con quattro esperti in RAM | 0,663 ms | 0,413 ms |
| Operatore completo senza profiler, quattro esperti in RAM | 1,754 ms | 1,462 ms |
| Operatore completo senza profiler, tutti in HBM | 1,098 ms | 0,761 ms |

Frame reale del layer 6, posizione 130, attivazioni deterministiche, pesi originali. Ogni mediana riassume cinque blocchi da otto chiamate. Il benchmark alterna la collocazione degli esperti e scarta il riscaldamento. Sono identiche al riferimento **tutte le 10.240 componenti FP32** per ciascun braccio e collocazione. Anche dopo la patch il trasferimento previsto è 7.372.800 byte o zero. I log completi e i tempi individuali sono in fixture/. La decisione della fixture è procedere al confronto sul testo visibile.

**Riproduzione.** Ripristinare gli alberi, gli oggetti e gli input documentati nella [fixture a quattro posizioni](../vulkan-r4-fetch8/README.md). Con le stesse variabili di ambiente eseguire `bash build.sh` e `bash fixture.sh`, scegliendo una nuova directory RESULTS. Il primo script verifica i digest dei due shader. Il secondo esige uguaglianza bit per bit al riferimento per ogni uscita. Le uscite FP32 attese sono già conservate nella fixture di riferimento.
