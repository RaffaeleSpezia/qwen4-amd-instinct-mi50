# Verbale a testo libero con MTP disattivata

Una richiesta per backend, stesso prompt e sampler, endpoint nativo pronto, 102 token di prompt, MI50, 5.875 esperti identici in HBM, pool RAM statico, KV FP16 tutta in RAM e contesto 262.144. I byte dei token nativi misurati ricostruiscono esattamente il testo ricevuto. Il lookup di n-grammi del motore era attivo su entrambi, con verifica delle proposte. La testa neurale MTP era disattivata.

| MTP OFF | TTFT | Primo testo visibile | Intervalli / secondi visibili | Tok/s visibili | Decode, tutti gli intervalli | Byte fisici letti dal motore durante la richiesta |
|---|---:|---:|---:|---:|---:|---:|
| HIP gfx906 | 34,32 s | 55,38 s | 187 / 28,82 | 6,49 | 7,24 tok/s | 0 |
| Vulkan/RADV | 20,62 s | 33,62 s | 201 / 29,78 | 6,75 | 7,22 tok/s | 0 |

Il testo HIP introduce una nuova sede. Vulkan introduce sia una nuova sede sia un voto unanime. La fonte permette di stabilire il cambio di giorno, la sala verde e la partecipazione del pianista. Il tempo alla risposta fedele rimane non disponibile per entrambi. Entrambe le configurazioni rientrano sotto la soglia operativa di 10 token/s su questa richiesta. Le tracce complete e il primo controesempio di ogni configurazione sono conservati. I risultati riguardano il controllo a residenza pareggiata. La ricetta di servizio usa MTP Q8_0 e 7.671 posti HBM.

## Replay

From this directory, run `python3 velocita.py hip "$TOKENIZER" measured-hip.json` and repeat for vulkan. TOKENIZER must match the model manifest. Each original synthetic response includes arrival times, native token IDs, source request and independently reviewed output. The single response per arm gives no five-prompt distribution. The engine's token clock and the native HTTP stream are reported separately. Both configurations fail the source-faithfulness test.
