# NIDO · Libreria attiva di contesti per Colibrì

**Bozza 0.3 · 30 dicembre 2026 · Solo revisione con Raffaele. Nessuna attività assegnata.**

Questa cartella raccoglie la progettazione di un possibile incarico futuro per Astra. La sua presenza su GitHub, la chiusura di una campagna o una GPU libera non autorizzano l'avvio. Prima vengono completate tutte le ottimizzazioni e verifiche di Colibrì, poi si riesamina il piano sulla configurazione risultante. L'eventuale consegna richiede una decisione esplicita di Raffaele sulla revisione e sul perimetro da eseguire. Fino ad allora restano ferme anche le prove CPU, le preparazioni notturne e la creazione di servizi.

## Misure e comunicazioni degli agenti

[Protocollo del banco e avanzamenti](07-banco-verifiche-e-avanzamento.md). Nel futuro mandato tutti gli agenti dovranno rendere visibili prove concluse e restanti, ultimo dato verificato, blocchi, prossima azione e stima. Aggiornamenti spontanei circa ogni 30 minuti e immediati ai passaggi critici. Prima delle prove reali è previsto un collaudo locale senza invio. Nessun monitor è attivo.

## Prima revisione matematica

[Analisi R1 · Trasformazioni DeltaNet](06-matematica-deltanet.md) · [Modifiche alle prove F01–F10](03-fusione.md) · [Decisioni aperte](05-revisioni.md).

Il costo aggiuntivo denso è di 108 MiB per T a segmento nella geometria di riferimento. Prima di comprimere T direttamente si valuteranno il decadimento per testa e la rappresentazione della correzione rispetto all'identità scalata. I risparmi dipendono da ingressi, rango e lunghezza. Nessuna prestazione è stata misurata. R1 è redatta per il riesame con Raffaele. I capitoli 02 e 04 conservano la stesura 0.1.

## Obiettivo osservabile

Quando un agente riceve un incarico, NIDO dovrebbe aver già individuato i documenti autorizzati e preparato la parte utile del contesto. La misura principale è il tempo fino al primo testo leggibile di una risposta corretta. Si rendicontano anche risposte sbagliate, tempo totale, costo notturno, memoria e impatto sugli altri utenti.

Esempio guida per OSSO-01. Un documento descrive quale revisione del sensore monta il prototipo. Un altro associa la revisione al canale della scheda di acquisizione. La domanda richiede di collegare i due fatti. Il test varia domanda, ordine, revisione e presenza di un dato. Una risposta corretta a una domanda che si risolve leggendo solo il secondo testo non dimostra l'avvenuta integrazione delle fonti.

## Percorso di lettura e dipendenze

| Fase | Domanda da chiudere | Evidenza necessaria |
|---|---|---|
| R · [Revisioni](05-revisioni.md) | Cosa siamo disposti a sperimentare e con quali limiti? | Revisioni separate e decisione finale documentata |
| M0 · [Metodo e registro](01-metodo-e-registro.md) | Che cosa sappiamo già e quale eseguibile abbiamo davvero? | Inventario finale, impronte, prove riusabili e sole lacune |
| P1–P4 · [Persistenza](02-persistenza.md) | Quanto costa riprendere esattamente il lavoro dopo un riavvio? | Controlli numerici, negativi e curve tempo/memoria |
| F01–F05 · [Matematica](03-fusione.md) | La trasformazione è corretta a ingressi fissati e quanto costa archiviarla? | Riferimento CPU e misure numeriche |
| F06–F10 · [Modello reale](03-fusione.md) | Si conservano i collegamenti fra documenti su Qwen? | Deriva per strato, qualità, costo e limiti |
| L1–L4 · [Libreria](04-libreria-e-predizione.md) | Quali contesti meritano preparazione anticipata? | Confronto a budget identico con LRU e ricerca testuale |
| D · [Decisione](05-revisioni.md) | Cosa conservare, scartare o approfondire? | Rapporto riproducibile, limiti e procedura di ritorno |

Dopo M0, P1 è la prima prova operativa proposta. F01–F05 sono indipendenti dalla disponibilità della MI50. F06 richiede P2 e F01–F05 validi. L1 può basarsi sul solo riuso esatto dopo P2. L2 richiede le misure di P3. La fusione può fallire senza invalidare la libreria dei prefissi. Nessuna fase promuove automaticamente codice in produzione.

## Tre risultati da tenere separati

1. **Ripristino esatto.** Tornano gli stessi dati del checkpoint, validi per quel prefisso e profilo. Il controllo numerico distingue gli effetti della serializzazione da quelli di due esecuzioni del motore.
2. **Composizione algebrica.** A chiavi, valori e coefficienti fissati, un operatore di blocco riproduce lo stato finale del singolo strato entro l'errore numerico atteso.
3. **Fusione indipendente.** Documenti preparati separatamente vengono riutilizzati dopo un contesto diverso. È un'approssimazione dell'esecuzione completa finché manca una dimostrazione per l'intero modello. I dati prodotti restano separati dai checkpoint esatti.

## Fonti per la revisione

- [Banco di collaudo](../banco-collaudo/LEGGIMI.md) e [REV04 alla base della bozza](../banco-collaudo/ROADMAP-ASTRA-REV04.md). Questa copia è storica. Per il futuro M0 farà fede il ramo operativo aggiornato insieme ai rapporti locali e a [Nexus 14](https://github.com/RaffaeleSpezia/nexus/issues/14).
- [Colibrì 2.5.0](https://github.com/JustVugg/colibri/tree/250de8cee0a18a2fb5c4fb6ce5cf5a0d8532b5ca), [configurazione Qwen](https://huggingface.co/Qwen/Qwen3.8-Flash-Next-FP8/blob/main/config.json). Da confrontare con il GGUF e le patch finali.
- [HYPIC](https://arxiv.org/abs/2607.01299), [codice originale](https://github.com/redai-studio/HYPIC), [esempi Nebula](https://github.com/redai-studio/Nebula/blob/main/examples/README.md). Il riferimento a otto token di giunzione proviene da altri modelli. Nessuna compatibilità Qwen3.8/MI50/Vulkan presunta.
- [DwarfStar](https://github.com/antirez/ds4/blob/c9f4f1ed436bca455439dc8662e1c5e790bb0251/ds4_kvstore.c), [Marconi](https://arxiv.org/abs/2411.19379), [KVFlow](https://arxiv.org/abs/2507.07400), [HiCache](https://docs.sglang.io/docs/advanced_features/hicache_design), [CacheBlend](https://arxiv.org/abs/2405.16444), [Tail-Replay](https://arxiv.org/abs/2608.30310). Confronti progettuali. Prima di importare codice andranno fissati versione, dipendenze e licenza.

Tutte le soglie seguenti sono proposte da discutere. Il registro iniziale contiene zero esecuzioni NIDO.
