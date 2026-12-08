# Passo 8 — Qwen4 in produzione, e la comparsa del problema in italiano

Il 6 dicembre, dopo il passo 7, il catalogo è stato cambiato: Qwen4 diventa il
modello predefinito della MI50 per OpenCode, con il runtime
`mi50-vulkan-mapped-kv`. Il 7 dicembre mattina Lele ha posto una domanda normale,
in italiano, e il modello **ha straparlato e ha cambiato il significato della
frase**.

## La domanda

> Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35.
> Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo.

La risposta attesa è **278**: 17 × 23 = 391 pezzi, meno 148 venduti = 243, più 35
riacquistati = 278. Il «ne» è un pronome partitivo: *ne riacquista 35* significa
*riacquista 35 di quei pezzi*.

## Che cosa è arrivato: la risposta della CLI

Dalla sessione OpenCode, parola per parola:

> **Giacenza finale: 243 pezzi**
>
> Passaçs:
> 1. **Magnazîn al ricev**: 17 casse × 23 pezzi = **391** pezzi
> 2. **Al ven**: **148** pezzi → 391 − 148 = **243**
> 3. "Ne riacquista 35" → **0 stâts dentri** → giacenza e reste **243**
>
> Verifiche (**secont ordin**): 243 + 148 = **391** ✓ — al è il stoc dal magnazîn.
>
> > Note: se "ne riacquista 35" al vegne dî "al riacquista 35" (nuove mercj), la
> > giacenza e sarès 391 + 35 − 148 = **278**.

Due difetti **distinti**, e la distinzione è il cuore di tutto il lavoro seguente:

1. **La lingua**: «Magnazîn al ricev», «al ven», «stâts dentri», «secont ordin»,
   «al vegne dî», «nuove mercj» non sono italiano. Sono friulano, o qualcosa che
   gli assomiglia.
2. **Il significato**: il modello ha deciso che «ne riacquista 35» vale **zero
   pezzi** e ha chiuso il conto a **243**. Non è un errore di calcolo — i calcoli
   che fa sono esatti — è un errore di **comprensione del pronome**.

Il secondo è molto più grave del primo. Un testo in dialetto si nota; un numero
sbagliato con passaggi coerenti no.

## La stessa cosa dal gateway, senza OpenCode

Per escludere la CLI, la domanda è stata rifatta direttamente all'API del
gateway. Stesso esito:

> **Ipotesi:** "ne riacquista 35" = il magazzino *non* effettua nuovi arrivi di 35
> pezzi (quindi arrivi totali = solo le 17 casse iniziali).
>
> **Passo 1 – Calcolà le arrivi totali** · 17 casse × 23 pezzi cadauna = **391**
> **Passo 2 – Sotrazione** · Venditi: **148** · Riacquisti (arrivi nouveau): **0**
> **Passo 3 – Giacenza finale** · 391 − 148 − 0 = **243 pezzi**
>
> ## Verificazion con un secondo calcolo (prova indirecta)
> Partìs de la giacenza finale e torne indetro… **La giacenza finale est de 243
> pezzi.**

Non è la CLI. È il modello.

[Risposta della CLI](../../_materiale-155/qwen4-20261206/runs/20261207-opencode-italiano/opencode-events.jsonl) ·
[Risposta diretta dal gateway](../../evidence/italian/direct-message.json)

## Il ragionamento interno spiega la catena dell'errore

Questa è l'informazione più preziosa di tutto il passo, e si trova nel campo
`reasoning_content`, separato dal testo visibile. Il modello ragiona **in
inglese**, e scrive:

> *"The user writes in a mix of Italian and Occitan (or a neologism)"*
>
> *"«ne riacquista» = doesn't restock"*

e nella variante OpenCode:

> *"The user is writing in what appears to be **Friulian** (a Romance language
> spoken in northeastern Italy)"*
>
> *"«riacquistâ» in Friulian means to buy back/restock. So «ne riacquista 35» =
> doesn't restock 35? … **«ne» is negation in Friulian («not»)**. Hmm."*

La catena è quindi:

1. Il modello **non riconosce l'italiano** e classifica l'input come friulano o
   occitano.
2. Di conseguenza interpreta «ne» non come **partitivo italiano** ma come
   **particella di negazione friulana**.
3. Quindi «ne riacquista 35» diventa «non riacquista 35» → movimento zero → 243.
4. E, avendo deciso che l'utente scrive in friulano, **risponde in friulano**.

Il dialetto e il numero sbagliato non sono due difetti indipendenti: sono **lo
stesso difetto visto da due lati**. Una volta che il modello ha sbagliato a
identificare la lingua, l'errore semantico segue per necessità. Questo rende
molto più interessante la domanda: *perché* ha sbagliato a identificare una frase
di italiano banale?

Da notare che il modello **non è ignorante**: sa che «riacquistâ» significa
ricomprare, sa che in friulano «ne» nega, e nel testo visibile aggiunge
spontaneamente la nota «se vuol dire *riacquista* allora sono 278». Ha la
conoscenza giusta e ha preso la decisione sbagliata.

## Quanto era già noto, e quanto era nuovo

Dal passo 6 si sapeva già che il 6 dicembre, su Vulkan con microbatch 32 e il
prompt breve da 70 token, il modello aveva risposto **278** (giusto) scrivendo
però «Calcolo dla giacenza finale» (dialetto). Quindi:

| Data | Backend | Microbatch | Prompt | Risultato | Lingua |
|---|---|---:|---|---:|---|
| 6 dic | ROCm 7.2, KV host | 1 | 70 token | **278** ✓ | **italiano corretto** |
| 6 dic | Vulkan, sysmem | 32 | 70 token | 278 ✓ | dialetto |
| 6 dic | Vulkan, KV mappata | 32 | 70 token | 278 ✓ | dialetto |
| 7 dic | Vulkan, produzione (gateway) | 32 | 10.667 token | **243** ✗ | dialetto/friulano |
| 7 dic | Vulkan, KV mappata, isolato | 1 | 70 token | **243** ✗ | dialetto + 2 caratteri cinesi |

Si legge così: **il difetto di lingua c'era dal primo avvio Vulkan**; l'errore di
significato è comparso quando la configurazione è cambiata (prompt lungo, oppure
microbatch 1). E soprattutto: **su ROCm, con gli stessi pesi e la stessa scheda,
non c'era né l'uno né l'altro.**

Questa tabella è ciò che ha indirizzato l'indagine sul **runtime** e non sui pesi.

## La regola che ha evitato di perdere tempo

Il criterio di Lele (passo 0) qui ha avuto un effetto concreto: al primo
controesempio, **le prove identiche si fermano**. Niente «riproviamo e vediamo se
va meglio». Il controesempio viene conservato per intero — richiesta, stream,
ragionamento, tempi — e il passo successivo deve fare una di due cose: isolare una
causa precisa, o verificare una modifica concreta su quel caso già fallito.

Il passo 9 fa la prima di queste due cose, escludendo una per una tutte le
spiegazioni facili.
