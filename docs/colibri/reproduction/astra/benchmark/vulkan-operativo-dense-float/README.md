# VK-COMB-Q8-01 · shader dense Q8 float sulla ricetta Vulkan da 7.671 posti

Si voleva verificare se lo shader che aveva migliorato la corrispondenza numerica nella fixture risolvesse anche il problema di fedeltà del verbale nella ricetta veloce. Il runner e gli shader gate/up e down, gli shard UD-Q4_K_XL, la testa MTP Q8_0, la mappa italiana, il contesto 262.144 e la KV FP16 in RAM sono quelli del profilo operativo. Solo la proiezione dense Q8 usa le attivazioni float. Il comando è stato eseguito in un container temporaneo con rete separata e con il lock della MI50. Dopo il caricamento il client ha verificato le impronte dei tre shader montati.

La risposta contiene i due giorni, la sala, il pianista e il promemoria. Aggiunge un voto «all’unanimità» e presenta il luogo come nuovo. La fonte non sostiene queste due affermazioni. La verifica si è chiusa al primo controesempio e la ricetta di servizio è stata conservata.

| Un verbale a server pronto | Misura |
|---|---:|
| Testo visibile | 191 intervalli in 16,129 s · **11,84 token/s** |
| Primo token / primo testo visibile | 15,79 s / 27,03 s |
| Decode complessivo | 11,91 token/s |
| Accettazione MTP | 198/267 bozze |
| Letture fisiche del processo durante la richiesta | 0 byte |
| Nuovi page-out / OOM | 0 / 0 |

Il controllo storico faceva 13,17 token/s sul verbale, ultimo nella serie dopo il riscaldamento e altri quattro prompt. Qui era la prima richiesta del processo con la mappa iniziale. Il confronto non assegna la differenza di velocità al solo shader. Il tier ha configurato 7.671 posti e registrato 7.650 residenti a fine turno, con promozioni attive. Gli 11 servizi e Astra erano attivi e le GPU libere dopo l’arresto.

## Replay

Restore the operational profile and its environment, native CLI, and three shader inputs as recorded in run.json, cli.json, shader.json and provenienza.json. The replacement module is built from the [Q8 float fixture](../../fixture/vulkan-q8-dense-float). Use the same startup usage map and prompt as the [published five-prompt reference](../../baseline). Use the native API drain patch from the [operator bundle](../../manuale). The read-only bind sources and the operator-managed authentication file in run.json are placeholders. For the writable in-memory mount provide cli.json, shader.json and request.json before startup. The client runs one natural response and records native token IDs and the response stream. Verify the reported rate locally with:

```bash
python3 ../mtp-on-verbale/velocita.py . "$TOKENIZER" measured.json
```

The raw engine log retains the run with local path roots and the loopback address normalized. Reproduction on a second machine remains unverified.
