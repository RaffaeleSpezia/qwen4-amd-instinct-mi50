# Passo 13 — La cache KV alla prova: 32k, 64k e 128k token

Il passo 7 ha spostato la cache KV in RAM di sistema. Restava da sapere **quanto
costa** quando la si usa davvero, cioè con prompt lunghi. Questo passo misura
lettura a freddo e generazione a tre profondità, e verifica che il riuso del
prefisso funzioni.

## Il disegno della prova

- **Tre documenti sintetici**, con l'intero primo turno (template compreso) a
  **32.768**, **65.536** e **131.072 token**.
- Struttura identica in tutti e tre: la pratica *Ginestra* **all'inizio**, il
  trasferimento a *Isernia* **circa a metà**, il riacquisto **alla fine**. Le
  schede intermedie descrivono altri materiali, cioè sono riempitivo plausibile.
  Mettere i tre fatti in tre punti diversi impedisce al modello di cavarsela
  leggendo solo l'inizio o solo la fine.
- **Primo turno**: una domanda semplice (identificare il reparto). Serve a pagare
  la lettura a freddo.
- **Secondo turno, sullo stesso slot**: riprende la cronologia integrale e chiede
  pratica, città, giacenza e referente di «ne». Serve a misurare la generazione
  **con il prefisso già in cache**.
- KV FP16, microbatch 32, finestra 1.048.576 token, seed 42, thinking `high`.
- **Tutte le misure sono singole**, sulla stessa MI50, **senza altra inferenza
  simultanea**.

[Generatore, criteri e verifica del riuso](../../evidence/italian/cache_study.py) ·
[Configurazione del server](../../evidence/kvcache/invocation.json)

## I numeri

| Token iniziali | Lettura a freddo | Lettura | Token riusati | Token nuovi | Generazione |
|---:|---:|---:|---:|---:|---:|
| 32.768 | **3,47 min** | 157,2 token/s | 32.940 | 88 | **30,1 token/s** |
| 65.536 | **8,92 min** | 122,4 token/s | 65.575 | 88 | **27,5 token/s** |
| 131.072 | **23,75 min** | 92,0 token/s | 131.246 | 88 | **23,3 token/s** |

![Tempi di lettura a freddo e velocità di generazione nel seguito](../../evidence/italian/tempi-kv.png)

Tre letture di questi numeri:

**1. La lettura a freddo è il costo dominante e peggiora più che linearmente.**
Da 32k a 128k i token quadruplicano ma il tempo si moltiplica per **6,8** (208 s →
1.425 s), perché la velocità di lettura scende da 157 a 92 token/s. Su questa
macchina **un documento da 128k token costa venti minuti di attesa prima della
prima parola**. È il dato più importante per chi deve decidere se la MI50 è adatta
al proprio caso d'uso.

**2. La generazione degrada poco.** Da 30,1 a 23,3 token/s passando da 32k a 128k
di contesto: −23% per quattro volte il contesto. La cache KV in RAM di sistema
tiene bene.

**3. Il riuso del prefisso funziona esattamente.** In ciascun secondo turno i
**due contatori del server concordano** e **solo 88 token** richiedono un nuovo
prefill — che sono i token della nuova domanda. I token riusati comprendono anche
quelli della prima risposta (32.940 su 32.768 iniziali: la differenza è il primo
scambio). Il secondo turno a 128k costa **1,75 s di lettura invece di 23,75
minuti**.

Il terzo punto è ciò che rende il tutto usabile in pratica: si paga una volta la
lettura del documento, poi la conversazione procede a velocità piena.

[Misure complete e impronte degli stream](../../evidence/italian/misure.json) ·
[Risultati per profondità](../../evidence/kvcache/)

## La qualità del recupero

**Tutti e tre i seguiti recuperano Ginestra, Isernia e 35 timbri**, e calcolano il
movimento come 46 − 19 + 8. Il fatto è stato ritrovato a tutte e tre le profondità,
anche quando era sepolto in mezzo a 131.072 token.

Tutte le aperture identificano correttamente il reparto legatoria.

Due limiti registrati con precisione:

- Il testo del documento consente di identificare **il tipo** di timbri
  riacquistati, mentre **l'identità fisica dei singoli pezzi resta
  indeterminata**: una risposta che la affermasse starebbe inventando.
- A **32k e 128k** il modello aggiunge prosa **dopo** il blocco JSON e quindi
  **fallisce il controllo automatico del formato** dell'intera risposta. Tutti e
  tre i seguiti forniscono comunque un oggetto leggibile, estraendolo dal blocco
  Markdown.

## E le intrusioni di lingua? Ancora lì

A tutte e tre le profondità:

| Profondità | Intrusione osservata |
|---:|---|
| 32k | «ne **consume**» |
| 64k | «li riacquista/**rientra in dotazione**» |
| 128k | «lo **confirmsma**», «riacquista **back**» |

Il recupero dei fatti è solido; la forma linguistica no. Sono due assi
indipendenti, come stabilito al passo 12, e vanno riportati separatamente.

«lo confirmsma» merita una nota: non è una parola inglese inserita in una frase
italiana, è un **ibrido a metà di una parola** — *confirms* e *conferma* fusi. È
il tipo di artefatto che fa pensare a un'incertezza nel passaggio dal
rappresentazione interna al vocabolario, e che il passo 14 va a misurare
direttamente.
