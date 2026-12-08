# Parametri e misure per le prove di italiano con Qwen4

## Profilo di riferimento

La verifica del 7 dicembre documenta Qwen4-35B-A3B abliterated SC117 `UD-Q4_K_M`, Vulkan MI50, K e V in FP16, microbatch richiesto 32 e contesto di 1.048.576 token. Il runner imposta `reasoning_effort=high`, preserva il ragionamento e passa `-1` per budget di ragionamento, generazione e timeout. L'ambiente include `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` e `GGML_VK_MAPPED_KV=1`. Il log di avvio conta quattro slot che condividono la KV e riporta una finestra di 1.048.576 token per slot. La memoria condivisa resta una risorsa comune alle richieste contemporanee. [Comando effettivo](../perf/runner-effective.json) · [Verifica del processo](../perf/process-verification.json) · [Log degli slot](../perf/gateway-logs/mi50-qwen4-35b-a3b-abliterated-1796640951053696956.log)

| Parametro | Indicazione ufficiale di Qwen4 per il thinking | Uso nel confronto |
|---|---|---|
| Livello di ragionamento | `high` predefinito. `xhigh` disponibile per i compiti complessi | `high` come riferimento. Un'eventuale prova con `xhigh` cambia solo il livello |
| Temperatura, top-p, top-k, min-p | `1.0`, `0.95`, `20`, `0.0` | Valori impostati nel runner. Per isolare l'effetto della temperatura si può provare `0.7` sul caso fallito, mantenendo gli altri parametri uguali. È un candidato sperimentale |
| Penalità di presenza e di ripetizione | `0.0` e `1.0` | Esplicitare i valori nel body o registrare i valori effettivi dell'esecuzione |
| Seed | Nessun seed prescritto nella raccomandazione | `42` per il confronto, presente anche nel body della prova storica. L'uguaglianza del seed non garantisce risposte identiche fra backend o microbatch |

Qwen documenta che il modello può rispondere direttamente anche con `high`. Conservare il livello richiesto, il template, l'eventuale ragionamento restituito, il testo finale e il motivo d'arresto. Valutare l'italiano sull'uscita mostrata all'utente. Il profilo di sampling consigliato riguarda il modello di base. La sua efficacia sul derivato SC117 si verifica sui casi concreti. [Scheda ufficiale Qwen4, API e controllo del thinking](https://huggingface.co/Qwen/Qwen4-35B-A3B#api-usage)

## Significato di 32, 64 e 128

| Grandezza | Unità e verifica |
|---|---|
| Microbatch fisico | `--ubatch-size 32/64/128` indica il massimo numero di token per microbatch. Verificare l'argomento del processo e `n_ubatch` nel log d'inizializzazione quando disponibile. Il batch logico è un parametro separato |
| Lunghezza di ingresso | Per 32/64/128 Ki token contare rispettivamente 32.768, 65.536, 131.072 token nel prompt completo, inclusi template e domanda. Misurare il contesto utilizzato mantenendo la finestra nativa e il microbatch di riferimento |
| Prefisso riusato | Per 32/64/128 Ki token effettivamente recuperati da uno slot usare il contatore per richiesta `timings.cache_n`. Un prompt lungo può avere zero token recuperati |
| Memoria allocata | I tipi della KV si impostano con `--cache-type-k` e `--cache-type-v`. `--cache-ram` è il limite in MiB per la cache dei prompt. La capienza del buffer condiviso e i byte fisici residenti sono misure diverse dal numero di token del prompt o del prefisso |

Il README del commit indica valori di default `n_ubatch=512` e batch logico 2048. Il confronto storico delle 11:50 usava `n_ubatch=1`; il processo di produzione delle 11:55 è stato avviato con `--ubatch-size 32`. Nella prova di produzione sul magazzino il client ha inviato `cache_prompt:false`. La risposta registra 70 token di prompt elaborati, zero recuperati, 1.248 generati e fine naturale. Questo caso documenta il funzionamento a freddo su un prompt breve. [Opzioni llama.cpp](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/tools/server/README.md) · [Log del confronto delle 11:50](../perf/20261207-115011-qwen4-UD-Q4_K_M-gpu/server.log) · [Richiesta di produzione](../perf/request.json) · [Misure](../perf/result.json)

## Misura riproducibile

1. Preparare una domanda invariata e un documento italiano con fatti verificabili a inizio, metà e fine. Conservare il testo, il body e il relativo SHA-256 per ciascuna lunghezza. `POST /v1/chat/completions/input_tokens` sul runner conta l'ingresso chat dopo l'applicazione del template senza generare. Registrare anche `usage.prompt_tokens` della generazione. [Conteggio dei token](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/tools/server/server-context.cpp#L7235-L7284)
2. Per l'effetto della lunghezza, eseguire il caso a freddo e verificare `cache_n=0`. Per l'effetto del riuso, preparare lo stesso prefisso in uno slot dedicato con una prima richiesta completa. Inviare poi la domanda di misura con `id_slot` fissato e `cache_prompt:true`, conservando il prefisso token per token. Confrontare lo stesso body semantico a caldo e a freddo. Il modello ibrido può restaurare un checkpoint precedente o rielaborare parte del prefisso; dichiarare la lunghezza effettivamente raggiunta per ogni prova. [Selezione del prefisso e ripristino](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/tools/server/server-context.cpp#L4244-L4302)
3. Conservare lo stream completo, `usage.prompt_tokens`, `usage.prompt_tokens_details.cached_tokens`, `timings.cache_n`, `timings.prompt_n` e `timings.predicted_n`. Distinguere le velocità di prefill e generazione dai tempi complessivi, incluso l'eventuale caricamento. `cached_tokens` e `cache_n` descrivono lo stesso riuso; `prompt_n` conta i token elaborati nella richiesta. Per testo ordinario verificare la somma di elaborati e recuperati rispetto al totale. [Tempi per richiesta](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/tools/server/server-common.cpp#L146-L165) · [Contatori dell'API chat](https://github.com/ggml-org/llama.cpp/blob/74e7f44650e264c311e777cd894e24f9847dc050/tools/server/server-task.cpp#L357-L364)
4. Per isolare il microbatch, mantenere la stessa richiesta, politica di cache, finestra, backend, kernel e sampling e variare solo `--ubatch-size`. Registrare risposta integrale, tempi ed errori. Al primo errore conservare il controesempio e interrompere le repliche identiche di quella configurazione. Una successiva esecuzione corretta vale per il singolo caso osservato.
