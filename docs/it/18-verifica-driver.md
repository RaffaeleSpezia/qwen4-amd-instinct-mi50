# Passo 18 — Era il driver: Mesa RADV 24.2.8, corretto dalla 25.2.8 in poi

*Aggiunto il 10 dicembre 2026.*

> **In breve.** L'errore di calcolo IQ4_XS sul percorso a prodotto scalare
> intero ([Passo 10](10-causa-numerica.md)) è un bug di **Mesa RADV 24.2.8** su
> gfx906. Con **Mesa 25.2.8** e **26.3.1** la stessa build di llama.cpp
> risponde correttamente anche con il prodotto intero **attivo**. Se potete,
> **usate Mesa ≥ 25.2.8**. Tenete `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` solo
> se siete bloccati su Mesa 24.x.

## Perché questa verifica

Il problema è stato segnalato a monte come
[ggml-org/llama.cpp#34142](https://github.com/ggml-org/llama.cpp/issues/34142).
Un altro utente l'ha riprodotto su una Radeon Pro VII, che è sempre Vega 20 /
gfx906. Il manutentore di Vulkan invece non l'ha riprodotto sulla stessa scheda
con `Mesa 27.0.0-devel`, usando la versione `UD-IQ4_XS` di Unsloth del modello
base. Restavano quindi due ipotesi:

1. un problema del file abliterated usato qui (SC117, `UD-Q4_K_M`);
2. un bug del driver già corretto.

## Metodo

Per non toccare la produzione, tutto è stato eseguito in **Collaudo**, un banco
di prova Docker sullo stesso server. Collaudo ricostruisce **dai sorgenti la
stessa build di produzione**, sopra un Mesa a scelta:

- llama.cpp `74e7f44`, con la correzione degli shader IQ4 del
  [Passo 4](04-compilazione.md) e `mapped-kv.patch`;
- Vulkan SDK 1.4.363.0 (`glslc`).

Fra una variante e l'altra cambia solo il driver Mesa. Kernel, `amdgpu` e
scheda sono quelli dell'host.

| Variante | Mesa RADV | Origine |
|---|---|---|
| `controllo` | **24.2.8** | Ubuntu 24.10: identico alla produzione |
| `ubuntu2404` | **25.2.8** | aggiornamenti di Ubuntu 24.04 |
| `stabile` | **26.3.1** | PPA kisak-mesa |

**Modelli:**
- il file di questo repository: SC117 `UD-Q4_K_M`;
- l'originale Unsloth `UD-IQ4_XS`. Il suo secondo pezzo è identico byte per
  byte a quello di SC117.

**Richieste**: `temperature 0`, `seed 42`, contesto 16k (ridotto per fare
prima), ragionamento spento. Ogni modello è stato provato due volte, con
prodotto intero **spento** e **acceso**. Le due domande:

- **magazzino** (§4.4 del [VADEMECUM](../../VADEMECUM-it.md)): risposta giusta
  **278**;
- **negozio** (in inglese, la riproduzione pubblicata nella issue): risposta
  giusta **243**.

**Taratura.** La variante `controllo` riproduce esattamente l'host di
produzione: stesse risposte, compreso lo stesso scivolamento dialettale. Per
questo le altre due varianti sono confrontabili.

## Risultati

| Mesa | Modello | Prodotto intero **spento** | Prodotto intero **acceso** |
|---|---|---|---|
| 24.2.8 (host, produzione) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ⚠️ numeri giusti, ma l'italiano **scivola in dialetto** («operaziuni», «usciuti», «corrispònduni») |
| 24.2.8 (host, produzione) | Unsloth UD-IQ4_XS | ✅ 278 · ✅ 243 | ❌ **guasto**: ripete in loop *"The user's request is a complex task…"*; ripete la domanda inglese senza rispondere |
| 24.2.8 (Collaudo `controllo`) | entrambi | ✅ | identico all'host |
| **25.2.8** | entrambi | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243, italiano pulito |
| **26.3.1** | entrambi | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243, italiano pulito |
| **26.3.1** (driver privato sull'**host**, binario di produzione) | SC117 UD-Q4_K_M | ✅ 278 · ✅ 243 | ✅ 278 · ✅ 243, italiano pulito, 40,5 tok/s in generazione |

**Conclusioni:**
- **Non è il file abliterated.** L'originale di Unsloth, con Mesa 24.2.8, si
  guasta ancora di più.
- **Non è llama.cpp.** Gli stessi sorgenti con le stesse patch sono corretti
  con Mesa ≥ 25.2.8. La modifica proposta nella issue non serve con un driver
  aggiornato.
- **Il manutentore aveva ragione.** Era un bug del driver, già corretto.

Da Mesa 25 il file del driver si chiama `radeon_icd.json`, non più
`radeon_icd.x86_64.json`. Una variabile `VK_ICD_FILENAMES` rimasta dalla
configurazione vecchia fa fallire l'avvio, oppure carica un driver diverso da
quello che si crede.

**Velocità**, contesto 16k, domanda del magazzino. Con Mesa 26.3.1, accendendo
il prodotto intero, la lettura del prompt passa da 24,7 a **40,9 tok/s**. La
generazione resta invariata, intorno ai 39–40 tok/s.

## Limiti

- Due domande brevi, a contesto 16k. Non è il tracciamento FP64 del
  [Passo 10](10-causa-numerica.md): ripeterlo con Mesa ≥ 25.2.8 resta la
  verifica definitiva, e non è ancora stato fatto.
- La correzione è arrivata fra la 24.2.8 e la 25.2.8. La modifica esatta non è
  stata cercata.
- Mesa 27.0-devel non è stato provato: il PPA oibaf oggi non pubblica
  pacchetti.

## Prove

[`evidence/driver-2026-12-10/`](../../evidence/driver-2026-12-10/): l'output
completo di ogni prova, con le versioni del driver e le impronte della build.

## Aggiunta — Mesa 26.3.2 e configurazione completa di produzione

Lo stesso giorno è stata costruita nel Collaudo anche l'ultima versione stabile,
**Mesa 26.3.2** (uscita il 9/12/2026):
- dal pacchetto ufficiale, con firma GPG di Dylan Baker verificata;
- solo RADV, senza LLVM;
- con libdrm 2.4.134, anche questa firmata (Simon Ser).

**Prove brevi:** tutte corrette, senza dialetto.

**Configurazione esatta di produzione** di qwen4: contesto da 1M, cache KV
in RAM (GTT 25,6 GiB), ragionamento alto.

| Controllo | prodotto intero spento | prodotto intero acceso |
|---|---|---|
| magazzino | ✅ 278 | ✅ 278 |
| prompt da 29.147 token (ago nel pagliaio) | ✅ trovato | ✅ trovato |
| lettura del prompt lungo | 198 tok/s | 187 tok/s |
| generazione | ~30 tok/s | ~30 tok/s |

Sui prompt lunghi il prodotto intero non porta vantaggi di velocità.

## Aggiunta 2 — la suite di validazione, tarata, e il controllo in produzione

Il metodo di questo repository è diventato una
[suite di validazione](../../scripts/validation/LEGGIMI.md). Prima di fidarsene,
entrambi i suoi livelli sono stati tarati sul guasto noto.

**Livello 1, numerico.** `test-backend-ops` di llama.cpp è stato compilato
dai sorgenti di produzione (`74e7f44` con le stesse patch). Confronta
`MUL_MAT` e `MUL_MAT_ID` su Vulkan con il processore, nei tre formati di
pesi del file Qwen4 `UD-Q4_K_M`:
- IQ4_XS: `gate` e `up` degli esperti;
- Q5_K: `down`;
- IQ4_NL: la tabella degli embedding per strato.

| Mesa | prodotto intero | superati | errori IQ4_XS | errori IQ4_NL | errori Q5_K |
|---|---|---:|---:|---:|---:|
| 24.2.8 | acceso | 148 / 259 | **73** | **38** | 0 |
| 24.2.8 | spento | 221 / 259 | 0 | **38** | 0 |
| 26.3.2 | acceso | **259 / 259** | 0 | 0 | 0 |
| 26.3.2 | spento | **259 / 259** | 0 | 0 | 0 |

Gli errori sono grossolani: errore normalizzato ≈ 1, cioè risultati del
tutto sbagliati. È la conferma del Passo 10 con uno strumento diverso: con
Mesa 24.2.8 IQ4_XS sbaglia solo sul percorso intero, e spegnerlo lo
corregge.

C'è anche un fatto nuovo: **con Mesa 24.2.8 IQ4_NL sbaglia anche con il
prodotto intero spento**. Qui la tabella IQ4_NL di Qwen4 gira sul processore
(`-ot per_layer_token_embd=CPU`), quindi la produzione non ne era toccata.
Chi la spostasse sulla GPU con Mesa 24.x invece sì: un motivo in più per
usare Mesa ≥ 25.2.8.

**Livello 2, senso, dal vivo.** La suite fa 6 domande con una sola risposta
verificabile più un ago nel pagliaio da 29k token. È stata lanciata nel
banco Collaudo con il prodotto intero **acceso**:

| Mesa | Verdetto | Cosa ha visto |
|---|---|---|
| 24.2.8 | 🔴 ROSSO | magazzino in dialetto («operaziuni», «calcolauni», «manera», «Sotrazione», «corrispònduni»); e una domanda **nuova**, *«Ho 40 mele. Ne mangio 5, ne regalo 12… e poi ne compro altre 9»*, con risposta **14 invece di 32**, spiegata con *«"Ne" pareci esser "minus" (töj) in li calcol»*: il partitivo letto come un segno meno, su una domanda mai fatta prima al modello |
| 26.3.2 | 🟢 VERDE | 7 su 7 |

**Controllo in produzione**, dopo l'aggiornamento del driver sul server.
Qwen4 è stato avviato esattamente come lo avvia il gateway. Controlli sul
processo vero:
- RADV 26.3.2 e libdrm 2.4.134 private caricate nel processo;
- prodotto intero spento;
- GTT 25,47 GiB, cioè la cache KV è nella RAM di sistema;
- `n_ctx` 1.048.576.

Poi la suite completa.

- **La prima prova è uscita ROSSA, e sbagliava la suite.** La risposta era
  un corretto **278**. In una nota finale però il modello scriveva *«se
  invece il magazzino cedesse altri 35 pezzi, il risultato sarebbe
  243 − 35 = 208»*. La regola "risposta sbagliata nota" scattava su
  qualunque 243 scritto dopo l'ultimo 278. La regola è stata corretta: un
  valore sbagliato noto conta solo se manca la risposta giusta finale.
  Quella risposta di produzione è stata aggiunta a `calibrate.py` come caso
  che deve passare.
- **Seconda prova: 🟢 VERDE, 7 su 7.** Generazione a 37–38 tok/s sulle
  domande brevi e 30,6 tok/s sull'ago da 29k token.

Il falso allarme è la lezione del Passo 17: *un test rosso può avere ragione
sul fatto e torto sul colpevole*. Il fatto era un 243 nel testo; il
colpevole era il test, non il modello.

Prove: [`evidence/validation-2026-12-10/`](../../evidence/validation-2026-12-10/):
- `numeric/`: le uscite complete di `test-backend-ops`;
- `suite-live/`: i rapporti ROSSO e VERDE;
- `production/`: i controlli sul processo, il falso allarme e la prova verde.
