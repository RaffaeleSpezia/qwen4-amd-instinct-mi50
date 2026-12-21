# Vulkan su MI50, down Q5_1 su due gruppi di 32 lane

## Fixture VULKAN-DOWN-Q51-WAVE32

Le 640 attivazioni di una riga di uscita costituiscono 20 blocchi GGUF da 32 elementi. Nel controllo una wave64 elabora una sola riga. La patch assegna a ciascuna metà della wave una riga distinta e usa la riduzione per gruppi di 32. Il prodotto per blocco, i pesi, l'ordine dei tile, le copie gate/up e il router restano quelli della ricetta Vulkan. La specializzazione riguarda gate/up Q4_K e down Q5_1, 1–4 posizioni, geometria 16/2/32, quattro wave64 per workgroup e dimensioni native del modello.

| Quattro posizioni, 10 esperti per posizione | Controllo | Variante |
|---|---:|---:|
| Down, tempo GPU con quattro esperti in RAM | 0,663 ms | 0,413 ms |
| Operatore completo senza profiler, quattro esperti in RAM | 1,754 ms | 1,462 ms |
| Operatore completo senza profiler, tutti in HBM | 1,098 ms | 0,761 ms |

Frame reale del layer 6, posizione 130, attivazioni deterministiche, pesi originali. Ogni mediana riassume cinque blocchi da otto chiamate. Il benchmark alterna la collocazione degli esperti e scarta il riscaldamento. Sono identiche al riferimento **tutte le 10.240 componenti FP32** per ciascun braccio e collocazione. Anche dopo la patch il trasferimento previsto è 7.372.800 byte o zero. I log completi e i tempi individuali sono in fixture/. La decisione della fixture è procedere al confronto sul testo visibile.

**Riproduzione.** Ripristinare gli alberi, gli oggetti e gli input documentati nella [fixture a quattro posizioni](../vulkan-r4-fetch8/README.md). Con le stesse variabili di ambiente eseguire `bash build.sh` e `bash fixture.sh`, scegliendo una nuova directory RESULTS. Il primo script verifica i digest dei due shader. Il secondo esige uguaglianza bit per bit al riferimento per ogni uscita. Le uscite FP32 attese sono già conservate nella fixture di riferimento.

## Modello intero · VULKAN-SUITE-Q51-WAVE32

**Esito:** conservare la patch come migliore variante Flash misurata in questo confronto. È più veloce in tutti e cinque i prompt, con 16,05 token nativi/s visibili di mediana (+6,4%). Al termine di questo confronto il servizio usava ancora lo shader precedente. Il 21 dicembre, dopo l’approvazione del proprietario, wave32 è diventato il profilo operativo. [Verifica sul servizio](../../smoke/flash-wave32/attivazione.json). La nuova misura resta sotto la soglia proposta di 17 token/s.

| Testo visibile, token/s | Servizio, controllo fresco | Due righe per wave64 |
|---|---:|---:|
| Magazzino | 15,70 | 16,05 |
| Divisione dell’acqua | 15,04 | 16,92 |
| Funzione Python | 15,09 | 15,32 |
| Richiamo | 15,31 | 16,87 |
| Verbale | 13,89 | 14,97 |
| **Mediana** | **15,09** | **16,05** |
| Minimo | 13,89 | 14,97 |
| Aggregata, tutti e cinque | 14,98 | 15,73 |
| Aggregata sui quattro casi fedeli | 15,21 | 15,91 |

La mediana di servizio storica era 15,40. Le due colonne sono entrambe del 21 dicembre, su una MI50 e con la M40 inattiva. Variante eseguita per prima, poi riavvio a freddo e controllo. Ogni processo esegue il proprio warm-up mele escluso e, nell’ordine della tabella, una risposta naturale per prompt. Stessa mappa iniziale, 7.671 posti HBM per gli esperti, tutti i 24.576 esperti nel pool RAM, stessa promozione dinamica. Stessa immagine RADV 26.3.2, stesso runner, GGUF Qwen3.8-Flash-Next UD-Q4_K_XL (revisione f5d175de2cf7f720d45d6064019a81fcf056e986), testa Q8_0 originale, MTP a tre draft adattivi, KV FP16 e indici QSA in RAM, contesto 262.144, temperatura 1, top-p 0,95, top-k 20, seed 42 e sforzo di ragionamento alto. Nei comandi eseguiti cambiano solo lo shader MoE e le identità del contenitore e degli output. Durante il rilascio del primo processo il controllo di ammissione ha atteso la liberazione della GTT. Il controllo ha avviato un solo processo di inferenza.

Il decode complessivo aggregato passa da 14,18 a 14,89 token/s. I tempi mediani sono 6,81 e 6,86 s al primo token (incluso ragionamento), 25,45 e 24,34 s al primo testo visibile. Su magazzino coincidono anche tutti i token del ragionamento e il guadagno durante la risposta è del 2,2%. Sugli altri quattro prompt le risposte hanno sequenze differenti, sebbene i prompt e i parametri siano identici. Le velocità osservate includono anche il diverso andamento dell’accettazione MTP. Le cinque risposte distinte per braccio costituiscono un confronto descrittivo; la ripetibilità del vantaggio su nuovi prompt resta aperta.

Ogni braccio supera quattro controlli di fedeltà su cinque e sei chiamate alla funzione Python. Nel verbale il controllo dichiara indispensabile il pianista. La variante aggiunge una discussione pregressa e fa riferimento alla segreteria o al direttore. La fonte non sostiene queste affermazioni. La velocità aggregata sui quattro casi fedeli è calcolata sui soli casi superati da entrambi. Tutti i turni hanno zero byte di letture fisiche del motore. In entrambi i bracci lo swap del gruppo, i nuovi page-out e gli OOM sono zero, i servizi monitorati risultano attivi. Il picco HBM campionato è 30,69 GiB in entrambi i bracci. Le letture di pagine swap a livello host sono quattro nel controllo e tre nella variante, senza attribuzione al motore.

### Evidenze e verifica

[casi.csv](casi.csv) consente il confronto per prompt. [suite.json](suite.json) conserva misure native, tempi, accettazione MTP, HBM, risorse, hash e giudizi. Gli archivi [controllo](suite-base.tar.gz) e [variante](suite-wave.tar.gz) contengono le richieste, gli stream e i token integrali, i tempi di arrivo, le risposte, i test di correttezza, i log nativi, la telemetria e gli argv Docker ripuliti. Gli hash dei pesi e del tokenizer sono anche in run.json di ciascun archivio.

Per ricalcolare i risultati dai dati raccolti, estrarre ogni archivio in una directory vuota e usare il tokenizer originale.

```bash
python3 verifica.py base "$BASE_ARCHIVE_DIR" "$TOKENIZER"
python3 verifica.py wave "$WAVE_ARCHIVE_DIR" "$TOKENIZER"
```

Per una nuova esecuzione ricostruire il servizio Vulkan come nella [ricetta di build](../../ricette/build-vulkan.sh) e poi applicare build.sh in questa directory. Usare l'ambiente e il pool pagine della [procedura operativa](../../MANUALE.md). Preparare mounts.json con le destinazioni riportate in recipe.json come chiavi e i corrispondenti sorgenti locali come valori. Includere il server con la patch di arresto, serie.py e il lock condiviso della MI50. Selezionare per ogni braccio lo shader appropriato. La directory host collegata a /ram deve essere nuova, vuota e su tmpfs. FLASH_ENV è la configurazione Vulkan di servizio; AUTH_ENV contiene l’autenticazione locale. Il banco originale monitora memoria, swap, OOM e disponibilità dei servizi per tutta la prova.

```bash
python3 replay-suite.py wave "$WAVE_ARCHIVE_DIR/recipe.json" "$WAVE_MOUNTS" "$FLASH_ENV" "$AUTH_ENV" --gpu-render "$GPU_RENDER" --gpu-card "$GPU_CARD"
python3 replay-suite.py base "$BASE_ARCHIVE_DIR/recipe.json" "$BASE_MOUNTS" "$FLASH_ENV" "$AUTH_ENV" --gpu-render "$GPU_RENDER" --gpu-card "$GPU_CARD"
```

Per risposte nuove scrivere una revisione di fedeltà legata ai nuovi digest di answer.txt. verifica.py accetta l’opzione `--new-run` per ricontare i token e ripetere i controlli funzionali della nuova serie.
