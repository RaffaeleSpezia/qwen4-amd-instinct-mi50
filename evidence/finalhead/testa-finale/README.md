# Proiezione finale sul caso Lago

Il programma riproduce i token ricostruiti fino a «La ditta prevede il ripristino **» e misura un solo punto. Il prompt ha 88 token, seguiti da 1.818 token di replay, uno per chiamata al motore. La finestra nativa è di 1.048.576 token. Il prefill usa il microbatch fisico 32. Il replay usa il medesimo GGUF, il runtime Vulkan MI50 con KV mappata FP16 e il kernel con integer dot product disattivato. L'esecuzione usa i dodici thread riportati nel log di riferimento e la prima delle quattro sequenze del contesto, come il Lago storico.

`prepara.py` consulta il solo vocabolario locale. Usa il template del server, il ragionamento e la risposta salvati nello stream e reinserisce la chiusura `</think>`. Per sedici coppie di nuove righe nel ragionamento, ricompone le due righe consecutive divise tra frammenti SSE. Verifica testualmente l'intero risultato e conta 2.101 token, che con l'ipotesi di un `<|im_end|>` arrivano a 2.102, il totale riportato dall'API. Il dialogo originale è disponibile come testo e frammenti SSE. Gli ID sono ricostruiti e l'uguaglianza del conteggio da sola non ne garantisce l'identità. La tokenizzazione in blocco dell'intero testo risulta di 2.099 token prima dell'EOG.

I candidati sono `entro` (169943), `da` (3131) e `a` (64), rispettivamente i primi token di «entro venerdì», «da venerdì» e «a partire da venerdì» al confine verificato con il tokenizer. Il rango è fra tutti i logits grezzi. Un rango per `a` vale per il primo token e non misura la probabilità della locuzione.

```bash
bash compila.sh
python3 prepara.py
python3 run.py --misura-vulkan
```

Avviare l'ultimo comando dopo la conclusione del runner. Acquisisce il lock condiviso dello stesso provider, controlla il raffreddamento, verifica l'assenza di processi GPU e mantiene il marker MI50 per la durata della misura. Ogni avvio scrive i risultati in una cartella temporale separata. Il log deve attestare l'allocazione KV mappata.

- `hidden.f32` contiene l'esatto ingresso del nodo che applica `output.weight`.
- `logits.f32` contiene l'intero vettore all'uscita su Vulkan, verificato anche contro i logits esposti dalla libreria.
- `punteggi.tsv` riporta i primi 20 token, più le tre alternative, con rango e differenza rispetto alla proiezione CPU.
- `alternative.json` riporta le sole tre alternative, con etichetta.
- `invocation.json` documenta comando, ambiente e ricostruzione verificata.

La proiezione CPU usa le righe `output.weight` Q8_0 del primo shard GGUF, le dequantizza con GGML e calcola prodotto e somma in FP64 sullo stesso vettore acquisito da Vulkan. Il confronto verifica esclusivamente l'ultimo prodotto numerico con i pesi quantizzati locali. Il programma riproduce gli ingressi fissati, senza campionare token.
