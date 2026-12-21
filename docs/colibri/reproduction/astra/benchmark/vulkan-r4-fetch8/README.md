# Vulkan su MI50, verifica MTP a quattro posizioni

**VULKAN-R4-FETCH8 · 21 dicembre 2026. Decisione: scartare dal servizio.** La variante aumenta da quattro a otto le letture vettoriali indipendenti per corsia nella copia delle strisce allineate complete. Mantiene identici formato, destinazione, numero di byte e risultati. Nella verifica del layer 6 con quattro esperti in RAM, il tempo dell'intero operatore senza profiler passa da 1,720 a 1,742 ms (+1,3%). Il controllo con tutti gli esperti in HBM passa da 1,102 a 1,088 ms. L'inversione del piccolo divario quando si abilita il profiler e la variabilità dei cinque campioni non giustificano una serie di generazioni. Nessuna nuova misura di token/s Vulkan.

Nella fixture del controllo strumentato, le mediane GPU per operazione sono 0,625 ms per la copia, 0,663 ms per la down Q5_1 e 0,313 ms per gate/up. Con la variante diventano rispettivamente 0,600, 0,663 e 0,313 ms. I timestamp distinguono le categorie nella stessa coda. La traccia rappresenta una forma e una collocazione, non tutto il modello. Output FP32 identico bit per bit al riferimento sulle 10.240 componenti in entrambi i collocamenti. Errore L2 relativo rispetto al riferimento CPU 3,44 × 10⁻⁷.

## Riproduzione

Si usano i tre alberi indicati in [series.json](../../series.json), la toolchain e gli oggetti della [build Vulkan](../../ricette/build-vulkan.sh) e la stessa immagine RADV 26.3.2 della serie. Il render node e il lock esclusivo sono quelli locali della MI50. Servono Python 3.11+, GCC, il Vulkan SDK con shaderc e i pesi originali. La fixture usa route reali già chiuse del riscaldamento e attivazioni sintetiche deterministiche. Lo shard contenente i tensori del layer 6 è identificato per SHA-256 in frame.json. I valori estratti sono verificati per digest. Le cinque ripetizioni per braccio misurano blocchi di otto chiamate dopo il riscaldamento escluso.

```bash
# Esportare MIXED, TILE, GATE_UP, SDK, OUT, SAMPLES, GPU_RENDER, MI50_LOCK e RESULTS
# come indicato negli script. SHARD è il GGUF originale del layer 6.
bash ../../ricette/build-vulkan.sh
PYTHONPATH="$MIXED/c/tools" python3 prepare-frame.py "$SHARD" "$SAMPLES"
bash build.sh
bash run.sh
```

I log dei due bracci e i due profili sono negli omonimi sottoalberi. summary.json riporta le mediane. Nei result.json sono conservati tutti i tempi individuali. L'ordine cronologico è prof-base, base, otto, prof-otto. Nessuna modifica applicata al runner operativo.

La procedura esportata è stata eseguita dopo il rilascio della MI50 da HIP. Sono stati riestratti i pesi con i digest attesi, ricostruite entrambe le fixture e riprodotte tutte le uscite bit per bit. Nel replay senza profiler il caso con quattro esperti in RAM passa da 1,736 a 1,771 ms. I tempi e i log di questa verifica sono in riproduzione/.
