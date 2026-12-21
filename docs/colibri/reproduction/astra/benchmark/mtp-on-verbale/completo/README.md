# AB-ON-02 · HIP e Vulkan con il vocabolario intero delle bozze

Un turno naturale per backend sullo stesso verbale sintetico. Entrambi usano Flash UD-Q4_K_XL, testa originale Q8_0 in HBM, lista completa del vocabolario per le proposte MTP, tre bozze massime con profondità basata sulle probabilità, seed 42, stesso campionamento, KV FP16 tutta in RAM e 262.144 posizioni. Le maschere di 24.576 byte coincidono: stessi 4.864 esperti principali in HBM, 19.712 in RAM accessibili alla GPU. I 512 esperti della testa sono addizionali. Sul lato HIP l'unica modifica rispetto al precedente turno corretto è Q38_MTP_VOCAB=0, che abilita la proiezione dell'intero vocabolario. Il runner è esattamente lo stesso della [proiezione indicizzata](../righe/README.md).

| Una risposta per backend | Token/s visibili | Intervalli / tempo visibile | TTFT a server pronto | Primo testo visibile | Decode complessivo | Proposte MTP accettate |
|---|---:|---|---:|---:|---:|---|
| HIP gfx906 | 7,17 | 187 / 26,07 s | 35,10 s | 65,69 s | 6,37 tok/s | 178/238 |
| Vulkan RADV | 6,23 | 200 / 32,10 s | 27,95 s | 42,68 s | 6,58 tok/s | 179/228 |

La durata integrale della richiesta è 92,03 s su HIP e 74,90 s su Vulkan. Il testo HIP inventa una nuova sede; Vulkan inventa anche l'unanimità. Nessuna risposta soddisfa il requisito di fedeltà. I tempi delle proposte e le lunghezze delle risposte differiscono; il confronto non stima una distribuzione su cinque prompt. Entrambi i motori hanno letto zero byte fisici durante la richiesta e non sono aumentati swap-out o OOM. Il log HIP registra 537 righe della testa Q8_0 calcolate sulla MI50. Il tier Vulkan registra 5.420/5.420 accessi agli esperti della testa sulla GPU. Questi due controlli restano sotto la soglia operativa di 10 token/s. I risultati della ricetta Vulkan di servizio con 7.671 posti sono nella [guida operativa](../../../MANUALE.md).

## Reproduction

Use the reference MTP request, initial expert usage and original head hashes in this bundle. Bind the exact repaired runner recorded in provenienza.json. Compare with the [Vulkan arm](../vulkan) and verify the residency mask hash. Run the parent velocita.py against each original stream with the documented tokenizer. The independent manual smoke, the five-prompt reference, and this one-prompt diagnostic use separate evidence. Cross-machine bootstrap of both runtime environments is still unverified.
