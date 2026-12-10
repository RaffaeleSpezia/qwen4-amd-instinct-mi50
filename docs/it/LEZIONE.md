# Lezione — «Il modello parla friulano»: come si trova, si verifica e si corregge un errore di calcolo in un'intelligenza artificiale

*Una lezione di informatica applicata all'AI, costruita su un caso vero
(dicembre 2026) e sulle risposte reali del modello.*

🇬🇧 *English: [../en/LESSON.md](../en/LESSON.md)* · Indice del diario tecnico:
[INDICE.md](INDICE.md) · La suite che ne è nata:
[scripts/validation](../../scripts/validation/LEGGIMI.md)

---

## Cosa si impara

- Perché un **errore aritmetico** dentro una scheda grafica può presentarsi
  come un **errore di lingua**.
- Come si passa da un sintomo vago ("il modello parla strano") a una
  moltiplicazione precisa sbagliata del 68 %.
- Che cosa sono un **controesempio**, un **arbitro indipendente**, una
  **traccia a token fissi**, un **banco di prova tarato**, e perché servono.
- Perché un problema si verifica **su due piani**, numerico e del senso, e
  perché nessuno dei due basta da solo.

Non servono prerequisiti di matematica oltre alle percentuali. I concetti
tecnici sono spiegati nei riquadri.

---

## 1. I pochi concetti che servono

> **Un modello linguistico è una catena di moltiplicazioni.**
> Ogni parola diventa una lista di numeri. Il modello la fa passare per decine
> di *strati*, e in ogni strato moltiplica quei numeri per grandi tabelle di
> *pesi* (matrici). Alla fine ottiene un punteggio per ogni parola possibile e
> sceglie la prossima. Capire una frase, per la macchina, vuol dire fare
> miliardi di moltiplicazioni giuste.

> **Quantizzazione.** I pesi originali sono numeri con molte cifre. Per farli
> stare in una scheda da 32 GB si comprimono in pochi bit: `IQ4_XS` usa circa
> 4 bit per peso, `Q5_K` circa 5. È come arrotondare: si perde un po' di
> precisione, in modo controllato.

> **Backend e driver.** Lo stesso programma (llama.cpp) può fare i calcoli sul
> processore (**CPU**), sulla scheda AMD tramite **ROCm**, o tramite
> **Vulkan**, che è un linguaggio comune a tutte le schede grafiche. Sotto
> Vulkan c'è il **driver** (qui *Mesa RADV*), che traduce le istruzioni nel
> codice macchina della scheda. Ogni livello della pila può sbagliare.

> **Esperti e router (MoE).** Qwen4-35B-A3B non usa tutti i suoi pesi per ogni
> parola. Ha 256 «esperti», piccole reti, e per ogni parola un **router** ne
> sceglie 8. Se l'informazione che arriva al router è sporca, sceglie esperti
> diversi, e l'errore si allarga.

> **Prodotto scalare intero (int-dot).** È una scorciatoia: invece di
> moltiplicare numeri con la virgola, la scheda moltiplica numeri interi
> piccoli, molto più in fretta, e poi riscala il risultato. Se la scorciatoia
> è scritta o tradotta male, il risultato è sbagliato **in silenzio**.

---

## 2. Il sintomo: una domanda banale, una risposta in friulano

Il 7 dicembre al modello, appena messo in produzione, viene fatta questa
domanda:

> *Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi **e ne
> riacquista 35**. Calcola la giacenza finale, mostra i passaggi e verifica
> con un secondo calcolo.*

La risposta giusta è **278**: 17 × 23 = 391, meno 148 = 243, più 35 = 278.
Il «ne» è un **pronome partitivo**: *ne riacquista 35* significa *ricompra
35 di quei pezzi*.

Il modello risponde così (testo originale):

> **Giacenza finale: 243 pezzi**
> Passaçs:
> 1. **Magnazîn al ricev**: 17 casse × 23 pezzi = **391** pezzi
> 2. **Al ven**: **148** pezzi → 391 − 148 = **243**
> 3. "Ne riacquista 35" → **0 stâts dentri** → giacenza e reste **243**

Due difetti, che vanno **tenuti separati**:

1. **la lingua**: «Magnazîn», «al ven», «stâts dentri» non sono italiano;
2. **il senso**: il modello ha deciso che «ne riacquista 35» vale **zero** e
   ha chiuso a **243**. Ogni conto che fa è esatto: è sbagliata la
   **comprensione**.

Il campo nascosto del ragionamento, dove il modello «pensa» in inglese prima
di rispondere, spiega il collegamento:

> *"The user is writing in what appears to be **Friulian**…"*
> *"**«ne» is negation in Friulian («not»)**. Hmm."*

Il modello **non riconosce l'italiano**, lo scambia per friulano, legge «ne»
come la negazione friulana e quindi capisce «*non* ricompra 35». E siccome
crede che l'utente scriva in friulano, risponde in friulano.

> **Lezione 1 — Un sintomo linguistico non è una causa linguistica.** Il
> difetto si presenta come «il modello non capisce l'italiano». La tentazione
> è correggerlo a parole, nel prompt. Vedremo che era una moltiplicazione.

> **Lezione 2 — Il controesempio si conserva, non si riprova.** Davanti al
> primo errore si smette di rifare la domanda sperando in una risposta
> migliore. Si salvano richiesta, risposta, ragionamento e tempi. Una risposta
> sbagliata basta a dimostrare che il sistema *può* sbagliare; una risposta
> giusta dimostra solo che quella volta è andata bene.

---

## 3. Escludere le cause facili, una alla volta

Prima di sospettare il driver di una scheda grafica bisogna eliminare le
spiegazioni più probabili. Ogni prova toglie un sospettato (Passo 9):

| Sospettato | Prova | Esito |
|---|---|---|
| file corrotto | impronte SHA-256 dei pesi | identiche all'originale → **escluso** |
| tokenizzatore, modello di chat, trasporto | confronto degli ID e dei 412 caratteri visibili | identici → **escluso** |
| **i pesi stessi** | **stesso file, stessa scheda, ma con ROCm** | **«Pezzi riacquistati», 278, italiano corretto** → **escluso** |
| il prompt | quattro istruzioni di lingua diverse | migliorano a tratti, non risolvono → *ridotto*, non eliminato |
| la temperatura | temperatura zero | **peggiora**: il modello oscilla fra 243 e 278 *nella stessa risposta* e va in loop (20 ripetizioni di un blocco di 460 pezzi) |
| il microbatch | cambia solo `--ubatch-size` da 32 a 1 | la cifra passa da 278 a **243** → **indizio** |

Le ultime due righe sono le più istruttive.

- **Il microbatch** è quante parole la scheda elabora insieme. Matematicamente
  non dovrebbe cambiare niente. Se cambia la risposta, c'è un calcolo che
  dipende da **come** i numeri vengono raggruppati. Questo non è più un
  problema di lingua: è aritmetica.
- **La temperatura zero** non è «più sicura». Fa scegliere sempre la parola
  con il punteggio più alto: se il punteggio è sbagliato, l'errore si ripete
  identico, ogni volta. È un amplificatore.

Restano due fatti: **lo stesso file risponde bene su ROCm e male su Vulkan**,
e su Vulkan **la risposta dipende dal raggruppamento dei calcoli**. Tutti e
due puntano nella stessa direzione: un errore di calcolo nel percorso Vulkan.

> **Lezione 3 — Si cambia una cosa sola alla volta.** Il confronto fra
> microbatch 32 e 1 è prezioso perché **tutto il resto** (programma,
> ambiente, richiesta) era identico. Se avessimo cambiato due cose, non
> sapremmo quale delle due conta.

---

## 4. Passare ai numeri: la verifica in senso numerico

### Perché non si confrontano le risposte

Due risposte generate si separano dopo tre parole: ogni parola scelta cambia
tutte le successive. Confrontarle non dice dove nasce la differenza. Bisogna
confrontare **lo stesso calcolo sugli stessi dati**.

### La traccia a token fissi

Si costruisce un registratore (Passo 10) che:
- dà **gli stessi identificativi di parola** a CPU, ROCm e Vulkan;
- avanza **una parola alla volta**, azzerando lo stato a ogni testo;
- registra, per ogni posizione e per ognuno dei 40 strati, gli esperti
  scelti, i tensori intermedi e i punteggi finali.

Prima di fidarsi del registratore lo si controlla: su ogni backend, le
stesse 16 parole iniziali producono punteggi **identici bit per bit**.
Il registratore è deterministico.

### L'arbitro indipendente

Confrontare Vulkan con ROCm dice solo che sono diversi, non chi sbaglia.
Serve un **arbitro**: si ricalcola il blocco di esperti del primo strato **in
doppia precisione (FP64)**, direttamente dai pesi del file, con un programma
separato. La misura è l'**errore relativo**:

> errore % = 100 × ‖risultato − riferimento‖ / ‖riferimento‖

Un dettaglio di metodo decisivo: ogni backend viene confrontato con
l'arbitro **calcolato sul suo stesso input**. Così un errore accumulato
*prima* del blocco non sporca la misura *dentro* il blocco. Si misura una
cosa alla volta.

### Che cosa dicono i numeri

**Il router è innocente.** In 1.920 decisioni in italiano e 1.800 in inglese,
su tutti e tre i backend, il router sceglie sempre gli 8 esperti giusti per
l'input che riceve. La sua matrice ha un errore di 4 × 10⁻⁸: i suoi pesi sono
in FP32, non compressi, e non passano dalla scorciatoia.

**Dove esplode.** Lungo il primo strato, confrontando con il processore:

| Punto del calcolo | CPU ↔ ROCm | CPU ↔ Vulkan |
|---|---:|---:|
| ingresso | 0 % | 0 % |
| uscita dell'attenzione | 0,014 % | 1,57 % |
| ingresso del router | 0,088 % | 1,62 % |
| **uscita del blocco di esperti** | **0,97 %** | **42,29 %** |

Fino al router tutto è quasi uguale, poi l'uscita degli esperti salta al
42 %. Il guasto è **dentro** il blocco di esperti.

**L'operazione isolata.** Si chiama da sola, fuori dal modello, l'operazione
`MUL_MAT_ID` (la moltiplicazione degli esperti), con **gli stessi byte** di
ingresso presi dalla parola «ne». Nella prova su Vulkan cambia **un'unica
opzione**: la scorciatoia intera accesa o spenta.

| Proiezione | Pesi | ROCm | **Vulkan** | Vulkan, scorciatoia spenta |
|---|---|---:|---:|---:|
| `gate` | IQ4_XS | 0,544 % | **67,72 %** | 0,0000114 % |
| `up` | IQ4_XS | 0,605 % | **71,67 %** | 0,0000126 % |
| `down` | Q5_K | 0,946 % | 0,0000205 % | 0,0000205 % |

E il rapporto fra la grandezza del risultato e quella giusta:

| | `gate` | `up` | `down` |
|---|---:|---:|---:|
| Vulkan | **0,497** | **0,487** | 1,000 |

**Il risultato ha circa metà della grandezza che dovrebbe avere.** Non è
rumore: è una perdita sistematica di metà ampiezza, solo per i pesi IQ4_XS e
solo sul percorso a prodotto intero.

> **Lezione 4 — Restringere fino a che l'errore non ha più dove
> nascondersi.** Dal modello intero si passa a uno strato, poi a un blocco,
> poi a una singola operazione con gli stessi byte. Per misurare `down` senza
> l'eco degli errori di `gate` e `up`, il suo ingresso è stato **ricostruito
> in FP64 e arrotondato una volta sola**. Senza questa precauzione anche
> `down` sarebbe sembrato rotto, e avremmo cercato tre bug invece di uno.

---

## 5. Dalla moltiplicazione alla lingua: la catena completa

1. Le proiezioni `gate` e `up` in IQ4_XS perdono circa metà della grandezza.
2. L'uscita del blocco di esperti del primo strato sbaglia del 58 % sulla
   parola «ne».
3. Dal secondo strato il router riceve numeri sporchi e sceglie esperti
   diversi. In alcuni strati ROCm e Vulkan non hanno **nessun** esperto in
   comune.
4. La distribuzione della parola successiva diverge: la distanza KL
   simmetrica, una misura di quanto due distribuzioni di probabilità sono
   diverse, vale **1,7** contro **0,06** fra CPU e ROCm.
5. Il modello **non riconosce più l'italiano** e lo classifica come friulano.
6. Legge il partitivo «ne» come una **negazione**.
7. Risponde **243 invece di 278**, in friulano.

Un errore in una moltiplicazione diventa, sette passaggi dopo, un errore di
comprensione della lingua.

> **Perché proprio l'italiano?** L'errore c'era anche in inglese: sulla
> parola «back» di «buys back» l'uscita sbagliava del 40 %. Ma il modello è
> più forte in inglese. Con i numeri leggermente sporchi, in inglese regge,
> mentre in italiano scivola verso le lingue vicine: friulano, occitano,
> dialetti. **L'italiano è un rivelatore più sensibile.** Per chi lavora con
> modelli in italiano è un vantaggio: ci accorgiamo prima dei guasti.

---

## 6. La correzione e la sua verifica

La correzione è una variabile d'ambiente,
`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`, cioè la scorciatoia spenta,
applicata **solo** al modello colpito (Passo 11).

Come si verifica:
- **Contro il caso già fallito**, non contro uno nuovo e comodo: la
  richiesta è **identica byte per byte**, con lo stesso seme, e cambia solo
  quella variabile. Risultato: **278**, «Pezzi riacquistati (rientro in
  magazzino)», italiano leggibile. Per sbagliare il modello rotto aveva
  generato 2.820 token; quello corretto ne usa 976 per rispondere giusto.
- **Sul processo che risponde davvero.** Non basta che il catalogo dica la
  cosa giusta: si legge da `/proc` l'ambiente del programma in esecuzione e
  si controlla che la variabile ci sia.
- **Scrivendo cosa *non* ha corretto.** Restavano errori di forma
  («dalla fine al inizio») e una spiegazione sbagliata («addizione e
  sottrazione sono commutative»). Il difetto di comprensione era corretto;
  l'italiano perfetto no. Dichiararlo evita di cantare vittoria troppo
  presto.

---

## 7. Il colpevole vero: il driver, e il banco di prova

La variabile aggirava il problema, ma **di chi era la colpa**: di llama.cpp,
del file, della scheda?

Il problema è stato segnalato al progetto llama.cpp (issue #34142). Un altro
utente l'ha riprodotto su una Radeon Pro VII, che ha lo stesso chip. Il
manutentore di Vulkan, invece, con la stessa scheda e un driver molto più
recente (Mesa 27.0-dev), **non lo riproduceva**. Due ipotesi: il nostro file
specifico, o un bug del driver già corretto.

Per decidere senza toccare la produzione è stato costruito **Collaudo**, un
banco di prova in Docker che:
- **ricostruisce dai sorgenti la stessa build di produzione**;
- cambia **soltanto il driver Mesa**;
- usa la stessa scheda e lo stesso kernel.

**Prima di usare il banco, lo si tara.** La variante con il driver di
produzione (24.2.8) doveva riprodurre il bug **alla lettera**. Lo fa. Con la
scorciatoia accesa, sull'host il magazzino tornava «278» ma in dialetto:

> *«Al invece di separare le **operaziuni**, calcolauni in **manera** netta dei
> moviménti… Pezzi netti **usciuti** dal magazzino… (**corrispònduni** a circa
> 12,09 casse)»*

e nel container la variante `controllo` produce le stesse forme («usciuti»,
«corrispònduni», «doi calcoli»). Solo allora i risultati delle altre varianti hanno valore.

| Driver Mesa | Modello SC117, scorciatoia accesa | Modello Unsloth originale, scorciatoia accesa |
|---|---|---|
| **24.2.8** (produzione) | cifra giusta, **italiano in dialetto** | **rotto**: ripete *"The user's request is a complex task involving a specific calculation…"* e, alla domanda inglese, **ripete la domanda** invece di rispondere |
| 25.2.8 | ✅ 278, italiano pulito | ✅ |
| 26.3.1 | ✅ | ✅ |
| 26.3.2 (dai sorgenti ufficiali) | ✅, anche con la configurazione completa di produzione (1M di contesto, prompt da 29.000 token) | ✅ |

Conclusioni:
- **Non è il file.** L'originale di Unsloth si rompe ancora di più.
- **Non è llama.cpp.** Gli stessi sorgenti sono corretti con il driver nuovo.
- **È il driver Mesa 24.2.8**, corretto dalla 25.2.8 in poi. Il manutentore
  aveva ragione.

Il controllo **in inglese** ha confermato anche il Passo 10: con il driver
rotto il modello di Unsloth falliva anche la domanda inglese. Il guasto è
nei numeri, non nella lingua.

> **Lezione 5 — Il bug può stare nello strato più basso della pila.** Tra la
> domanda e la risposta ci sono il modello, il programma, il backend, il
> driver e la scheda. Il difetto stava nel driver, cioè il più lontano dal
> sintomo. Per trovarlo è servito un banco dove cambiare **un solo strato
> alla volta**, dopo averlo tarato sul caso noto.

> **Lezione 6 — Un banco di prova va tarato come uno strumento di misura.**
> Se la variante uguale alla produzione non avesse riprodotto il bug, i
> risultati «verdi» delle altre varianti non avrebbero dimostrato niente.

---

## 8. Due piani di verifica, e perché servono tutti e due

| | Piano **numerico** | Piano del **senso** |
|---|---|---|
| Domanda | i calcoli sono giusti? | le risposte hanno ancora significato? |
| Strumenti | arbitro FP64, operazione isolata, `test-backend-ops` | domande con una sola risposta verificabile, lingua, ago nel pagliaio, loop |
| Trova | la **causa** | il **danno** |
| Punto debole | non dice quanto l'errore pesa sulle risposte | il modello può sbagliare dentro e stampare la cifra giusta (278 in dialetto) |

Il caso SC117 con la scorciatoia accesa lo mostra bene: la cifra è giusta, la
lingua è rotta, i numeri interni sbagliano del 70 %. Una verifica solo
numerica non avrebbe detto quanto il danno era grave. Una verifica solo sulle
cifre avrebbe detto «tutto bene».

---

## 9. Il metodo, in otto regole

1. **Si conserva il controesempio** e si smette di riprovare.
2. **Si separa la comprensione dalla lingua.** Due difetti si contano come
   due.
3. **Si escludono le cause facili una alla volta**, cambiando una sola cosa
   per prova.
4. **Si confronta lo stesso calcolo sugli stessi byte**, non due risposte
   generate.
5. **Si usa un arbitro indipendente** (FP64), non un secondo imputato.
6. **Si verifica la correzione contro il caso già fallito**, e sul processo
   che risponde davvero.
7. **Si tara ogni strumento**: il registratore, il banco di prova, i
   rilevatori. Un test che non può fallire non è un test.
8. **Si dichiarano i limiti** accanto ai numeri.

Queste regole sono diventate codice nella
[suite di validazione](../../scripts/validation/LEGGIMI.md). Lancia le domande
con il «ne» partitivo e il loro controllo in inglese, cerca dialetto, loop ed
eco della domanda, e può aggiungere il confronto numerico con
`test-backend-ops`. Prima di tutto si tara su queste stesse risposte vere:
deve riconoscere come rotte la risposta friulana del 7 dicembre e le risposte
del driver 24.2.8, e come sane tutte le altre.

**Come è andata la taratura (10 dicembre).**
- **Livello numerico.** `test-backend-ops` trova 111 errori nei formati IQ4
  con il driver 24.2.8 e nessuno con il 26.3.2.
- **Livello del senso, dal vivo.** Con il driver rotto il verdetto è rosso.
  Con una domanda **nuova**, *«Ho 40 mele. Ne mangio 5, ne regalo 12… e poi
  ne compro altre 9»*, il modello risponde **14 invece di 32** e spiega:
  *«"Ne" pareci esser "minus" (töj) in li calcol»*. È lo stesso errore,
  riprodotto su una frase che non aveva mai visto. Con il driver nuovo il
  verdetto è verde.
- **In produzione la prima prova è uscita rossa, ma sbagliava la suite.** La
  risposta era un corretto 278, seguito da una nota con l'ipotesi
  alternativa «243 − 35 = 208», e la regola "risposta sbagliata nota"
  scattava su quel 243. La regola è stata corretta e la risposta è entrata
  nella taratura come caso che deve passare. Seconda prova: verde, 7 su 7.

Anche gli strumenti di verifica sbagliano. Per questo si tarano e si
ricontrollano, esattamente come il modello.

---

## 10. Domande per verificare di aver capito

1. Perché cambiare il microbatch, che matematicamente non dovrebbe cambiare
   niente, è stato un indizio decisivo?
2. Perché confrontare Vulkan con ROCm non bastava, e a cosa è servito il
   ricalcolo in FP64?
3. Il router sceglieva esperti diversi su Vulkan. Perché il router era
   comunque innocente?
4. Perché per misurare `down` il suo ingresso è stato ricostruito in FP64 e
   arrotondato una volta sola?
5. Perché la variante del banco con il driver di produzione *doveva* fallire?
6. Il modello SC117 con il driver rotto dava 278. Perché non bastava a dire
   che funzionava?

<details>
<summary>Risposte</summary>

1. Perché rivela una dipendenza dal **modo** in cui i calcoli sono
   raggruppati: un sintomo aritmetico, non linguistico.
2. Due backend in disaccordo dicono solo che sono diversi. L'arbitro FP64,
   calcolato indipendentemente dai pesi, dice **quale** sbaglia e di quanto.
3. Perché con il suo input sceglieva sempre gli 8 esperti corretti (0
   violazioni su 3.720 decisioni). Sceglieva esperti diversi perché **riceveva
   un input sporco** dagli strati prima.
4. Per separare l'errore proprio di `down` dall'errore ereditato da `gate` e
   `up`. Così si è visto che `down` era sano.
5. Per tarare il banco: se non riproduce il guasto noto, i suoi risultati
   verdi non provano niente.
6. Perché la lingua era rotta e i numeri interni sbagliavano: la cifra giusta
   era una coincidenza fortunata, non una prova di correttezza. Per questo
   servono entrambi i piani di verifica.

</details>

---

*Fonti: Passi 8–12 e 18 di questo repository, con le prove in `evidence/`;
issue [ggml-org/llama.cpp#34142](https://github.com/ggml-org/llama.cpp/issues/34142).*
