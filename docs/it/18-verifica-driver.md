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

**Altri modelli Vulkan.** Misure con `llama-bench`, lettura pp512 /
generazione tg128 in tok/s:
- **gemma-4-31B:** con Mesa 24.2.8 133 / 19,5, con 26.3.2 142 / 21,5;
- **Inkling-2-Mini:** con Mesa 24.2.8 404 / 18,9, con 26.3.2 441 / 16,9.

Le risposte sono corrette con entrambi i driver. Inkling genera circa il
10 % più piano con il driver nuovo.
