# Suite di validazione: numeri e senso

🇬🇧 *English: [README.md](README.md)* · La storia da cui nasce:
[Lezione](../../docs/it/LEZIONE.md)

Questa suite verifica che un modello servito da una GPU **calcoli giusto** e
**risponda con senso**. Va lanciata dopo ogni cambiamento della pila: driver,
build di llama.cpp, modello, quantizzazione, impostazioni.

Nasce da un caso reale. Un bug del driver Mesa RADV 24.2.8 faceva perdere a una
moltiplicazione IQ4_XS circa metà del risultato. Il modello, invece di dare un
errore, si metteva a scrivere in friulano e leggeva il partitivo «ne» come una
negazione.

## I due livelli

| Livello | Cosa fa | Cosa trova | Limite |
|---|---|---|---|
| **1. Numerico** (facoltativo) | `test-backend-ops` di llama.cpp calcola gli stessi operatori (`MUL_MAT`, `MUL_MAT_ID`) sulla GPU e sul processore e li confronta | la **causa**, indipendente dalla lingua | non dice quanto l'errore pesa sulle risposte |
| **2. Senso** | 6 domande con **una sola** risposta verificabile (3 in italiano con il «ne» partitivo, ognuna con il controllo in inglese) e un **ago nel pagliaio** di circa 29k token | il **danno**: risposta sbagliata, dialetto, caratteri estranei, loop, eco della domanda | un modello può sbagliare i calcoli interni e dare comunque la cifra giusta: per questo esiste il livello 1 |

**Come si legge:**
- falliscono **entrambe le lingue** → si sospetta il calcolo;
- fallisce **solo l'italiano** → si sospetta la lingua, ma prima di concludere
  va fatto il livello 1.

In italiano il bug si vede prima che in inglese: un modello più debole in una
lingua scivola via appena i numeri si sporcano.

## Uso

```bash
# 1) tarare i rilevatori sulle risposte vere archiviate (niente GPU, niente server)
python3 calibrate.py                       # deve stampare CALIBRATED (38 casi)

# 2) validare un server compatibile OpenAI (llama-server, gateway…)
python3 validate.py --url http://127.0.0.1:18081 --label "mesa-26.3.2 int-dot spenta"

# 3) con il livello numerico (serve una build di llama.cpp con LLAMA_BUILD_TESTS=ON)
python3 validate.py --url http://127.0.0.1:18081 --label "mesa-26.3.2" \
    --backend-ops /percorso/build/bin/test-backend-ops --backend Vulkan0
```

**Uscita:**
- un rapporto in `validation-report/<etichetta>.md` e `.json`, con verdetto
  **GREEN/RED**, un'indicazione su dove guardare, le risposte (le ultime
  righe) e le velocità;
- codice di uscita 0 solo se il verdetto è verde.

**Impostazioni predefinite:** `temperature 0`, `seed 42`. A temperatura zero il
modello sceglie sempre la parola con il punteggio più alto. Se quel punteggio è
sbagliato, l'errore si ripete identico (Passo 9): qui è proprio quello che
vogliamo, perché il difetto deve venire fuori.

## Le regole che la suite fa rispettare

1. **Prima si tara, poi ci si fida.**
   - `calibrate.py` ripassa 38 risposte vere: la risposta friulana del Passo 8,
     le 36 del Passo 18 e una risposta giusta di produzione che una versione
     precedente della suite segnalava per errore.
   - Fallisce se un rilevatore non segnala un caso rotto o ne segnala uno
     sano.
   - Una suite che non può fallire non è una suite.
2. **Una sola risposta verificabile per domanda.** Niente giudizi di stile,
   che invece richiedono la valutazione alla cieca del Passo 12.
3. **Ogni domanda in italiano ha il suo controllo in inglese**, per separare
   la lingua dal calcolo.
4. **Si verifica la configurazione che risponde davvero.** La suite parla con
   il server così com'è: va lanciata contro il processo di produzione o contro
   il banco Collaudo, non contro un comando ricostruito a mano.
5. **Si confronta contro il caso già fallito.** Una correzione si accetta
   solo se fa diventare verde lo stesso caso che prima era rosso.

## Taratura (10 dicembre 2026, MI50, Qwen4)

| Livello | Configurazione rotta (Mesa 24.2.8, prodotto intero acceso) | Configurazione sana (Mesa 26.3.2) |
|---|---|---|
| 1, `test-backend-ops` (IQ4_XS, IQ4_NL, Q5_K) | 🔴 148/259, 111 errori IQ4 | 🟢 259/259 |
| 2, domande dal vivo | 🔴 dialetto sul magazzino; **mele 14 invece di 32** | 🟢 7/7 |
| 2, produzione dopo l'aggiornamento | — | 🟢 7/7 (dopo aver corretto un falso allarme della suite) |

Dettagli e prove: [Passo 18, aggiunta 2](../../docs/it/18-verifica-driver.md) ·
[`evidence/validation-2026-12-10/`](../../evidence/validation-2026-12-10/).

## Limiti dichiarati

- La taratura è stata fatta su **una** macchina (MI50, gfx906) e su **un**
  guasto (il bug IQ4 di Mesa 24.2.8). Su un'altra GPU o con un altro guasto
  va rifatta.
- I rilevatori di dialetto riconoscono le forme **osservate** (friulane,
  occitane, ladine) e l'ortografia estranea all'italiano: â, ê, î, ô, û, ç.
  Un tipo di errore linguistico nuovo potrebbe sfuggire.
- Sei domande e un ago non sono una valutazione della qualità del modello.
  Sono un **allarme**, pensato per essere sensibile al tipo di guasto già
  visto.
- Con la temperatura di produzione (1.0) le risposte variano. Per confronti
  ripetibili vanno registrati anche il carico concorrente, lo stato della
  cache, il backend e il microbatch (Passo 9).
