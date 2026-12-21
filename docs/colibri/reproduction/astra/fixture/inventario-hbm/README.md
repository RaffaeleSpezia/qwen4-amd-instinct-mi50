# Confronto della residenza iniziale · Initial HBM placement

La maschera rilevata dopo il caricamento contiene un byte per ogni coppia layer/esperto, in ordine di layer e poi di esperto. Su entrambi i backend sono presenti gli stessi 5.875 esperti in HBM, per 18.405.068.800 byte di pesi GGUF. Gli altri 18.701 sono accessibili alla GPU in RAM. Con la stessa fixture abbiamo contato 3.852 hit nel prefill e 202 nel decode, su entrambi. Il dato riguarda i pesi utili. I log separano il limite nominale, i blocchi fisici e lo spazio di staging.

HIP ha scelto il proprio insieme con il budget in byte originale. Due esperti con frequenza 63 occupano posizioni diverse ai due lati del taglio rispetto al semplice ordinamento per ID. Abbiamo usato la maschera HIP per risolvere i pari merito nel solo avvio del controllo Vulkan. Il punteggio di caricamento è 2 × frequenza originale + 1 per un residente HIP. Si conserva l'ordine tra frequenze diverse. Vulkan applica un massimo di 5.875 posti; le promozioni sono spente. Le tabelle di routing del modello, i pesi, il contesto 262.144 e la KV FP16 in RAM restano quelli della prova numerica. MTP è disattivata.

Il confronto top-10 sulle 768 posizioni layer/token e sull'ordine dei 48 layer del decode coincide. Il divario L2 relativo sul vocabolario in decode è 0,1693%. Il cambio di residenza lascia invariati i logit Vulkan rispetto alla fixture Q8 con attivazioni float precedente. Per ricalcolare:

```bash
OPENBLAS_NUM_THREADS=1 python3 valida.py hip vulkan tipi.json confronto-locale.json
OPENBLAS_NUM_THREADS=1 python3 ../../ricette/confronto-fixture.py hip ../vulkan-q8-dense-float vulkan logit-router-locale.json
```

The measured masks are layer-major, one byte per expert. The HIP placement was recorded directly from its validated device pointers. Vulkan recorded resident membership and removed the marked host entries. Both arms have identical useful HBM bytes and IDs; their allocator overheads may differ. Each directory includes the actual warm-start prior, a runtime command with local mounts parameterized, the diagnostic patch against its archived source variant, original results and sensor samples. The numerical fixture has two forced outputs and provides no visible text speed. Build the HIP patch against hip-uscita and link with its six archived objects; build the Vulkan patch against vulkan-uscita and link with the three objects recorded in the historical projection build. The Vulkan arm uses the dense-Q8 float-input shader documented in the previous checkpoint.
