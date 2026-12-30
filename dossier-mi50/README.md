# Colibrì Vulkan su AMD Instinct MI50

**Raffaele Spezia · prove del 20–30 dicembre 2026 · bozza tecnica per Vincenzo Fornaro**

Quanto lavoro si può togliere dal percorso che determina il tempo di risposta quando una parte degli esperti rimane nella RAM di sistema? Abbiamo isolato tre interventi su un server dual Xeon con DDR3. Il riuso delle allocazioni è il candidato prioritario sul banco locale. Il guadagno sul ramo corrente di Colibrì va misurato separatamente.

**[Risultati del 30 dicembre e analisi del riferimento upstream](rev03.md)** · Su cinque richieste il riuso da solo riduce dell’11,87% il tempo per token. Con le tre modifiche la riduzione arriva al 14,35%. Tre coppie per confronto sulla base di laboratorio. Su Magazzino la velocità del solo testo visibile sale da 14,05 a 16,67 token/s e la durata totale mediana scende da 38,11 a 35,78 s.

| Intervento | Risultato più informativo | Stato delle prove |
|---|---|---|
| [Due righe Q5_1 per wave64](modifiche.md#1-due-righe-per-wave64) | Proiezione GPU da 0,663 a 0,413 ms. Su 422 token identici, velocità visibile +2,2% | Diff, richieste, riepiloghi e verifica aritmetica disponibili |
| [Riuso delle allocazioni](modifiche.md#2-riuso-dei-buffer) | Sullo stesso testo, 228 intervalli da 28,73 a 24,74 s. Spariscono i tentativi saltati per coda piena | Provenienza confermata. Port compilato, prestazioni da verificare su main |
| [Calcolo anticipato](modifiche.md#3-calcolo-anticipato) | Con 6 richieste su 40 in RAM, −13,6% di tempo per operazione. Con tutto in VRAM, +3,6% | [Diff recuperato](patch/03-split-misto-o024.patch). Regressione confermata in HBM, opzione sperimentale |

**Come leggere i 16,05 token/s.** È la mediana durante il testo visibile di cinque richieste a caldo nella prova Q51. Il primo testo arriva dopo 24,34 s di mediana. Un utente che aspetta la risposta percepisce anche quella latenza. Il dato più utile per un altro computer è la variazione a parità di configurazione. I tre confronti hanno basi diverse e i guadagni non si sommano.

## Percorso di lettura

1. [Macchina e tempi di trasferimento](piattaforma.md) con [inventario dei 21 DIMM](inventario.md).
2. [Protocollo, domande, soluzioni e criteri di fedeltà](protocollo.md).
3. [Modifiche, risultati e regressioni](modifiche.md).
4. [Provenienza, controlli e procedura di replica](replica.md).

Per un primo controllo basta Python 3. Dalla cartella del dossier eseguire `python3 prove/verifica.py` senza opzioni di ottimizzazione. Il programma legge i dati locali e ricalcola il confronto Q51. Eseguire anche `python3 prove/verifica-rev03.py` per le 12 sessioni e i 60 testi visibili, mantenendo la struttura del repository. Non richiede pesi né GPU.

**Domanda per la revisione.** Ha senso prevedere una specializzazione Vulkan limitata a Q5_1 con sottogruppi da 64 e alle dimensioni provate, mantenendo il percorso corrente negli altri casi? Per il riuso dei buffer vorremmo verificare insieme le condizioni di fine lettura e di trasferimento della proprietà. Il terzo intervento rimane una proposta di esperimento.
