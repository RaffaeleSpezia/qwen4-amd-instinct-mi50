# Ultima prova del buffer circolare con protezione degli esperti
     
Due bracci sequenziali sulla stessa MI50 da 32 GiB. Il controllo A ricicla direttamente i tensori della vittima. B copia sullo slot libero, verifica il completamento della copia e l’assenza di lettori GPU, rivalida candidato e vittima, pubblica la coppia e ricicla lo slot liberato. La M40 calcola la stessa previsione in entrambi i bracci. Router e pesi Qwen restano quelli del modello.

## Configurazione

Qwen3.8-Flash-Next UD-Q4_K_XL, revisione `f5d175de2cf7f720d45d6064019a81fcf056e986`, ricetta Vulkan Q51-WAVE32, MTP Q8_0, KV FP16 tutta in RAM e contesto 262144. Riscaldamento mele, poi una risposta completa al problema del magazzino. Temperatura 1, top-k 20, top-p 0,95 e seme 42. Il risultato corretto è 278 con verifica indipendente.

Il limite di 809 copie per piano deriva dalla finestra più breve osservata (0,747 s), dal tempo massimo di chiusura del precedente gruppo di 32 copie (0,254 s), dalla banda minima di copia misurata sui tre controlli (6,905 GB/s) e dalla massima quantità di traffico ordinario osservata in una finestra (854.118.400 byte). La differenza finanzia 2.545.776.108 byte di slot, pari a 2,371 GiB. Il riparto assegna 710, 24 e 75 slot alle tre classi fisiche sulla base della domanda fredda osservata. Lo spazio è ricavato dai residenti già allocati. Il picco totale del riferimento è 30,63 GiB, con 1,35 GiB di margine misurato. Il dimensionamento è una stima per il banco. La capacità effettivamente esercitata si legge nei risultati.

## Regola di residenza

Le teste V4 stimano la quota delle chiamate entro 128 e 512 token. Il worker pondera per dieci chiamate per layer e token. Dalle due medie ricava la domanda media stimata nel tratto 129–512. Un valore negativo dovuto a incoerenza delle due teste viene portato a zero. La priorità d’ingresso usa il minore dei due tassi. La priorità di conservazione usa il maggiore. Per ogni formato si accoppiano assenti a priorità d’ingresso decrescente con residenti a priorità di conservazione crescente. Si ammette una coppia solo a vantaggio previsto positivo. La V4 non fornisce la data esatta del prossimo uso.

Gli ultimi quattro token confermati dopo ciascun uso proteggono l’esperto da un ritiro. Quattro blocchi consecutivi di otto token con uso osservato definiscono operativamente un esperto stabile. La protezione si rinnova se il riuso prosegue. Una bozza MTP o una previsione non rinnova la protezione. Entrambi i criteri valgono anche per le espulsioni ordinarie. La rivalidazione può annullare una copia già avviata.

## Evidenze

La patch parte dagli esatti sorgenti del banco Astra C06. Per `vk_chain.c` serve il file del checkpoint chain Vulkan, per gli altri file C quello del checkpoint gate C06. Il manifest riporta gli hash dei preimage, degli output, dei pesi e del binario. Il worker usa i pesi V4 originali. La validazione delle due teste confronta 24 vettori con l’esportatore originale.

Il denominatore dei cambi è la somma dei passaggi effettivi RAM→HBM del tier principale durante la richiesta completa, prefill incluso ed escluso il caricamento iniziale. La verifica riconcilia gli eventi con la differenza dei contatori nativi e separa le pubblicazioni successive alla risposta. Il fascicolo privato conserva input e risposte integrali, esecuzioni, piani, motivi di rifiuto, misure di memoria, uso successivo degli esperti e timestamp. Le velocità pubblicate riguardano il testo visibile. Un solo prompt non consente una stima della velocità generale del modello.

