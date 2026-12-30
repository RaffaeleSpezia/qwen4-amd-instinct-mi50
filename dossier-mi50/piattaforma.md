# Macchina e tempi di trasferimento

[Indice](README.md) · [Inventario originale con moduli, canali e metodo di rilevazione](inventario.md)

## Dove passano i dati

| Componente | Configurazione rilevata |
|---|---|
| Scheda madre | Supermicro X9DRi-LN4+/X9DR3-LN4+, rev. 1.20A. Il firmware usa la stessa stringa per due varianti. BIOS AMI 3.2 del 4 marzo 2015 |
| CPU | Due Xeon E5-2620 v2 Ivy Bridge, 12 core e 24 thread totali, base 2,10 GHz, intervallo dichiarato 1,20–2,60 GHz, AVX e F16C, senza AVX2 e FMA |
| Memoria | 176 GiB installati, 168,85 GiB visibili a Linux. 20 moduli da 8 GiB e uno da 16 GiB, DDR3 ECC Registered 2Rx4 a 1066 MT/s |
| Nodo NUMA 0 | 96 GiB, canali 24/24/24/24 GiB. CPU logiche 0–5 e 12–17, vicine alla MI50 |
| Nodo NUMA 1 | 80 GiB, canali 24/24/32/0 GiB. CPU logiche 6–11 e 18–23 |
| GPU | Una AMD Radeon Instinct MI50 gfx906, 32 GiB HBM2 nominali, 31,984 GiB esposti. Backend Vulkan RADV 26.3.2 nella prova Q51. Tesla M40 esclusa |
| Collegamento | MI50 verso bridge PCIe 4.0 ×16, bridge verso host PCIe 3.0 ×16. Limite teorico host 14,67 GiB/s per direzione prima dell'overhead |

NUMA significa che ogni processore ha canali di memoria propri. Un accesso remoto attraversa anche il collegamento tra socket. HBM indica qui la memoria locale della GPU. Un esperto è un insieme di pesi scelto dal router del modello per elaborare una posizione. Se i pesi sono già in HBM, il calcolo può leggerli localmente. Per i restanti pesi contano anche il percorso PCIe e l'organizzazione delle copie.

## Misure indipendenti di memoria

Mediane storiche. MiB e GiB sono unità binarie. Le righe Vulkan rappresentano tempo trascorso lato host, incluse sottomissione e attesa della GPU. HIP usa eventi GPU.

| Prova | Nodo 0 | Nodo 1 | Campioni e interpretazione |
|---|---:|---:|---|
| CPU, copia di 64 MiB | 1.867,37 MiB/s | 1.255,83 MiB/s | 5, un core sul nodo 0. Circa 34,27 e 50,96 ms per copia, ricavati dalla banda |
| CPU, catena di letture dipendenti su 64 MiB | 153,95 ns | 256,65 ns | 5, latenza per accesso |
| RAM → HBM Vulkan, buffer driver 64 MiB | 12,16 GiB/s | 12,17 GiB/s | 12, circa 5,14 ms per copia. Nodo richiesto, residenza fisica ignota |
| Stesso percorso, 4 KiB | 99,15 µs | 98,86 µs | Timestamp interni GPU 6,88 e 6,72 µs |
| Vulkan, pagine importate 64 MiB | 6,57 GiB/s | 8,82 GiB/s | 12, pagine verificate. Ordine fisso locale poi remoto |
| HIP, RAM registrata 64 MiB | 4,903 ms | 6,880 ms | 5, pagine verificate. 12,75 e 9,08 GiB/s |

La copia CPU su un core non misura la banda aggregata dei canali DDR3. Nelle prove iniziali il ritorno HBM → RAM era verificato solo per correttezza. Vedi sotto per le nuove misure. Nessun risultato di questo dossier misura lo streaming da disco.

## Tempi durante una risposta

Nel controllo O013 del 24 dicembre, sul caso mele, i nove passi della risposta visibile durano 265,0 ms di mediana. Il thread principale attende il completamento GPU per 238,5 ms e spende circa 0,8 ms per inviare lavoro. La copia può procedere su altri thread. In O017, con tracciamento CPU, su otto passi si osservano 279,6 ms per passo, 249,5 di attesa, 5,7 nelle funzioni CPU tracciate e 22,1 ancora da attribuire. Le mediane separate non costituiscono una scomposizione additiva.

Con gli stessi 77 token il tracciamento porta la velocità da 13,85 a 13,46 token/s e il primo testo da 27,5 a 33,3 s. Un passo speculativo può produrre più token. L'attesa del thread include calcolo e sincronizzazione e non quantifica da sola il tempo del PCIe.

**Confronto con RAM più veloce.** Ripetere sul secondo sistema le tre collocazioni dei pesi, registrare banda misurata, latenze, affinità e quota di accessi locali. Confrontare variante e controllo sulla stessa macchina. Se domina il calcolo locale, aumentare la banda host può incidere poco. Se domina l'attesa dei pesi, la finestra utile per anticipare il calcolo cambia. Non abbiamo misurato un secondo server.

## Sonda Vulkan del 30 dicembre

[Programma e risultati](../revisione-mi50-rev03/04-hardware/). Mediane di 12 ripetizioni su macchina quieta. Il tempo a parete comprende la sottomissione e l’attesa.

| Direzione e cronometro | 4 KiB | 3 MiB, ordine di grandezza di un esperto | Banda a 64 MiB |
|---|---:|---:|---:|
| RAM → HBM, GPU | 6,9 µs | 242 µs | 12,3 GiB/s |
| RAM → HBM, parete | 103 µs | 330 µs | 11,8 GiB/s |
| HBM → RAM, GPU | 5,9 µs | 412 µs | 8,8 GiB/s |
| HBM → RAM, parete | 100 µs | 573 µs | 8,6 GiB/s |

I piccoli trasferimenti risentono di circa 100 µs di costo fisso lato host. Leggere direttamente dalla CPU la memoria GPU mappata ha dato 62–75 MiB/s. La banda degli shader sui pesi in RAM (7,7–12,4 GB/s) è una stima indiretta ricavata dalla prova isolata. La sovrapposizione effettiva di copie e calcolo resta da misurare con una traccia temporale.
