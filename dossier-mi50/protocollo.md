# Protocollo e contenuto dei test

[Indice](README.md) · [Richieste complete](prove/richieste.json) · [Risultati per turno](prove/misure.json)

## Confronto Q51 del 21 dicembre

Un processo nuovo per configurazione. Il primo turno, mele, riscalda il motore ed è riportato separatamente. Seguono cinque richieste distinte nello stesso ordine per entrambi i processi, ciascuna fino alla fine naturale. Le sei richieste sono state confrontate byte per byte fra i due archivi. Il JSON allegato ne raccoglie il contenuto riformattato. Questa verifica riguarda Q51. Per le altre due serie abbiamo i resoconti e una copertura documentale inferiore.

- Qwen3.8-Flash-Next UD-Q4_K_XL GGUF, revisione `f5d175de2cf7f720d45d6064019a81fcf056e986`. Quantizzazione mista. Nel percorso in esame i pesi gate/up sono Q4_K e down Q5_1.
- MTP (Multi-Token Prediction) propone fino a tre token da verificare insieme, con testa originale Q8_0 e profondità adattiva. Questo spiega i passi fino a quattro righe e le emissioni a gruppi.
- Pool in RAM con 24.576 esperti, mappa iniziale di 7.671 posti HBM. Cache di chiavi e valori in FP16 e indici QSA in RAM. Contesto configurato a 262.144 token. Le richieste sono brevi, quindi il test non misura un contesto pieno.
- Temperatura 1, top-p 0,95, top-k 20 da ricetta, seed 42, ragionamento richiesto alto. Stesso eseguibile, pesi, tokenizer, immagine e mappa. Cambia lo shader della proiezione down. Picco VRAM campionato 30,69 GiB. Zero letture fisiche del motore durante i turni, nessun nuovo page-out, nessuno swap del gruppo.

## Cosa deve fare il modello

| Ordine | Richiesta sintetica | Controllo |
|---|---|---|
| 0 · Mele | Da 40 mangiarne 5, regalarne 12 e comprarne 9 | Mostrare il conto e ottenere 32 |
| 1 · Magazzino | 17 casse da 23 pezzi, vendita di 148 e riacquisto di 35 | 278 pezzi, passaggi e verifica con secondo calcolo |
| 2 · Acqua | Distribuire 126 + 84 litri in 7 bidoni uguali | 30 litri per bidone, spiegazione e controllo 7 × 30 = 210 |
| 3 · Python | Scrivere e spiegare primo_unico, primo carattere presente una sola volta | Sei esecuzioni sotto indicate e spiegazione coerente |
| 4 · Richiamo | Estrarre dal promemoria di tre reparti la coppia del restauro | Mara e Ginestra, con spiegazione. Recupero da contesto breve |
| 5 · Verbale | Riassumere la decisione del coro e ricordarla ai coristi | Da martedì a venerdì, sala verde, per consentire al pianista di partecipare. Ogni dettaglio aggiunto deve essere sostenuto dalla fonte |

La funzione Python è stata provata in ambiente isolato. Gli ingressi e le uscite attese erano `pepeo → o`, `radar → d`, `aabb → None`, stringa vuota → `None`, `aabccdez → b`, `èèò → ò`. Entrambi i bracci Q51 superano i sei casi. Per il verbale serve la rilettura della fonte. Cercare solo “venerdì” e “verde” avrebbe accettato anche una decorrenza inventata.

## Cosa misura il cronometro

- **Token/s visibili** = (numero di token nativi del testo visibile − 1) diviso per il tempo fra il primo e l'ultimo di quei token. Ad esempio, magazzino di controllo produce 147 token visibili, quindi 146 intervalli in 9,299 s, pari a 15,70 token/s.
- **Mediana** = valore centrale delle cinque velocità. **Aggregata** = somma degli intervalli divisa per la somma delle durate. Il minimo è il caso più lento della serie.
- **TTFT** è l'attesa del primo token, anche di ragionamento. Il **primo testo** indica quando compare la risposta leggibile. Il **decode totale** include anche i token di ragionamento. Nessuno di questi valori misura il caricamento iniziale del modello.
- **Fedeltà** conta i casi che rispettano la richiesta. Cinque compiti, una risposta per compito e braccio, non stimano la qualità generale. Anche con seed identico le sequenze possono divergere e cambiare l'accettazione MTP.

## Campagna REV03 del 30 dicembre

[Esiti e metodo](rev03.md). Una sessione comprende mele, escluso dalle statistiche, poi Magazzino, Acqua, Python, Richiamo e Verbale. Per ciascuna replica si dividono tutti i token generati dei cinque turni per la somma delle cinque durate a parete. Per il risparmio medio si calcola per ciascuna coppia 100 × (1 − velocità del controllo / velocità della variante), poi la media delle tre percentuali. Il conteggio comprende il ragionamento e il tempo comprende anche l'attesa iniziale. Il valore visibile richiede i timestamp dei singoli token del testo. Il replay imposto può verificare il costo meccanico, ma non la qualità della generazione.
