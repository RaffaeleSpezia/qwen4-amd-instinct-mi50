# Colibrì su MI50 · rapporto v0.2 del 21 dicembre 2026

**Decisione operativa: mantenere Flash-Next UD-Q4_K_XL su Vulkan/RADV.** Il riferimento sul testo visibile è 15,40 token/s di mediana, 13,17 di minimo e 14,91 aggregati. Il verbale contiene un'aggiunta assente dalla fonte. Sui quattro casi fedeli l'aggregata è 15,46. [Confronto di servizio](astra/benchmark/port-vulkan-hip/PORT-SUITE-03/CONFRONTO.md).

| Esperimento | Misura | Decisione |
|---|---|---|
| Vulkan, quattro posizioni MTP | Con quattro esperti in RAM, il tempo dell'intero operatore passa da 1,720 a 1,742 ms. Dopo la ricostruzione delle fixture passa da 1,736 a 1,771 ms. Uscite bit-identiche. | Conservare lo shader di servizio. [Patch, profili e replay](astra/benchmark/vulkan-r4-fetch8/README.md). |
| HIP, down Q8_0 letta direttamente dalla RAM nei cinque layer interessati | Cinque prompt a parità di pesi, runner, residenza iniziale e ID generati. Mediana visibile da 10,36 a 9,76 token/s; aggregata da 10,38 a 9,71. Copie di staging da 511,88 a 467,75 GB decimali. Il verbale conserva il medesimo errore. | Conservare la politica HIP precedente. [Confronto per prompt e log](astra/benchmark/port-vulkan-hip/PORT-SUITE-Q8-DOWN-01/CONFRONTO.md). |

Il confronto HIP usa un controllo storico e conserva un riscaldamento separato per ciascun braccio. La misura Vulkan di questa versione riguarda l'operatore a quattro posizioni. Le prove sono archiviate con i digest nel [manifest](astra/ASTRA-MANIFEST.json). Il prossimo punto da verificare su Vulkan è il costo della proiezione down Q5_1, 0,663 ms per chiamata nella fixture profilata. La misura che decide l'adozione sul servizio resta la velocità della risposta visibile insieme alla fedeltà.
