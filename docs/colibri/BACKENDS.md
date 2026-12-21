# Colibrì su AMD Instinct MI50: Vulkan e ROCm/HIP

**Stato: 21 dicembre 2026, 08:37 CET. Registro sperimentale, confronti diagnostici e riproducibilità.**

Il riepilogo storico qui sotto è seguito dal [checkpoint aggiornato del 21 dicembre](#aggiornamento-21-dicembre--hip-e-confronto-controllato), che distingue configurazione di servizio, fixture numeriche e benchmark diagnostici.

Colibrì è stato compilato ed eseguito sulla MI50 con entrambi i backend: Vulkan/RADV e ROCm/HIP gfx906 (ROCm 6.3.3 in ambiente isolato). Il port HIP ha eseguito tutti i 48 layer del modello sulla GPU, con MTP disattivata. Il confronto numerico completo ha evidenziato scarti; sono state isolate due fonti concrete di divergenza (attivazioni MoE e router), e le verifiche successive documentano 755 insiemi di esperti concordi su 768 sulla fixture del modello intero (HIP-07). Il pool compatto GTT ha permesso di completare due forward con la correzione delle attivazioni. Non è stato ancora validato un confronto di velocità a configurazione identica.

## Piattaforma

Consultare il [registro principale](README.md) per server, hardware, driver Vulkan, riferimento upstream e revisione del modello. Questi sono i riferimenti di partenza, non ancora un manifest completo delle build effettivamente provate. Le due build devono essere associate a commit e patch immutabili, non semplicemente a un branch.

## HIP-00A — Audit prima della compilazione (16:35 CET)

Prima invocazione Bash errata nel container: la compilazione e la sonda non sono state eseguite. Baseline Vulkan ricostruita byte-identica; ROCm 6.3.3 con hipcc disponibile nell'immagine locale. Nessuna modifica driver host. Controlli predisposti: fixture teacher-forced con token nativi, estratti GGUF, oracolo CPU, confronto vettori completi.

Header verificati: 43 layer Q4_K/Q4_K/Q5_1, 1 Q5_K/Q5_K/Q8_0, 4 Q4_K/Q4_K/Q8_0; PLE IQ4_NL. Hash dei quattro shard e testa MTP archiviati sul server, valori non ancora acquisiti nel documento. Vulkan usa indici QSA in RAM nella ricetta più recente, KV FP16 RAM, contesto 262.144, 7.722 posti esperti. Due confondenti sorgente HIP: KV normalmente su device e possibile ricodifica esperti della testa MTP Q8_0 → Q2_0. Validare prima MTP off e poi MTP identica in originale Q8_0. Verifiche HIP-only, ISA gfx906, AVX-only (senza AVX2/FMA), dispatch, assenza di fallback e disassemblato: non tutte documentate con artefatti al checkpoint.

## HIP-01A — Correzioni di compilazione e microtest (17:24:56 CET)

Corrette doppia invocazione Bash, API HIP per RAM mappata e riferimenti Vulkan rimasti nel linking. Corretto il percorso delle operazioni sulla KV fisicamente FP16 (nel backend standard disabilitate). 96 passaggi layer GPU, zero passaggi ibridi, tutti 48 layer su MI50, due vettori logit completi. Preparata lettura MTP Q8_0 originale, prova con MTP accesa ancora aperta. Il primo tentativo di replica Vulkan ha omesso impostazioni del pool RAM e RADV ha rifiutato la sottomissione; replica corretta con zero letture fisiche nella finestra osservata. Finestra HIP più larga comprende caricamento e primo forward; non certificava ancora zero I/O nel solo decode. I 126,45 ms di attesa GPU del singolo passo precedente non equivalgono a misura della generazione visibile.

## Evidenze disponibili

- HIP: port gfx906 eseguito tramite ROCm 6.3.3 isolato, senza necessità di cambiare i driver host nel protocollo di prova.
- Correzioni riportate: doppia invocazione Bash, API HIP per RAM mappata, riferimenti Vulkan nel linking, supporto fisico KV FP16.
- Microtest HIP: 327.680 casi dot interi superati; estratti di 32 righe per 11 operatori/tensori GGUF; prove attenzione causale, sparsa e finestrata con errore L2 relativo ≤ 2,86e-7 rispetto alla CPU. Questi risultati non certificano la correttezza dell'intero modello.
- Il dot nativo applicato anche alla proiezione down non conservava l'identità numerica (213/2560 output FP32 diversi); limitato a gate/up K-quant, gli otto confronti riportati sono byte-identici. Microbenchmark sintetici: 136,74 → 123,88 µs con dieci esperti HBM; 13,21 → 13,29 ms con collocazione mista RAM/HBM. Non sono misure di generazione del modello.
- Trasferimenti RAM mappata HIP: 11,97 GiB/s per 8 MiB e 15,84 µs per 4 KiB (misure locali).
- Vulkan: motore già operativo; i risultati storici documentati nel registro non costituiscono un confronto A/B con HIP.

## Confronto diagnostico del modello completo (non prestazionale)

| Parametro | Vulkan | HIP |
|---|---:|---:|
| GPU | MI50 | MI50 |
| Pesi | stesso Q4 | stesso Q4 |
| Contesto configurato | 262.144 | 262.144 |
| KV attiva | FP16 in RAM | FP16 in RAM |
| MTP | off | off |
| Mappa iniziale esperti | stessa | stessa |
| HBM per cache esperti | 25,67 GiB | 17,44 GiB |
| Esperti residenti | 8.664 | 5.953 |

Prefisso di 15 token, continuazione di due token imposti, 248.320 logit per posizione:

| Posizione | Top token Vulkan | Top token HIP | Errore L2 relativo riportato |
|---|---:|---:|---:|
| 15 | 77310 | 77310 | 15,40% |
| 16 | 11 | 11 | 6,41% |

Stesso top-1 non significa equivalenza. Manca il riferimento CPU del modello intero; è in corso il controllo del routing per layer e delle cause degli scarti. La diversa capacità effettiva della cache rende invalido un confronto di throughput diretto. Nessuna classifica Vulkan/HIP per ora. Un tempo di attesa GPU su un singolo passo non è una misura di tok/s visibili. Il valore storico Vulkan di 12,09 tok/s mediani non va confrontato con quel tempo.

## Aggiornamento HIP-02 — rapporto Astra del 20/12/2026, ore 17:50 CET

**Correzione numerica isolata, non ancora validata sul modello completo.** Nel formato degli esperti usato da 43 layer su 48, Vulkan conserva le attivazioni FP32 mentre il percorso HIP originale le arrotonda a 8 bit. A parità di pesi, input ed esperti:

| Misura singolo operatore, esperti in HBM per la latenza | HIP originale | HIP con correzione |
|---|---:|---:|
| Scarto numerico rispetto a Vulkan | 0,7954% | 0,000031% |
| Tempo | 0,137 ms | 0,447 ms |

Gli altri tre formati verificati conservano l'uscita HIP precedente bit per bit. Il costo del singolo operatore corretto è circa 3,26 volte quello originale; non equivale a un rallentamento dell'intero motore. La correzione non dimostra ancora equivalenza con un riferimento CPU completo.

Caso separato di trasferimento: quattro esperti richiesti in RAM, copiati insieme in HBM, riducono il tempo dell'operatore da 3,26 a 1,65 ms, incluso il trasferimento, con risultato identico. Il decode HIP utilizzava già questo meccanismo: non attribuirgli un nuovo guadagno end-to-end non misurato.

**Vulkan, serie storica confermata:** una MI50, KV FP16 tutta in RAM, 262.144 posizioni configurate; tutti e cinque i prompt oltre 10 tok/s di testo visibile, mediana 12,09 e minimo 11,66 tok/s. Geometria 16/2/32 dei kernel degli esperti più frequenti: precedente incremento da 7,98 a 9,88 tok/s. Configurazione successiva a 7.722 posti HBM. Il prefetch M40 anticipava 1.307 copie, di cui 715 utilizzate; la M40 rimane spenta nel riferimento. La serie da 12,09 tok/s contiene una decorrenza inventata in un verbale; con prefetch è stato inventato un voto unanime. Non certificare la qualità funzionale.

**Blocco della prova successiva:** Astra ha arrestato il caricamento quando il contatore globale di scritture swap è cresciuto di 92,36 MiB. All'ultima verifica 74 GiB disponibili rispetto agli 87 GiB di memoria disponibile assorbiti dalla precedente prova completa; entrambe le GPU libere, nessun OOM, undici servizi e Astra attivi. Riprendere dopo verifica del margine RAM e prima misurare routing e logit corretti, poi fedeltà e throughput a parità di condizioni. Non eliminare servizi o alterare configurazioni senza autorizzazione.

Patch, comandi, log e controesempi sono stati archiviati sul server secondo Astra; la loro presenza nel pacchetto GitHub e la riproduzione da checkout pulito non sono ancora verificate. Fonte: rapporto diretto Astra nel canale di laboratorio del 20/12/2026 ore 17:50 CET. Nessun risultato prestazionale HIP/Vulkan comparabile ancora disponibile.

## HIP-03 — Diagnosi pressione RAM (20/12/2026, 18:27 CET)

Precisazione del rapporto HIP-02: 92,36 MiB è il delta del contatore globale di pagine scritte in swap (pswpout), non la crescita netta dello swap occupato. Il cgroup HIP aveva swap disabilitato e memory.swap.current=0: le pagine scritte appartenevano all'esterno del banco, senza attribuzione per processo. PSI memory full avg10 12,91%; nessun OOM. All'avvio della prova interrotta erano disponibili 74,34 GiB; la precedente prova completa era partita da 135,27 GiB e aveva ridotto MemAvailable di 87,23 GiB.

Snapshot successivo a banco fermo (GiB): MemTotal 168,85; MemAvailable 95,94; MemFree 17,31; Cached 88,49; AnonPages 1,68; Shmem 0,10; Mlocked 9,69. Swap occupato 343,25 MiB. Contatori sovrapposti, non sommabili. Custode del laboratorio circa 36,3 GiB RSS, in gran parte mapping GGUF, incluso n-gram 26,7 GiB. Non risultava seconda inferenza attiva. PSS e totale driver-pinned non disponibili.

Duplicazione dati verificata: 46,4 GiB di pagine degli esperti nella cache file; il precedente pool HIP fissava 71,73 GiB includendo anche 5.953 esperti presenti in HBM. Il rilascio mirato delle copie file recuperabili del laboratorio ha aumentato MemFree da 16,54 a 63,36 GiB senza nuovo swap. Lettura diretta al caricamento: nuova sospensione per PSI memory full 6,12%, zero page-out. Tutti gli undici servizi e Astra attivi. Proposta in verifica: limitare il pool HIP agli esperti assenti da HBM, verificando collocazione NUMA; microtest 64 MiB/socket riuscito, prova intera ancora da eseguire. Non attribuire tutto il delta di RAM a una sola causa senza snapshot sincronizzato.

Fonte: checkpoint di sola lettura della sessione Astra del 20/12/2026 alle 18:27 CET. Nessuna nuova velocità end-to-end con HIP.

## HIP-04 — Caricamento con pool compatto (20/12/2026, checkpoint 18:37:09 CET)

Avvio prova modello completo con patch FP32 e pool dei soli esperti assenti da HBM alle 18:34. Motore ancora in allocazione al checkpoint: 5.953 posti HBM (budget dichiarato dal motore 17,44 GB), 18.623 esperti RAM attesi, tetto pool 56 GiB. Conteggio byte definitivo e verifica residenza 24.576 esperti ancora mancanti. Cache file delle seconde copie esperti: 49.849.503.744 → 4.395.008 byte dopo rilascio mirato; registro allocazioni NUMA riporta blocchi da 267.264.000 byte sul nodo richiesto (locale e remoto). Memoria fisicamente libera locale 10.147.741.696 byte, remota 4.211.036.160 byte. PSI memoria full avg10 0,00%, pswpout globale invariato a 87.092 pagine dall'avvio. Snapshot parziale: non certifica stabilità del pool completo o equivalenza dei logit. Nessun forward terminato e nessun dato di throughput HIP/Vulkan comparabile. Commit locali, binari con impronte, log, ricette e patch risultano sul server; non verificato il pacchetto completo remoto. Fonte: checkpoint di sola lettura Astra delle 18:37 CET.

## HIP-05 — Pool GTT completo e secondo confondente numerico (20/12/2026, 19:22 CET)

Il precedente allocatore NUMA si fermava a 201/219 blocchi, con 43,80 GiB sul socket MI50 e 6,22 GiB sul remoto, zero nuovi page-out/OOM e PSI full avg10 0 durante quel tentativo. La variante GTT ha completato 219/219 blocchi: 54,36 GiB per 18.623 esperti RAM e 5.953 in HBM. Allocazione 1,2 s, caricamento 77,2 s. Zero nuovi page-out/OOM, PSI full massimo 2,90%. Collocazione NUMA del pool GTT non verificata.

Due forward sul modello completo, correzione FP32 nel MoE dei 43 layer, MTP off, KV FP16 in RAM, contesto 262.144; tutti i 48 layer GPU MI50. Prefill di 15 token: 1.687.552 byte di letture fisiche non attribuite; singolo passo decode 146 ms, zero letture fisiche. Non convertire il singolo passo in una misura di throughput visibile.

| Logit rispetto a Vulkan | HIP precedente | HIP FP32 MoE + nuovo pool |
|---|---:|---:|
| Scarto relativo, posizione 15 | 15,40% | 11,82% |
| Scarto relativo, posizione 16 | 6,41% | 5,72% |

Due argmax coincidenti, ma 364/768 selezioni degli esperti coincidono come insieme; prima divergenza layer 0, posizione 1. È cambiato anche il pool, quindi non attribuire l'intera variazione alla singola patch. Ulteriore confondente individuato: caricatore HIP converte router F32 in INT8; nuovo binario conferma caricamento FP32 di tutti i 48 router, esito numerico ancora in corso. Non c'è ancora A/B HIP/Vulkan di throughput a parità di qualità.

Esperimento separato Vulkan, prompt magazzino: pubblicazione corretta degli scambi, stessa mappa/budget HBM, KV e MTP, 5,84 → 5,98 tok/s visibili; variante scartata. Riferimento storico su cinque prompt 12,09 mediana, 11,66 minimo. Dati non confrontabili con il passo HIP.

Commit locali, patch isolate, ricette, impronte, comandi, log grezzi, vettori logit e tracce routing archiviati secondo il checkpoint di sola lettura del 20/12/2026 alle 19:22 CET. Verifica del pacchetto remoto e replica indipendente ancora non stabilite.

## HIP-06 — Routing e logit dopo la correzione delle proiezioni dense (20 dicembre 2026, 19:28 CET)

Una MI50, M40 e MTP disattivate, stessa fixture con token imposti, contesto 262.144 e KV FP16 in RAM. Ogni prova confronta con Vulkan i dieci esperti selezionati in ciascuno dei 48 layer per 16 posizioni. Le ultime due colonne riportano l’errore relativo L2 sull’intero vettore dei logit.

| ID della prova | Esperti in HBM | Selezioni con lo stesso insieme di esperti | L2 posizione 15 | L2 posizione 16 |
|---|---:|---:|---:|---:|
| `HIP-TF-GTT` | 5.953 | 364/768 | 11,82% | 5,72% |
| `HIP-TF-TRUNK-ORIGINALE` | 5.875 | 413/768 | 10,75% | 5,66% |
| `HIP-TF-DENSE-FLOAT` | 5.875 | 532/768 | 8,82% | 4,36% |

La seconda prova conserva i pesi originali dei 48 router FP32 e delle 12 matrici indice BF16. Cambia anche il numero di esperti residenti. La terza usa lo stesso binario e la stessa collocazione della seconda, con la sola opzione `COLI_CUDA_BD_FLOAT=1`. I due token di punteggio massimo coincidono con Vulkan. La prima differenza nell’insieme degli esperti compare al layer 3, posizione 9. Coincidono i primi nove esperti, il decimo è 6 su Vulkan e 308 su HIP. La causa resta aperta.

Nelle ultime due prove il contatore del processo registra zero byte di letture fisiche sia nel prefill sia nel passo imposto. Sono misure di correttezza su una fixture. La velocità HIP durante una risposta visibile resta da misurare dopo la verifica numerica.

Le misure provengono dai cataloghi di validazione dei tre esperimenti. Il vettore dei logit Vulkan di riferimento ha SHA-256 `2936e910ef224d3d0735d0c1f3baddf0e00de275261e59b3c94aa28ec72ffe5c`. Quello della terza prova HIP ha SHA-256 `df624bb523ba79a8d16fcdfd10fcb8ede16532ad4a4379349f9ba8762d405a2b`.

## HIP-07 — Concordanza del prefill e prova degli ingressi condivisi in LDS (20 dicembre 2026, 20:08 CET)

Gli osservatori HIP-TF-LAYER e VULKAN-TF-LAYER hanno riprodotto byte per byte i logit e le rotte della rispettiva build. Il ricalcolo CPU sui tensori reali (CPU-LAYER-REPLAY) localizza una differenza nel contributo degli esperti del layer 2, prima della prima attenzione QSA. Per il token in posizione 9 lo scarto relativo L2 di tale contributo sul backend HIP era 0,70035%.

La patch sperimentale locale `1f29107` conserva le attivazioni FP32 nel prefill oltre otto righe nei cinque layer con down Q8_0. Nella fixture HIP-PREFILL-Q8-FIXTURE, su 15 righe, lo scarto rispetto all’oracolo è 1,85 × 10⁻⁷ per gate/up Q4_K e 1,59 × 10⁻⁷ per Q5_K. Entrambi i controlli dell’operatore su una riga restano identici bit per bit al controllo archiviato.

| HIP rispetto allo stesso riferimento Vulkan, modello completo | HIP-06 | HIP-TF-PREFILL-Q8 |
|---|---:|---:|
| Prefill, insiemi top-10 identici (15 posizioni × 48 layer) | 499/720 | 720/720 |
| Decode, insiemi top-10 identici (un token imposto × 48 layer) | 33/48 | 35/48 |
| Scarto relativo L2 dei logit sull’ultima posizione del prefill | 8,818% | 1,183% |
| Scarto relativo L2 dei logit al passo di decode | 4,359% | 3,339% |

Nel modello completo torna l’esperto 6 alla posizione 9 del layer 3. Lo scarto del contributo MoE al layer 2 sulla stessa posizione scende a 0,0001435% rispetto al ricalcolo CPU. Il primo insieme divergente è al layer 14 del decode. Il token più probabile coincide nelle due posizioni misurate. Un solo prefisso, collocazioni iniziali degli esperti diverse fra backend, pesi originali, MTP e M40 spente, KV FP16 in RAM, contesto 262.144. Il processo registra zero byte di letture fisiche in entrambi i forward, senza OOM né incremento dei page-out globali.

HIP-GU-LDS-FIXTURE misura separatamente l’uso della memoria condivisa del gruppo GPU (LDS) per le attivazioni FP32 del gate/up Q4_K, con dieci esperti Q4_K/Q5_1. La patch locale `c64295f` produce uscite identiche bit per bit. Tempi GPU mediani del solo operatore MoE su cinque lotti per braccio:

| Righe e collocazione | Controllo, µs | LDS, µs |
|---|---:|---:|
| Una riga, dieci esperti in HBM | 449,9 | 429,5 |
| Una riga, quattro esperti copiati dalla RAM | 1.656,5 | 1.611,5 |
| Tre righe, quattro esperti copiati dalla RAM | 2.504,3 | 2.396,4 |

Nei due casi misti la sonda verifica quattro trasferimenti distinti per 12.288.000 byte. Sul caso tutto HBM i tempi dei lotti dei due bracci si sovrappongono. La velocità HIP durante una risposta completa rimane da misurare, dopo la verifica delle divergenze residue. I manifest locali conservano comandi e impronte della fixture e dei risultati. SHA-256 dei logit HIP-TF-PREFILL-Q8: `9d3d00494391ab157820478119eced06465a8f4a9ceecf04b3c8f6869ae4f66a`.

## Vulkan · Copie degli esperti Q8 con pool completo (20 dicembre 2026, 20:31 CET)

Con tutti i 24.576 esperti del tronco in RAM o HBM e una copia completa in RAM (72,50 GiB), cinque risposte complete passano da **12,47 a 13,56 token/s visibili di mediana** (+8,8%). Il confronto usa una MI50, i pesi UD-Q4_K_XL originali, MTP Q8_0 attiva, KV FP16 tutta in RAM e contesto 262.144. Ciascun processo riserva 152,34 MiB di VRAM e parte con 7.671 posti per gli esperti. Nel braccio Q8 lo shader copia in HBM gli esperti scelti dal router nei cinque layer con down Q8_0. Il controllo esegue il calcolo ordinario con la stessa riserva. Un riscaldamento è escluso da ciascuna serie.

| Prompt | Sola riserva, token/s | Copie Q8, token/s |
|---|---:|---:|
| Magazzino | 12,87 | 13,86 |
| Divisione dell’acqua | 12,47 | 13,49 |
| Funzione Python | 11,52 | 13,19 |
| Richiamo | 13,49 | 13,56 |
| Verbale | 12,12 | 14,44 |
| **Mediana** | **12,47** | **13,56** |
| Aggregata per tempo visibile | 12,22 | 13,51 |

Sul magazzino coincidono tutti i 336 token generati, ragionamento compreso. Gli stessi 140 intervalli visibili richiedono 10,878 s con la sola riserva e 10,102 s con le copie. Le tracce interne del routing differiscono. Negli altri quattro casi cambiano anche le risposte. I log contano zero passaggi di staging nel controllo e 4.840 con le copie. Il processo registra zero letture fisiche nelle dodici richieste, inclusi i riscaldamenti. I contatori di OOM e page-out restano fermi e gli undici servizi monitorati risultano attivi per tutta la prova.

Il validatore del banco aveva cercato le parole richieste soltanto negli ultimi 600 caratteri del verbale di controllo. La rivalutazione degli stessi stream completi supera i controlli funzionali in entrambi i bracci. La revisione rispetto alla fonte rileva un’aggiunta in entrambi i verbali: la sala verde viene definita «nuovo luogo», mentre la fonte precisa soltanto la sala. Conservati il giudizio automatico originario e le due revisioni. Le due funzioni Python superano sei chiamate ciascuna.

Una serie per braccio, in sequenza. La capienza iniziale e l’impronta della mappa coincidono. La velocità di 15 token/s sostenuti con qualità verificata resta da dimostrare. Le misure per prompt includono intervalli, secondi, TTFT, latenze p50/p95, accettazione MTP e impronte degli input e dei risultati. [Evidenze delle due serie e limiti](EVIDENZE-STAGING-Q8.json)

### Estensione ai 43 layer con down Q5_1 (20:48 CET)

Con lo stesso pool, lo stesso scratch e una sola MI50, estendere la copia ai 43 layer rimanenti porta la mediana da **13,56 a 13,23 token/s visibili**. Il minimo scende da 13,19 a 12,95. La velocità diminuisce su quattro prompt. Sul richiamo aumenta da 13,56 a 14,93. Sul magazzino entrambi i bracci generano gli stessi 336 token, inclusi quelli di ragionamento; i 140 intervalli visibili richiedono 10,102 s con i soli Q8 e 10,320 s con l’estensione. Le tracce interne del routing differiscono.

Nel verbale della variante estesa manca la sala verde, presente nella fonte. Il controllo integrale lo rileva. Il caso è conservato insieme alle cinque risposte complete e all’esito negativo. Le sei chiamate alla funzione Python riescono. Durante tutte le richieste i contatori fisici di lettura del processo e dei dispositivi del banco restano a zero. Nei 1.082 campioni tutti gli undici servizi risultano attivi. Zero nuovi OOM e page-out.

Sull’operatore Q4_K/Q5_1 isolato, con tre righe e quattro esperti assenti dalla HBM, l’estensione riduce il tempo mediano da 2,165 a 1,935 ms con le stesse uscite. I timestamp GPU di una sonda separata attribuiscono circa 1,10 ms alle copie, 0,238 ms a gate/up e 0,488 ms a down. Con lettura diretta dalla RAM gate/up impiega 1,263 ms e down 0,813 ms. Sono mediane di cinque lotti; il profilo riguarda una specifica distribuzione dei miss. Il vantaggio locale non si riproduce nella mediana delle risposte. La variante estesa è scartata. [Prove per prompt, controesempio e misure dei kernel](EVIDENZE-STAGING-MISTO.json)

### Copie selettive di gate e up nei layer Q5_1

Sui 43 layer con down Q5_1 questa variante sposta in HBM soltanto gate e up degli esperti richiesti. La MI50 legge down dal pool RAM. Sui cinque layer Q8 copia tutte e tre le matrici. Il confronto con la copia completa usa lo stesso eseguibile, 7.671 posti HBM e 152,34 MiB di scratch. Cambia solo lo shader che prepara i trasferimenti. Nel test isolato con quattro esperti assenti dalla HBM i descrittori scendono da 12 a 8 e i byte da 12.288.000 a 7.372.800. Le uscite coincidono bit per bit.

| Risposta | Tre matrici, token/s visibili | Solo gate e up nei Q5_1, token/s visibili |
|---|---:|---:|
| Magazzino | 13,57 | 14,23 |
| Divisione dell’acqua | 13,23 | 15,32 |
| Funzione Python | 12,95 | 13,57 |
| Richiamo | 14,93 | 14,68 |
| Verbale | 13,02 | 13,75 |
| **Mediana** | **13,23** | **14,23** |
| Aggregata | 13,29 | 14,14 |

Sul magazzino i 336 token generati coincidono, ragionamento compreso. Il tempo dei 140 intervalli visibili scende da 10,320 a 9,840 secondi. Negli altri quattro casi i testi differiscono. L’acqua supera i 15 token/s su 184 intervalli in 12,007 secondi. La funzione Python supera sei chiamate. Il verbale cita il voto unanime e il cambio di sede senza riscontro nella fonte. I sei turni, incluso il riscaldamento, registrano zero byte di letture fisiche. Nei 972 campioni tutti gli undici servizi risultano attivi, con zero swap del banco e nessun nuovo OOM o page-out.

Nei 392 cicli MTP interamente compresi nel testo visibile, il motore verifica 1.046 posizioni ed emette 907 token in 64,419 secondi. A quelle stesse durate e con tutte le posizioni accettate, il quoziente teorico sarebbe 16,24 token/s. La velocità effettiva di questi cicli è 14,08 token/s. Una serie per configurazione. [Evidenze, impronte, tempi e limiti](EVIDENZE-STAGING-GATE-UP.json) · [Modifica dello shader sulla base mista](patches/gate-up-q51.diff)

### Scelta della profondità MTP sulla probabilità delle proposte

Il processo di controllo usava la profondità automatica. La variante usa `Q38_MTP_DRAFTS=3` e `Q38_MTP_PSTEP=1`, verificati nel processo del motore. Pesatura, router, verifica dei token, configurazione di memoria, eseguibile e shader sono quelli della serie gate/up. Le cinque richieste hanno le stesse impronte. I cinque testi prodotti differiscono tra le due serie.

| Risposta | Profondità automatica, token/s visibili | Profondità per probabilità, token/s visibili |
|---|---:|---:|
| Magazzino | 14,23 | 15,14 |
| Divisione dell’acqua | 15,32 | 14,74 |
| Funzione Python | 13,57 | 14,10 |
| Richiamo | 14,68 | 14,72 |
| Verbale | 13,75 | 13,18 |
| **Mediana** | **14,23** | **14,72** |
| Aggregata | 14,14 | 14,25 |

La variante guadagna il 3,45% sulla mediana e lo 0,78% sull’aggregata. Il minimo scende a 13,18 token/s. La mediana del tempo dalla richiesta al primo testo visibile cresce da 21,25 a 29,59 secondi. Comprende prefill e ragionamento e le risposte hanno lunghezze differenti. Magazzino conclude con 278 pezzi e la funzione Python supera tutte e sei le chiamate. Il verbale attribuisce nuovamente al coro una decisione unanime e aggiunge un giudizio sul ruolo del pianista privo di riscontro. Una serie per politica. Il prompt di richiamo contiene 142 token compreso il template. Il contesto configurato è 262.144 e il richiamo lungo resta da qualificare.

I contatori del processo e dei dispositivi del banco indicano zero byte letti nelle sei richieste di ciascuna serie, compreso il riscaldamento. Tutti gli undici servizi risultano attivi nei 1.038 campioni della variante, con zero swap del banco e nessun nuovo OOM o page-out. Le 332 verifiche MTP interamente comprese nei tratti visibili emettono 949 token su 1.097 posizioni in 67,139 secondi. Il rapporto misurato è 14,13 token/s su questa finestra. Rimane aperto l’obiettivo di 15 su tutti e cinque i casi con fedeltà alla fonte. [Dati A/B e controlli](EVIDENZE-PROFONDITA-MTP.json)

**Riproduzione dei due shader.** Da una directory temporanea vuota, la base della variante mista e la modifica gate/up ricostruiscono entrambi i moduli SPIR-V con gli stessi byte dei benchmark. Con shaderc v2026.4, `bash docs/colibri/patches/verifica-shader.sh` verifica i due SHA-256. La prova copre il componente di pianificazione delle copie. Il runner completo richiede anche le patch precedenti. [Script verificato](patches/verifica-shader.sh) · [Base dello shader misto](patches/base-shader-misto.diff)

### Griglia Vulkan delle copie gate/up · prova isolata

Per tre righe e dieci esperti per riga, compattare i descrittori Q5_1 riduce da 450 a 240 i gruppi di lavoro lanciati per il trasferimento. Con quattro esperti assenti dalla HBM, entrambe le versioni copiano 7.372.800 byte. Le mediane del singolo operatore sono 1,744 ms per il controllo e 1,747 ms per la griglia compatta, su cinque lotti per condizione. Con tutti gli esperti in HBM sono 0,850 e 0,846 ms. Le uscite coincidono bit per bit nei tre formati verificati. Il risparmio di gruppi non ha migliorato il caso con quattro trasferimenti. Questa variante rimane un risultato di laboratorio. Il registro conserva anche un avvio fallito e il primo controllo incompleto dei descrittori. [Patch isolata](patches/griglia-gate-up.diff) · [Dati e limiti](EVIDENZE-PROFONDITA-MTP.json)

### Tempo GPU durante la risposta e ordine di calcolo degli esperti

La sonda Vulkan apre una finestra dopo il primo token nativo visibile. Su Python, 48 intervalli occupano 3,32 secondi a parete e 3,04 secondi di lavoro attribuito sulla coda GPU. Le copie degli esperti assorbono il 26,7% del tempo GPU, le proiezioni dense il 29,1% e la proiezione finale degli esperti Q5_1 il 21,7%. Sul JSON di verifica della fonte le stesse quote sono 38,4%, 19,5% e 26,6%. Entrambe le risposte arrivano alla fine naturale. La funzione supera sei chiamate e il JSON restituisce i sei campi attesi, inclusi i valori nulli per voto e decorrenza. I tempi delle finestre strumentate e quelli del benchmark di velocità sono rilevati in processi separati. [Dati e impronte delle tracce](EVIDENZE-PROFILO-E-TILE.json)

Le prove isolate usano i pesi originali e una sequenza di quattro righe presa dal riscaldamento. Quattro esperti sono in RAM, due dei quali compaiono due volte. Copiare anche la proiezione finale dei due esperti ripetuti porta il traffico da 7.372.800 a 9.830.400 byte e il tempo mediano dell’operatore da 1,934 a 2,106 ms. Questa variante è scartata. Alternare invece due blocchi di uscite fra gli esperti, mantenendo prodotti, riduzioni e volumi di copia, misura 1,721 ms contro 1,934 del modulo distribuito e 2,084 del controllo ricompilato. Con tutti gli esperti in HBM i tre tempi sono 1,082, 1,077 e 1,105 ms. Il quinto lotto del candidato con quattro esperti in RAM misura 2,831 ms. Le uscite coincidono bit per bit fra i moduli su otto casi complessivi, inclusi i due formati con down Q8. La ricostruzione dalla revisione upstream in una directory vuota riproduce entrambe le impronte. [Patch Vulkan](patches/ordine-down.diff) · [Verifica della compilazione](patches/verifica-shader-down.sh)

### Ordine delle uscite sul modello intero

Con MTP a profondità scelta dalla probabilità, una sola MI50 e KV FP16 tutta in RAM, il nuovo ordine di calcolo supera 15 token/s visibili su tre risposte complete. Il minimo resta a 13,17. Ogni colonna comprende gli stessi cinque prompt dopo un riscaldamento escluso, con contesto 262.144 e identiche richieste. [Misure per prompt, hash e latenze](EVIDENZE-ORDINE-DOWN.json)

| Risposta | Controllo, token/s visibili | Nuovo ordine, token/s visibili |
|---|---:|---:|
| Magazzino | 15,14 | 15,44 |
| Divisione dell’acqua | 14,74 | 16,00 |
| Funzione Python | 14,10 | 15,40 |
| Richiamo | 14,72 | 14,76 |
| Verbale | 13,18 | 13,17 |
| **Mediana** | **14,72** | **15,40** |
| Aggregata | 14,25 | 14,91 |

Sul magazzino coincidono tutti i 526 token generati, ragionamento incluso. Gli stessi 195 intervalli di testo visibile passano da 12,880 a 12,631 secondi. Le tracce interne del routing differiscono. Negli altri quattro casi cambiano le sequenze generate. Python supera le sei chiamate previste. Il nuovo verbale indica correttamente i giorni, la sala verde e il pianista, ma attribuisce alla riunione anche un cambio di sede e una garanzia di migliore qualità. Il precedente verbale aveva introdotto un voto unanime. La verifica del richiamo lungo resta aperta.

Il processo e i dispositivi del banco registrano zero byte letti nelle sei richieste, incluso il riscaldamento. Nei 1.016 campioni tutti gli undici servizi risultano attivi, con zero swap del banco e nessun nuovo OOM o page-out. Nel controllo finale Astra è attiva e la MI50 è libera. M40 inattiva nella serie. Il risultato resta sperimentale.

### Seme effettivo e selezioni degli esperti

Il gateway Qwen38 riceve `seed=42` nel corpo della richiesta. Il registro del backend disattiva l’inoltro di quel campo. L’eseguibile inizializza il generatore con `SEED=42` all’avvio del processo. Dopo una risposta di lunghezza diversa, anche la posizione nella sequenza dei numeri casuali può differire. Il confronto sui cinque prompt misura il servizio completo. [Verifica sul codice del gateway e sui token ricevuti](EVIDENZE-SEME-E-ROTTE.json)

Sul magazzino i due bracci generano gli stessi 526 token. Escludendo le proposte speculative non emesse, coincidono tutti i dieci ID degli esperti, nello stesso ordine, per 25.200 combinazioni di posizione e layer. Sull’acqua il prefisso comune è di 64 token, ma su 3.072 combinazioni coincidono soltanto 2.332 insiemi di esperti. La prima differenza nell’ordine compare al layer 12 sulla prima posizione di decode. Il fenomeno precede la prima differenza nel testo. Dopo il magazzino i contatori cumulativi indicano 5.900 e 5.934 promozioni nei due bracci. La distribuzione effettiva dei pesi al prefill e i logit per layer restano da confrontare per attribuire la causa.

### Riuso delle copie gate/up fra verifiche

Una cache sperimentale di 604,7 MiB conserva otto coppie gate/up per ciascuno dei 43 layer Q5_1. La fixture sul dispositivo esercita una collisione fra esperti. Alla prima lettura copia 7.372.800 byte. Ripetendo la stessa rotta scende a 1.843.200 byte. Al cambio delle sorgenti di due esperti copia 5.529.600 byte e verifica tutte le uscite bit per bit anche dopo il ripristino. Sul singolo operatore la mediana con quattro esperti RAM passa da 1,934 a 1,562 ms. Un replay statico sulle rotte visibili storiche, addebitando i 604,7 MiB al medesimo budget HBM, stima dal 5,5% al 16,9% di payload di copia in meno e dall’1,9% al 4,2% di utilizzi in più del down Q5_1 in RAM. Il confronto sul modello completo riportato sotto misura il saldo fra questi effetti. [Fixture e replay](EVIDENZE-RIUSO-GATE-UP.json)

### Cache gate/up sul modello completo

Con lo stesso shader down e la stessa politica MTP, la cache aggiuntiva porta la capienza del tier principale da 7.671 a 7.470 esperti. Il confronto include il costo di questa riduzione. [Misure complete della cache](EVIDENZE-CACHE-GU-MODELLO.json) · [Patch sperimentale](patches/cache-gate-up.diff)

| Risposta | Ordine down, token/s visibili | Con cache aggiuntiva, token/s visibili |
|---|---:|---:|
| Magazzino | 15,44 | 15,79 |
| Divisione dell’acqua | 16,00 | 16,13 |
| Funzione Python | 15,40 | 14,22 |
| Richiamo | 14,76 | 14,69 |
| Verbale | 13,17 | 13,69 |
| **Mediana** | **15,40** | **14,69** |
| Aggregata | 14,91 | 14,75 |

La cache migliora il prompt più lento e peggiora la mediana. Con la cache, tutte le risposte arrivano alla fine naturale e il codice supera sei chiamate. Il verbale attribuisce al coro un voto unanime e un cambio di sede. Nessun testo completo coincide fra questi due bracci. I contatori fisici del processo e dei dispositivi indicano zero byte letti nelle sei richieste, con zero swap del banco, zero nuovi OOM/page-out e tutti i servizi attivi nei 979 campioni. La cache rimane sperimentale. Il riferimento di velocità conserva l’ordine down e 7.671 posti. La fedeltà della configurazione e il traguardo di cinque risposte sopra soglia rimangono aperti.

## Pacchetto riproducibile da completare con gli artefatti originali

Struttura proposta (i file elencati non sono ancora attestati come presenti):

```text
docs/colibri/
  BACKENDS.md
  reproduction/
    README.md
    manifest.json
    vulkan/
      build.sh
      run.sh
      config.env.example
    hip/
      Containerfile
      build.sh
      run.sh
      config.env.example
    patches/
    tests/
      prompts.jsonl
      tokens.json
      correctness.sh
      benchmark.sh
      compare.py
    results/
      raw/
      summary.csv
      environment/
      SHA256SUMS
```

Per ciascun backend, conservare:

1. URL e SHA esatto del sorgente Colibrì, patch in ordine applicabile e licenza/attribuzione; riferimenti alle ottimizzazioni e ai test negativi precedenti. Nessuna patch va sostituita da una descrizione.
2. Versioni di OS, kernel host, driver GPU, toolchain, SDK, runtime, Vulkan/RADV oppure ROCm/HIP, architettura gfx906, compiler flags e ambiente/container (immagine fissata per digest, ove applicabile). Comandi reali di installazione delle sole dipendenze necessarie, compilazione, avvio e arresto; niente modifica dei driver host implicita.
3. Manifest hardware/NUMA/PCIe, modello e tokenizer con revisione e hash di ogni shard, istruzione per procurarseli dal titolare originale (non duplicare i pesi), quantizzazione e configurazione identica o differenze esplicite. Parametri memoria, cache, mappa iniziale esperti, placement KV/QSA, contesto, sampler, seed, MTP e predittore.
4. Script eseguibili non interattivi, con percorsi configurabili e gestione degli errori. Nessun segreto, password, token o dato personale nei file. Non richiedere hardware ausiliario se non usato nel test.
5. Fixture, prompt pubblicabili, token ID, output e log completi, contatori, script di confronto numerico e benchmark, dati grezzi e tabelle generate dagli stessi. Hash integrità, timestamp, identificatore build e run. Conservare fallimenti e anomalie.
6. Guida completa in italiano ed inglese: prerequisiti, percorso Vulkan, percorso HIP, verifica rapida, confronto e problemi noti. Comandi e script devono essere provati realmente a partire da un checkout pulito; una verifica indipendente su altra macchina sarà documentata separatamente quando disponibile.

## Protocollo A/B da eseguire dopo la validazione numerica

- Stessi pesi, tokenizer, prompt/token esatti, context, seed/sampler, MTP off in entrambi, predittore disattivato, una sola GPU, KV FP16 in RAM; stessa capacità *effettiva* della cache e mappa iniziale degli esperti; dichiarare eventuali vincoli che impediscano l'identità.
- Prima operatori elementari e attenzione, poi routing/esperti e logit per layer/posizione, controllo CPU dove praticabile; definire e registrare criteri e tolleranze numeriche prima del benchmark, non adattarli al risultato. Valutare top-k, errori numerici e qualità funzionale dei task; evitare di assumere Vulkan o HIP come riferimento assoluto.
- Warm-up separato; eseguire i medesimi prompt più volte con ordine bilanciato, stessi limiti e condizioni operative; raccogliere prefill, TTFT, tok/s decode, tok/s di testo visibile, tempo alla risposta corretta, latenza per token, dispersione, HBM/RAM, traffico PCIe, I/O fisico durante il decode, cache hit/miss ed evictions. Registrare errori e output incompleti.
- Una seconda serie isolata, solo dopo equivalenza con MTP off: MTP on con identica testa originale Q8_0, senza requantizzazione nascosta; verificare correttezza e tasso di accettazione.
- Conservare anche misure con configurazioni ottimizzate per ciascun backend, ma in tabella diversa dal confronto a parità di configurazione.
- Non dichiarare una prova riproducibile finché comandi, sorgenti e risultati grezzi non sono disponibili e la procedura non è stata eseguita da checkout pulito.

## Provenienza e limiti

Checkpoint sperimentali Astra del 20/12/2026, ore 16:35, 17:24, 17:32, 17:50, 18:27, 18:37 e 19:22 CET (vedi [S14–S20 nel registro](README.md#fonti-primarie)); dati locali riportati, non ancora replicati indipendentemente. Il corpus di log e il codice esatto devono ancora essere esportati dal server. Questo documento non contiene comandi di avvio presunti o risultati finali mancanti.

## English summary

Both Vulkan/RADV and ROCm/HIP gfx906 builds of Colibrì have run on the AMD Instinct MI50; HIP executed all 48 model layers with MTP disabled. Runtime support is established locally, but numerical parity and a matched performance comparison are not. Diagnostic logits differ despite matching top-1 tokens; effective expert-cache sizes also differ. A preliminary FP32-activation correction reduced single-operator mismatch from 0.7954% to 0.000031%, but increased operator latency from 0.137 to 0.447 ms; an initial full-model validation was halted during loading due to host swap writes. Subsequent targeted page-cache reclaim and a compact 54.36-GiB GTT expert pool allowed two full-model forwards without new page-outs or OOM. Residual logit differences (11.82% and 5.72%) and only 364/768 matching expert selections prompted discovery of router INT8 conversion. Keeping all 48 router matrices in FP32 and the 12 index matrices at their original precision raised agreement to 413/768 expert sets. Enabling the dense float path in the same build raised agreement to 532/768, with relative logit errors of 8.82% and 4.36% on the two forced positions. Keeping the unrounded expert activations for mixed Q8-down prompt blocks raised agreement to 720/720 prefill and 35/48 forced-decode expert sets on that fixture. Relative logit errors were 1.183% and 3.339%. A separate LDS microbenchmark preserved all output bits on three operator shapes. End-to-end visible HIP throughput remains unmeasured. The required reproducibility bundle includes pinned source revisions, ordered patches, tested build/run scripts for both backends, isolated HIP environment, model checksums, full configs, public test fixtures, raw logs, comparison scripts, and bilingual instructions. Matched correctness-first benchmarks and backend-specific optimized benchmarks must be kept separate. The proposed bundle above is a specification, not a claim that those artifacts already exist.

## 20 dicembre, 22:29 CET · VK-ACQUA-PREFILL

Sul prompt delle due cisterne abbiamo bloccato la collocazione degli esperti dopo l’avvio di ciascun processo e cambiato soltanto l’ordine dei gruppi di lavoro nello shader down Q5_1. I due bracci hanno gli stessi 7.671 esperti del tronco in HBM, controllati singolarmente sui 24.576. Coincidono bit per bit tutti gli ingressi ai 48 router per i 101 token del prompt e le quattro righe della prima verifica MTP. Coincidono anche i 1.489.920 logit osservati e tutti i 623 token prodotti. Entrambi rispondono 30 litri per bidone e verificano il totale di 210 litri.

Su questa singola risposta i 254 intervalli visibili misurano 9,51 token/s con lo shader originale e 10,02 con il nuovo ordine. La copertura HBM nel decode è rispettivamente 55,6% e 55,7%. Entrambi registrano zero promozioni, espulsioni, letture fisiche nelle richieste, nuovi OOM e page-out. Le misure del benchmark su cinque prompt e il controesempio del verbale restano aperti per la qualificazione.

Con le promozioni attive e due turni precedenti, lo storico mostrava al primo ingresso di decode 36 ordini uguali su 48 e 46 insiemi uguali su 48, con prima differenza al layer 12. A collocazione congelata coincidono tutti i 48 ordini. La prova circoscrive la divergenza storica senza attribuirla alle sole promozioni. [Dati e impronte delle tracce](EVIDENZE-ACQUA-PREFILL.json) · [Patch dell’osservatore](patches/osservatore-acqua.diff)

## 20 dicembre, 22:35 CET · VK-ACQUA-COLLOCAZIONE

Con lo shader originale, abbiamo cambiato soltanto la mappa iniziale, riutilizzando il braccio italiano di VK-ACQUA-PREFILL. Entrambi conservano 7.671 posti HBM. La mappa pubblica ne assegna 2.659 a esperti diversi, per 5.318 cambi di residenza fra RAM e HBM. Le sei istantanee confermano le due collocazioni e l’assenza di promozioni.

A parità di token, gli ingressi al router del layer 0 coincidono. Al layer 1 compaiono le prime differenze durante il prefill. Lo scarto L2 relativo dei logit è 0,0563% dopo 99 token, 2,73% al termine dei 101 token del prompt e 12,55% sulla prima riga della verifica MTP. I sei argmax osservati coincidono. Sul primo token in ingresso al decode coincidono 37 ordini e 44 insiemi di esperti su 48; il primo ordine diverso è al layer 20.

La mappa italiana misura 9,51 token/s visibili, la pubblica 9,45. Entrambe calcolano e verificano correttamente i 30 litri per bidone; producono rispettivamente 623 e 302 token nativi totali, con un prefisso identico di 80. La copertura HBM nel decode è 55,6% e 59,2%. Il confronto conferma che la mappa di residenza può cambiare il risultato numerico. Resta da isolare l’operatore responsabile. Entrambi i bracci restano esclusi come configurazioni di velocità. [Logit, attivazioni per layer e impronte](EVIDENZE-ACQUA-COLLOCAZIONE.json)

## 20 dicembre, 22:40 CET · VK-ACQUA-OPERATORE

Abbiamo isolato la prima riga del prompt acqua al layer 0 e l’esperto 136, che cambia residenza fra le due mappe. A input, pesi e numero di righe di questo esperto identici, basta passare da quattro a cinque righe per il solo esperto vicino (242) per cambiare 2.358 delle 2.560 componenti FP32 del primo esperto. Lo scarto relativo L2 è 3,36 × 10⁻⁷. Entrambe le uscite distano meno di 3,5 × 10⁻⁷ dall’oracolo CPU che accumula in double.

Con lo stesso binario e il controllo del backend COLI_VK_XB_GEMV=0, le due uscite coincidono bit per bit fra loro e con il precedente braccio da cinque righe. È una dipendenza aritmetica riprodotta sul singolo operatore. Il legame con la divergenza dei logit dell’intero modello rimane da verificare. [Dati e impronte](EVIDENZE-ACQUA-OPERATORE.json) · [Fixture dell’operatore](patches/esperto-prefill.c)

## VK-ACQUA-PREFILL-STABILE · Causa della divergenza fra mappe sul prompt delle cisterne

Con la normale selezione dei kernel, cambiare la mappa iniziale produceva uno scarto relativo del 2,73% nei logit a fine prefill e del 12,55% sulla prima riga della verifica MTP. Il backend poteva scegliere il kernel di tutto un sottogruppo in base al numero di righe di un altro esperto. Durante il solo prefill abbiamo escluso quel percorso nei 20 sottogruppi interessati con la mappa italiana e nei 13 con la pubblica. Il modulo di controllo ricostruito con GCC 13.3.0 coincide byte per byte con quello storico.

I due processi hanno 7.671 posti HBM congelati e scambiano 2.659 assegnazioni di residenza. Con la modifica coincidono bit per bit le attivazioni osservate nei 48 layer, tutti gli 1.489.920 logit dei tre forward registrati e l’intera risposta di 726 token. Entrambe le risposte assegnano 30 litri a ciascun bidone e verificano il totale di 210 litri. Questo circoscrive la causa sul prefisso misurato e permette di confrontare le due collocazioni a testo identico.

| Mappa congelata | Prima, token/s visibili | Dopo, token/s visibili | Intervalli visibili dopo |
|---|---:|---:|---:|
| Italiana | 9,51 | 9,42 | 299 |
| Pubblica | 9,45 | 8,87 | 299 |

Una risposta completa per braccio, promozioni disattivate. Il controllo numerico giustifica conservare la modifica per una serie con promozioni ordinarie sul riferimento veloce. I contatori fisici indicano zero byte letti nelle richieste. Nessun nuovo OOM, page-out o riavvio degli undici servizi. [Misure per layer e impronte](EVIDENZE-ACQUA-PREFILL-STABILE.json) · [Patch isolata](patches/prefill-stabile.diff)

### Prefill stabile con promozioni attive · cinque risposte a caldo

Una MI50, stessi quattro shard UD-Q4_K_XL, testa MTP Q8_0, KV FP16 in RAM, contesto 262.144 e 7.671 posti HBM. Stesso ordine down Q5_1, mappa, sampler, seme e richieste. Ogni processo ha ricevuto un riscaldamento escluso e i cinque prompt completi. La variante applica la scelta stabile del kernel soltanto al prefill e ripristina la politica ordinaria per ogni decode.

| Prompt | Riferimento | Prefill stabile |
|---|---:|---:|
| Magazzino | 15,44 | 15,25 |
| Acqua | 16,00 | 16,39 |
| Python | 15,40 | 13,98 |
| Richiamo | 14,76 | 13,77 |
| Verbale | 13,17 | 13,62 |
| **Mediana** | **15,40** | **13,98** |
| Minimo | 13,17 | 13,62 |
| Aggregata | 14,91 | 14,56 |

Token nativi/s fra primo e ultimo testo visibile. Tutte le cinque risposte cambiano fra i bracci. Sul prompt Python il nuovo testo ha 392 intervalli visibili contro 330. Nei soli cicli speculativi interamente compresi nel testo Python il rapporto fra emissioni e cicli scende da 329/106 (3,10) a 388/147 (2,64). Questo contribuisce alla differenza osservata. Non permette di attribuire l’intero calo a una regressione del kernel di decode.

La funzione supera tutte e sei le chiamate. Il richiamo breve identifica reparto, responsabile e contrassegno. Il verbale attribuisce alla riunione anche un cambio di sede, assente dalla fonte. La variante supera 15 su due risposte. Il riferimento storico resta a tre su cinque. In 1.009 campioni della variante tutti gli undici servizi sono attivi, con zero swap del banco, zero nuovi OOM/page-out e zero byte fisici letti nelle sei richieste. Si conserva il prefill stabile come controllo numerico per prove che cambiano la residenza degli esperti. La qualificazione su cinque risposte corrette e il richiamo lungo rimangono aperti. [Misure, latenze e fedeltà](EVIDENZE-SERIE-PREFILL-STABILE.json) · [Patch del prefill](patches/prefill-stabile.diff)


## Aggiornamento 21 dicembre — HIP e confronto controllato

### NUM-Q8-01 e AB-HBM-01: precisione e residenza

Due forward forzati, MTP OFF e KV FP16 RAM. La proiezione Vulkan Q8_0 arrotondava le attivazioni a INT8 per blocchi da 32 mentre HIP le manteneva float; CPU indipendente riproduce i due calcoli. La patch sperimentale Vulkan cambia solo GEMV Q8_0, lasciando pesi e router intatti. Coincidenza degli insiemi di esperti: 755/768 → 768/768; al decode 35/48 → 48/48 anche nell'ordine. Scarto L2 relativo decode 3,366% → 0,1693%; non è parità numerica completa. Primo token scelto identico. [Rapporto e sorgenti](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902639775).

Con promozioni spente, pareggiata esattamente la maschera dei 24.576 esperti: 5.875 residenti HBM, 18.405.068.800 byte, 18.701 in RAM; stessi 3.852 hit prefill / 202 decode sulla fixture e 768/768 insiemi top-10. Allocatore e staging rimangono diversi. [Controllo HBM](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903040978).

### AB-OFF-01 e AB-ON-02: risposte libere, confronto diagnostico

| Configurazione | HBM esperti principali | HIP tok/s visibili | Vulkan tok/s visibili | Esito |
|---|---:|---:|---:|---|
| MTP OFF, stessa maschera, n-grammi attivi | 5.875 | 6,49 | 6,75 | Verbale non fedele su entrambi |
| MTP ON originale Q8_0, stessa maschera e vocabolario intero | 4.864 | 7,17 | 6,23 | Verbale non fedele su entrambi |

Un turno per backend/condizione, non una suite qualificata. MTP OFF: TTFT HIP 34,32 / Vulkan 20,62 s, decode complessivo 7,24 / 7,22 tok/s. Entrambi aggiungono nuova sede, Vulkan anche voto unanime. Il controllo MTP ON usa una residenza diversa da OFF, quindi le due righe non isolano l'effetto MTP. Il dato HIP 6,87 con candidati MTP (TTFT 34,73 s, decode 6,51) non è direttamente comparabile con Vulkan a vocabolario intero. Le configurazioni sono scartate per servizio, conservate per diagnosi. [MTP OFF](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903197387) · [HIP MTP candidati](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903686819) · [Vulkan MTP](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903811503) · [AB-ON-02 e decisione](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903927905).

### HIP-MTP-LOC-01 / ROWS-01 / E2E-01: sblocco MTP Q8_0

Primo tentativo con testa originale in HBM (512 esperti, 2,49 GiB) interrotto per fallback CPU dopo un token di ragionamento. Il primo rifiuto della catena era `cc_matmul_rows`: backend GGUF float esatto non supportava la proiezione indicizzata dei candidati. Esteso il kernel di proiezione completa agli ID richiesti, preservando somme e pesi. Fixture 79×2.560: 9/9 punteggi validi bit-identici alla proiezione completa, ID fuori intervallo a meno infinito, errore max 0,000012334 rispetto a CPU FP64. Modello completo: 547 righe MTP su MI50, 175/248 proposte accettate, turno concluso; testo uguale a HIP MTP OFF con lo stesso errore di fedeltà. Nessun nuovo OOM o page-out. [Blocco](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903350376) · [Localizzazione](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903482169) · [Fixture](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903603494) · [E2E](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903686819).

### HIP-MTP-PROJ-02: matrice reale

Q8_0 originale 248.320 × 2.560 in HBM, input mixer reale a posizione 15, sei coppie alternate dopo warmup. 64.001 candidati: 0,968 ms mediani (0,960–0,973) vs 3,556 ms (3,547–3,590) per vocabolario intero, tutti i punteggi selezionati bit-identici alle posizioni corrispondenti. Risparmio 2,588 ms per proiezione, circa 72,8%; **non** è un incremento end-to-end di token/s. [Fixture e comandi](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904113494).

### VK-COMB-Q8-01: precisione combinata, variante non adottata

Lo shader Q8 a maggiore precisione combinato con ricetta Vulkan ha misurato 11,84 tok/s visibili sul verbale, ancora con voto unanime inventato. Il riferimento storico aveva cache iniziale diversa: non attribuire il calo alla sola patch. Il riferimento di servizio rimane 7.671 posti, MTP Q8_0, KV FP16 in RAM, contesto 262.144, M40 OFF, mediana 15,40 / minimo 13,17 / aggregata 14,91 su cinque prompt e smoke 14,47 corretto. [Decisione Vulkan](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904280286).

### Riproducibilità e prossimo obiettivo

- REPRO-C01: 154 voci verificate su nuovo clone; 65 patch applicate in ordine su 33 varianti; alberi C confrontati con checkpoint. [Primo lotto](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902492129).
- REPRO-C02: build pulite Vulkan e HIP diagnostico con impronte identiche sul banco (GCC 13.3 per backend Vulkan, resto GCC 14.2, data UTC di firma nel link HIP). [Secondo lotto](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902799128).
- 325 artefatti verificati da checkout pulito al checkpoint 07:37; manuale operativo e manifest collegati. Non ancora bootstrap esterno da macchina vuota, replica indipendente o riavvio fisico. [Bundle](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/colibri/repro-v0.1) · [Manuale](MANUALE-OPERATIVO.md).
- Obiettivo aspirazionale 20 token nativi/s durante il testo visibile. Tappe: (HIP-1) profiling percorso critico, (HIP-2) recupero capacità e ottimizzazioni compatibili con fixture, (HIP-3) prova E2E a pari precisione e qualità, (HIP-4) combinazione e confronto. Rapporto autonomo per step. Nessun cambio driver, nessun downgrade di precisione, nessun impiego concorrente della MI50. [Mandato approvato](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905132038). Non confondere le misure diagnostiche con il profilo di velocità o con il traguardo futuro.
