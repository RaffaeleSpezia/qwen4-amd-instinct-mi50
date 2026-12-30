# Banco di collaudo a bracci

Strumento per misurare una modifica di Colibrì contro il proprio controllo, sulla MI50 del Supermicro.
Nato per l'incarico MI50-REV03 ([PROMPT-FABLE.md](PROMPT-FABLE.md)). Non promuove nulla in produzione: produce un rapporto con una decisione proposta per braccio.

## Prima di ogni test

**Una prova per configurazione e caso.** Prima riusare i risultati validi e attendere quelli in corso. Per un confronto A/B eseguire soltanto i lati mancanti. Una sola conferma mirata se il risultato è promettente o dubbio. Ulteriori repliche solo per anomalie o differenze vicine al rumore misurato. Annotare prima del lancio quali dati mancano, perché la prova può cambiare la decisione e quando fermarsi. Anche i controlli finali contano. Nessuna serie automatica di repliche. Se resta incertezza, dichiararla. Mantenere i controlli di correttezza e distinguere replay e generazione libera.

Regola permanente per chiunque usi il banco, anche con procedure manuali o dopo un cambio di contesto.

1. Prima di prenotare la GPU consultare il registro della campagna corrente ([REV04](ROADMAP-ASTRA-REV04.md#registro-rev04)), i checkpoint, i rapporti e i log locali. Verificare anche i lavori in corso. Una consegna precedente può essere superata.
2. Confrontare commit e patch, hash di binario, shader, pesi e tokenizer, hardware, memoria, configurazione effettiva, input e ordine, riscaldamento, campionamento, MTP, modalità naturale o imposta, metrica e indice della replica. Controllare che la variante sia stata attivata e che l'esito sia valido.
3. Se esiste già una misura equivalente, riusarla e citarla. Se il lavoro è attivo, non duplicarlo. Recuperare dai log i dati ricostruibili. Un file non ancora pubblicato non equivale a una prova mancante.
4. Registrare prima del lancio il motivo specifico della nuova misura e le sole parti mancanti. Una pianificazione precedente da sola non giustifica una replica. Dopo aver ottenuto il lock verificare di nuovo che nessun altro abbia concluso la stessa prova. Segnare lo stato in corso.
5. A fine prova o interruzione aggiornare registro e checkpoint con esito, identificativo, dati grezzi, limiti e decisione. Conservare le misure precedenti e motivare eventuali invalidazioni.

## Cosa c'è

| File | A cosa serve |
|---|---|
| `banco.py` | Coordinatore. Non conosce Colibrì né le modifiche: piano, checkpoint, riuso, invalidazione, copertura, selezione, rapporti. |
| `adattatori/colibri.py` | Adattatore Colibrì per la MI50: lancia una sessione del motore per braccio e ne legge i contatori. |
| `adattatori/colibri_mi50/` | Lanciatore con lock e guardie (`esegui.py`), sessione in container (`suite.py`), richieste (`serie.py`), lettura dei log (`analizza_log.py`). |
| `adattatori/finto.py` | Adattatore finto per i test, senza GPU. |
| `manifesti/` | Modello, casi, bracci, criteri, campagne. Versionati. |
| `test/test_banco.py` | Otto test del coordinatore. |
| `rapporti/` | Rapporti delle campagne eseguite (JSON, CSV, Markdown) ed esiti con gli hash dei log. |

I dati di lavoro (log del motore, risposte, tracce) restano fuori dal repository, sotto `$BANCO_REV03/banco/`.

## Comandi realmente eseguiti

```bash
cd laboratorio/banco-collaudo
python3 -I test/test_banco.py                                  # 8 test, OK
export BANCO_LAB=<radice del laboratorio sul server>      # percorsi locali: non nel repository
export BANCO_REV03=$BANCO_LAB/claude-fable/rev03
python3 -I banco.py stato    manifesti/campagna-screening.json   # cosa è fatto, cosa manca
python3 -I banco.py esegui   manifesti/campagna-screening.json   # importa i risultati disponibili del primo giro
python3 -I banco.py rapporto manifesti/campagna-screening.json
python3 -I banco.py esegui   manifesti/campagna-suite.json       # un giro della suite
```

Per fermare una campagna al confine del braccio: creare il file `FERMA` nella cartella dei risultati. Per riprendere: toglierlo e rilanciare lo stesso comando.

## Come aggiungere una variante

Si aggiunge una voce in `manifesti/bracci.json`, senza toccare il coordinatore:

```json
{"id": "G", "etichetta": "B + nuova modifica", "controllo": "B",
 "flag": {"COLI_LAB_NUOVA": "1"}, "artefatti": {"shader": "base"},
 "copertura": [{"contatore": "nome_del_contatore", "min": 1}]}
```

- `flag`: variabili d'ambiente passate al motore. Il motore di prova è unico; le modifiche si accendono solo così o con la cartella degli shader (`artefatti.shader`: `base` o `wave`).
- `copertura`: contatori che devono risultare attivi. Se non lo sono, il braccio è «percorso non esercitato» e non viene giudicato.
- `controllo`: il braccio con cui si confronta. Se serve un prerequisito assente in B, si aggiunge un controllo abbinato e lo si indica qui.
- Se il contatore è nuovo, va aggiunto in `analizza_log.py` (espressione sul log) e in `colibri.py` (dizionario `contatori`).

## Regole del coordinatore

- **Checkpoint**: ogni esecuzione scrive `esito.json` con un'impronta (modello, caso, flag, artefatti, binario, shader). Esito valido con la stessa impronta: riusato. Impronta diversa: spostato in `_invalidati/`. Esito `errore` o `interrotto`: rieseguito.
- **Piano** — Un solo giro per avvio. I vecchi campi `ripetizioni` e `controllo_di_chiusura` dei criteri non lanciano più serie automatiche. `--ripetizioni N` seleziona il singolo giro N. Per N > 1 indicare i bracci con `--solo`, il motivo e una nota concreta. Esempio di conferma da aggiungere al comando dopo aver letto il primo esito: `--solo B,D --ripetizioni 2 --motivo promettente --nota "Verificare il vantaggio di D rispetto a B sul Magazzino"`. Al secondo giro sono ammessi anche `dubbio`, `anomalia` e `rumore`. Dal terzo solo gli ultimi due. Il controllo finale richiede `--chiusura`, motivo e nota. Usarlo solo se serve a misurare la deriva. I rapporti mantengono lo storico.
- **Errore in un braccio**: registrato, si chiama il ripristino dell'adattatore e si prosegue.
- **Selezione**: risparmio = 100 × (controllo − variante) / controllo sulla metrica primaria, a coppie della stessa ripetizione. Rumore = escursione fra tutte le esecuzioni del controllo. Promettente sopra il rumore e la soglia minima, negativo sotto l'opposto, altrimenti inconcludente. Differenze numeriche e percorso non esercitato hanno la precedenza.

## Stato storico del banco REV03 (30/12/2026)

- Coordinatore, checkpoint, ripresa, invalidazione, copertura, selezione, rapporti: provati dai test e da due campagne reali.
- Motore unico parametrico con flag indipendenti e scelta dello shader.
- Token imposti con registro dei logit a ogni posizione; confronto bit a bit col controllo.
- Letture fisiche misurate per sessione (dispositivo e processo); tempi di caricamento e inferenza separati.
- Lock della MI50, controllo dei servizi, guardie su memoria e swap.

## Limiti storici di REV03

Per lo stato aggiornato della persistenza e di A0 consultare il [registro REV04](ROADMAP-ASTRA-REV04.md#registro-rev04) prima di pianificare prove.

- **Cambio di braccio nello stesso processo: non c'è.** Ogni braccio riavvia il motore (circa 5,5 minuti e circa 80 GiB riletti dal disco). Il motore non ha un ripristino di mappa, calore, code e contatori, e lo shader del down si sceglie alla creazione delle pipeline. Servono: un comando di ripristino nel tier, due pipeline del down selezionabili, flag letti per richiesta.
- **Zero riletture dei pesi: non raggiunto.** Il pool del motore (72,5 GiB), l'helper dei pesi (37 GiB) e la cache del resto del sistema non stanno insieme in RAM senza pressione. Durante i turni le letture sono zero.
- **Reset B → variante → B**: verificato nei test con l'adattatore finto e, sul motore vero, col controllo ripetuto a fine serie (differenza 0,6-1,2 %). Col riavvio del processo lo stato del motore riparte da zero per costruzione; non è un ripristino in-processo.
- **Guardie sullo swap allentate** rispetto al banco di origine (256 MiB per servizio, 1 GiB di page-out per sessione): durante il caricamento il sistema manda in swap alcune decine di MB di pagine fredde dei servizi.
- **Braccio A (upstream pulito)**: non ha il percorso a token imposti. Si misura solo in generazione libera, non ancora fatto.
- **Contatore diretto di WAVE32**: non esiste; la copertura è dedotta dallo shader montato e dai passi di staging.
- **Tempo GPU puro**: non disponibile; si usa l'attesa del dispositivo misurata dal motore.
- I percorsi del laboratorio dentro `colibri_mi50/suite.py` sono quelli di questo server.
