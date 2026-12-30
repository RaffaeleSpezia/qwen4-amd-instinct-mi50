# R1 · Quanto conviene conservare della trasformazione DeltaNet?

[Indice](README.md) · [Prove F01–F10](03-fusione.md) · 30 dicembre 2026 · Revisione tecnica 0.2, in discussione. Solo analisi. Nessun test eseguito.

**Decisione proposta.** Conservare il riferimento denso FP32. Prima di calcolare una decomposizione costosa, valutare se l'influenza dello stato entrante è già trascurabile. Per code corte provare le chiavi condivise in ordine, poi la correzione rispetto all'identità scalata. Per segmenti lunghi scegliere dai dati fra formato denso, precisione ridotta e compressione con errore misurato. L'obiettivo è ridurre il costo dell'intera richiesta corretta, inclusa la preparazione ammortizzata.

## 1 · Che cosa rappresentano T e U

Per una testa, k e v sono colonne, S ha forma dK × dV. Si fissano gli ingressi **dopo** convoluzione e normalizzazione, inclusi i coefficienti α e β. Il percorso di riferimento prima applica il decadimento, poi calcola l'errore di predizione e lo scrive nello stato.

    D = α S
    eᵀ = β (vᵀ − kᵀ D)
    S' = D + k eᵀ = α (I − β k kᵀ) S + β k vᵀ
    yᵀ = qᵀ S'

La parentesi è importante. Anche il termine sottratto contiene α. La query q legge lo stato aggiornato. L'uscita attraversa ulteriori operazioni, quindi il solo stato finale non contiene le uscite di tutti i token.

Verifica statica di Colibrì 250de8c su [CPU](https://github.com/JustVugg/colibri/blob/250de8c/c/qwen38_core.h#L4248-L4315), [Vulkan singolo](https://github.com/JustVugg/colibri/blob/250de8c/c/shaders/chain_dnrec.comp#L65-L107) e [Vulkan per blocchi](https://github.com/JustVugg/colibri/blob/250de8c/c/shaders/chain_dnrec_rows.comp#L65-L109). Le formule corrispondono. La riduzione parallela e l'arrotondamento differiscono. Controllare i flag per A diretto o −exp(A_log) e teste tiled h mod 16 o raggruppate floor(h/3). R2 dovrà riconfermarli sul binario finale e sugli shader caricati.

Se Aᵢ = αᵢ(I − βᵢ kᵢ kᵢᵀ) e Bᵢ = βᵢ kᵢ vᵢᵀ, per una sequenza di n token

    T = Aₙ … A₁
    U = Bₙ + Aₙ Bₙ₋₁ + … + Aₙ … A₂ B₁
    S_out = T S_in + U

Segmento vuoto (I,0). Prima X poi Y dà (T_Y T_X, T_Y U_X + U_Y). Componendo Z si ottengono T_Z T_Y T_X e T_Z T_Y U_X + T_Z U_Y + U_Z in entrambe le parentesizzazioni. L'ordine resta vincolante. Il confronto numerico deve includere anche l'effetto delle parentesi.

### Due verifiche a mano per il futuro riferimento

- F01 scalare. X(s)=0,5s+2 e Y(s)=0,25s+1. Da 8 si passa a 6 e poi 2,5. In ordine inverso a 3 e poi 3,5. La somma dei soli U darebbe 3 in entrambi i casi.
- F01 rettangolare. Stato 2×3 con righe (2,0,2) e (0,4,0). X con α=1, β=1/2, k=(1,0)ᵀ, v=(2,4,6)ᵀ dà righe (2,2,4) e (0,4,0). Y con α=1/2, β=1/2, k=(0,1)ᵀ, v=(4,2,0)ᵀ dà infine (1,1,2) e (2,2,0). Controllo composto T_Y T_X = diag(1/4,1/4), U_XY con righe (1/2,1,3/2) e (2,1,0). Invertendo l'ordine si ottengono (3/2,2,7/2) e (2,2,0). Valori scelti esatti per l'algebra, non una previsione dei gate reali.
- Aggiungere in F01 un caso con chiavi non ortogonali. Per k_X=(1,0)ᵀ e k_Y=(3/5,4/5)ᵀ, α=1 e β=1/2, il prodotto YX ha elementi fuori diagonale −6/25 e −3/25 rispettivamente. Invertendo l'ordine si scambiano. Le singole matrici sono simmetriche, il prodotto in generale no. Non salvarne solo il triangolo superiore.

### Tre modi di inizializzare

1. **Zero.** U è la risposta alla sequenza fissata partendo da zero. La storia della convoluzione va specificata separatamente.
2. **Prefisso comune P.** Se la compilazione parte da S_P e produce S_ref, si può usare S_ref + T(S_in − S_P) a coefficienti fissati. Quando il prefisso è identico è preferibile il checkpoint esatto già disponibile. Per un prefisso diverso, il cambio degli ingressi agli strati resta una fonte di errore. Contare i byte di S_P una volta se condiviso.
3. **Coda dopo w token.** La coppia riguarda solo [w,n). U_coda è calcolato con stato ricorrente azzerato all'inizio della coda e con coefficienti della compilazione specificata. Il suo stato convoluzionale e gli ingressi agli strati possono dipendere dal bordo. Lo stato finale dell'intero segmento isolato non è U_coda. Se T_coda è noto, U_coda = S_fine_ref − T_coda S_w_ref per la stessa traiettoria, con rischio di cancellazione. Confrontare con accumulo diretto. Nessuna inversione.

## 2 · Prima riduzione di costo: evitare T dove il contributo è limitato

Per k diverso da zero, I − βkkᵀ ha autovalori 1 nelle direzioni ortogonali a k e 1 − β‖k‖² nella direzione k. Con k nullo è I. Con chiavi normalizzate e β da sigmoide il fattore ha norma spettrale al massimo 1 in aritmetica reale. Verificare sui valori effettivi che β‖k‖² appartenga a [0,2], α sia finito e in [0,1]. Per dati fuori ipotesi sospendere la scorciatoia.

    γ = ∏ αᵢ
    ‖T‖₂ ≤ γ
    ‖S_out − U‖F ≤ γ ‖S_in‖F

Per una base comune usare la norma di S_in − S_P. Accumulare log γ come somma dei log, preferibilmente dai log-gate stabili prima dell'esponenziale, controllando la corrispondenza con i coefficienti effettivi del kernel. Distinguere zero esatto e underflow. Per un limite conservativo in macchina serve anche un margine per arrotondamenti. Non qualificare una stima FP32 come certificato rigoroso.

**Esempio ipotetico.** Con γ=10⁻⁷ e norma 80 il contributo è al massimo 8×10⁻⁶ in norma assoluta. Una soglia locale di 10⁻⁵ lo ammetterebbe. Con norma 800 il limite diventa 8×10⁻⁵ e non basta. Un limite alto non dimostra che l'errore sia alto.

Due usi da separare nel registro.

- **Saltare il prodotto in lettura.** Se la norma entrante è già nota a basso costo, decidere prima di caricare T. Se T è nello stesso file letto e verificato interamente, si risparmia il prodotto ma forse nessun byte su disco. Preferire indice piccolo con log γ, offset, tipo e integrità per blocco. Contare anche il costo di misurare la norma.
- **Non costruire o non conservare T.** In costruzione la norma dei futuri ingressi è ignota. Richiedere un limite dichiarato M e verificare a ogni uso ‖S_in‖F≤M. In caso contrario ricalcolare dalle fonti o usare un oggetto denso verificato. Se γ parziale è già sufficientemente piccolo per M e i successivi fattori sono contrattivi si può smettere di aggiornare T, continuando U. Il vantaggio dipende dal token di attraversamento. La decisione a fine segmento risparmia spazio ma nessun calcolo già svolto.

Per H=1.728 teste complessive, un solo log γ FP32 per testa occupa 6,75 KiB. Ogni T densa omessa evita 64 KiB e circa 4,19 MFLOP in applicazione. Se il 50% fosse omissibile si risparmierebbero 54 MiB e 3,62 GFLOP per segmento. È un esempio di sensibilità, la frazione reale è ignota. Conservare U salvo decisione separata.

### Budget di errore per più segmenti

Con S_j esatto a coefficienti fissati e Ŝ_j approssimato, aggiungendo e sottraendo T_j Ŝ_{j−1} si ottiene

    E_j ≤ γ_j E_{j−1} + δT_j ‖Ŝ_{j−1}‖F + δU_j + ρ_j

E è l'errore di stato in norma di Frobenius, δT limita l'errore di operatore in norma spettrale, δU l'errore di scrittura in norma di Frobenius, ρ l'errore aritmetico locale. Per omissione δT≤γ. Per troncamento SVD ideale δT=σ_{r+1}. Per più teste disgiunte aggregare gli errori in quadratura. Non concedere a ogni testa l'intero budget dello strato. Se il budget complessivo è ε e le teste sono equivalenti, una ripartizione semplice è ε/√H per il gruppo di H teste considerate insieme.

Questo limite non include la variazione di k, v, α, β dovuta a un altro prefisso, le uscite intermedie, QSA o le decisioni MoE. Il confronto con AB integrale resta obbligatorio per la qualità. Registrare separatamente errore di composizione con coefficienti identici e differenza da AB con coefficienti rigenerati.

## 3 · Perché il rango basso di T non è la prima scelta

Sia Q una base ortonormale delle chiavi di una testa nel segmento, di dimensione d×r. Per ogni x ortogonale a tale spazio vale T x = γ x. Se r<d e γ>0, almeno d−r valori singolari sono γ, il massimo consentito dal limite precedente. Una T che agisce come γI in molte direzioni può essere pessima da approssimare con poche componenti. Con β‖k‖²<1 e α>0 a ogni passo è addirittura invertibile in aritmetica esatta. Non confondere rango algebrico e rango numerico.

**Oggetto alternativo.** Le modifiche rispetto all'identità scalata sono confinate allo spazio delle chiavi. Ponendo zᵢ=Qᵀkᵢ,

    P = (Iᵣ − βₙ zₙ zₙᵀ) … (Iᵣ − β₁ z₁ z₁ᵀ)
    C = P − Iᵣ
    T = γ (I + Q C Qᵀ)
    T S = γ [S + Q (C (Qᵀ S))]

La formula è esatta sugli ingressi fissati se la base contiene tutte le chiavi. L'ordine interno resta essenziale. Evitare di calcolare T/γ quando γ è minuscolo. Costruire P direttamente. Una base troncata introduce errore. Misurare il residuo dell'operatore, perché la sola energia delle chiavi scartate non basta a quantificare il prodotto.

Nella geometria attesa le tre teste V che leggono la stessa sequenza K possono condividere Q, previa verifica della mappatura e dei valori effettivi. Conservare C e γ distinti per testa. La condivisione fallisce se i percorsi modificano le chiavi per testa. Nessuna condivisione automatica tra layer.

| Formato di T su 36 layer | MiB FP32¹ | Lavoro principale di applicazione rispetto alla densa |
|---|---:|---:|
| Densa 128×128 | 108 | 100% |
| Densa BF16 archiviata, accumulo FP32 | 54 | 100% più conversione |
| Due fattori rango 16 di T | 27 | 25%, se il residuo lo consente |
| Q condivisa e C, r=8 | 2,67 | 12,9% |
| Q condivisa e C, r=16 | 6,19 | 26,6% |
| Q condivisa e C, r=32 | 15,75 | 56,3% |
| Q condivisa e C, r=64 | 45 | 125%, sfavorevole per il calcolo |

¹ Esclusi scalari, indici, padding, copie, costruzione di Q e P e U. Ipotesi di rango uniforme a scopo di confronto. Spazio = 576 × (128r + 3r²) × 4 byte. Rapporto dei prodotti principali = (2dr+r²)/d², d=128. Il conteggio dei prodotti diminuisce per r≤53. Somme, scala, piccoli kernel e accessi possono annullare il vantaggio anche prima. Per r=128 usare T densa. Non è previsto che un intero manuale da 32K abbia rango 16.

**Correzione di scala.** A 32K, passare da T densa a Q/C di rango 16 ridurrebbe il totale indicativo da 1.260,22 a 1.158,41 MiB, circa l'8,1%. Il 94,3% di riduzione riguarda soltanto T. Persino eliminare T del tutto risparmierebbe circa l'8,6% del totale. Se domina l'I/O delle righe QSA, ottimizzare T da sola non risolverà la latenza.

## 4 · Alternativa per code brevi e costo di preparazione

Per applicare la sola T si possono archiviare le chiavi normalizzate condivise, i β per testa e log γ. Per ogni token in ordine si applica a X la correzione X ← X − β k (kᵀ X). Alla fine si moltiplica per γ e si aggiunge U. Questo spostamento degli scalari è lecito per la parte lineare in aritmetica reale. Non spostare i decadimenti attraverso gli addendi B quando si costruisce U. Per riprodurre l'ordine degli arrotondamenti usare la variante con α per token come controllo.

Con n token di coda, il formato essenziale occupa 4[n(576×128+1.728)+1.728] byte, pari a 294,75 KiB/token più 6,75 KiB. A n=8 circa 2,31 MiB, n=32 circa 9,22 MiB, n=128 circa 36,85 MiB. Resta sotto 108 MiB fino a 375 token. Ogni passo richiede circa 4d² operazioni principali per testa contro 2d³ per T densa. Il pareggio aritmetico si trova già intorno a 64 token, prima dell'eventuale costo di sequenzialità. Valutare il formato solo su code realmente brevi. Una giunzione di otto token davanti a un documento da 32K lascia quasi 32K token di coda.

**Costo nascosto della compilazione.** Aggiornando la parte normalizzata di T con prodotti di rango uno si spendono circa 4 × 128² × 1.728 = 113,25 MFLOP aggiuntivi per token, circa 3,71 TFLOP per 32.768 token, escluse scale e movimentazione. È il lavoro equivalente a circa 512 applicazioni dense, non il numero di richieste per ammortizzare il prefill del modello. Se U coincide con uno stato già prodotto, non ricalcolarlo. Se la coda richiede un secondo accumulatore, contabilizzarlo. Confrontare aggiornamento per token e implementazione a blocchi ispirata a [Gated Delta Networks](https://arxiv.org/abs/2412.06464). Un passaggio extra che estrae tutte le chiavi in RAM può costare più di un accumulo integrato nel kernel. Evitare di archiviare l'intera traccia dei coefficienti per segmenti lunghi.

**Pareggio economico.** Per ogni formato stimare costo aggiuntivo di preparazione e scrittura C, guadagno netto G per riuso contro la migliore alternativa valida, compresi lettura, correzione, verifica, eventuale replay e attesa causata ad altri. Se G≤0 scartare sul piano temporale. Se G>0 occorrono floor(C/G)+1 riusi validi per guadagnare tempo. Calcolare separatamente energia e byte di picco. Se l'ordine AB è frequente e stabile includere sempre il checkpoint esatto AB fra le alternative.

## 5 · Bordi e varianti senza moltiplicare lo storage

[HYPIC](https://arxiv.org/abs/2607.01299) distingue il riscaldamento della convoluzione causale e la ricostruzione delle interazioni al bordo. La [guida Nebula fissata](https://github.com/redai-studio/Nebula/blob/80d3b61ea7abb48252cc81b60bbd2953f1a86dce/docs/algorithms.md#hypic) indica per HYPIC otto token di default, correzione posizionale, stessa finestra alla compilazione e al riuso, almeno un token interno conservato e trattamento separato del segmento di sistema. Il percorso documentato per Qwen3.5 conserva chiavi relative e le riposiziona. Queste scelte non stabiliscono la correttezza per Qwen3.8 con QSA e PLE.

- Distinguere storia convoluzionale di tre righe per kernel 4, stato PLE, ampiezza della finestra di attenzione e confini dei gruppi QSA da quattro. Non sommare automaticamente 3+8. Definire esattamente quali token vengono processati una volta per strato. w=0 è un controllo diagnostico. Per il candidato NIDO, se n≤w o la storia necessaria non è ricostruibile, preferire prefill dell'intero segmento. Documentare la differenza dal limite applicato in Nebula.
- Chiave di una coppia con intervallo [w,n), hash degli ID, posizione e origine RoPE, inizializzazione, mappatura teste, flag, precisione, versione, semantica della convoluzione e modalità di correzione. Convalidare l'intervallo in lettura. Su miss evitare l'uso di una coppia costruita per un altro w.
- Otto finestre con otto coppie FP32 complete costerebbero 1.728 MiB a segmento anche condividendo le righe. Primo confronto con una sola variante residente alla volta. Conservare le metriche e selezionare un unico w per profilo quando possibile. Valutare altre varianti soltanto se è dimostrato il loro valore.
- Alternativa di ricerca per una stessa traccia di coefficienti. Salvare una sola coppia per [W,n) con W massimo. Per w<W riprodurre [w,W) da k, v, α e β fissati e applicare poi la coppia comune. A W=128, il tratto completo richiederebbe 128 × 4 × [576×128 + 1.728×(128+2)] = 145,69 MiB circa. Totale circa 361,69 MiB più metadati contro 1.728 MiB di sole coppie. Questa variante non rigenera le attivazioni variate per il prefisso. È valida per confronti a coefficienti congelati e rimane sperimentale sul modello. Se cambia la compilazione indipendente al variare di w, la condivisione non è ammessa.
- Per segmenti lunghi il collo di bottiglia può essere U oppure la cache di attenzione. [DASC](https://arxiv.org/abs/2608.30386) studia la conservazione selettiva di stati ricorrenti. [Plane](https://arxiv.org/abs/2612.02307) usa una base condivisa sul lato dei valori per lo stato. Sono piste per U, distinte dalla proposta Q/C sul lato delle chiavi per T. Valutare una sola approssimazione alla volta.

## 6 · Ordine di decisione per la futura sperimentazione

1. Confermare il riferimento denso. A coefficienti identici, confrontare ricorrenza originale, T/U esplicite e rango uno. Se manca accordo, interrompere le valutazioni di qualità.
2. Misurare distribuzioni di log γ, norma di ingresso, rango e lunghezza della coda prima di scegliere il formato. Per ogni testa conservare anche il costo di decidere. Per documenti lunghi iniziare dal limite di decadimento e dal confronto FP32/BF16.
3. Per code brevi confrontare fattori ordinati, Q/C e densa. Se r≥54 evitare Q/C come accelerazione aritmetica, salvo confronto specifico per risparmio di I/O. Per code lunghe evitare l'archivio esteso dei coefficienti. Evitare una SVD sistematica su 1.728 teste finché un campione non ne dimostra l'utilità.
4. Su ingressi reali registrare violazioni del budget, fallback, primo strato divergente, esperti, accuratezza multi-documento e latenza end-to-end. Nessuna combinazione di compressioni prima di aver isolato gli effetti. Non trasferire formati approssimati nel namespace esatto.
5. Proposta da discutere con Raffaele. Per il riferimento numerico, le procedure critiche e le risposte che dipendono da revisione o identificativo, mantenere percorso esatto e fonti verificabili. In laboratorio valutare la fusione prima su ricerca esplorativa, poi su collegamenti fra più fonti, includendo i casi critici come prove negative. Nessuna soglia locale autorizza da sola un impiego operativo.

**Questioni aperte per R2–R3.** Quali valori si possono osservare senza rallentare il kernel? Quanto costa la costruzione delle code reali? Quale budget di errore, memoria e tempo è accettabile per singola attività? La selezione per testa batte un formato uniforme dopo il costo di raggruppamento e l'eventuale divergenza dei thread? Mancano misure sul Supermicro. Questa revisione non autorizza raccolta dati o esecuzione.
