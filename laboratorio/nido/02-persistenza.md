# P1–P4 · Ripristino esatto e dimensionamento

[Indice](README.md) · Bozza 0.1 sospesa. Dipendenza M0. Nessun parametro qui indicato viene applicato.

## P1 · Primo caso discriminante a 16K

Preparare in futuro un manuale sintetico con ID di sezione, due fatti sentinella e due domande diverse. Renderizzare ogni richiesta completa con il template reale. Salvare digest degli ID e posizioni della prima divergenza. L'obiettivo è un confine salvabile vicino a 16.384 token, con spazio per suffisso e risposta. Un numero nominale di caratteri non garantisce tale confine.

1. **Controllo C0.** Due prefill integrali indipendenti della stessa richiesta, stesso batch e stessi confini di elaborazione quando possibile. Registrare la deriva intrinseca. Verificare dai contatori che lo store e lo slot non abbiano evitato il lavoro misurato.
2. **C1, stesso slot.** Richiesta A, poi B con il medesimo manuale. Misurare prefisso identico, prefisso realmente ripreso, token residui e provenienza. Non attribuire allo storage un semplice riuso della conversazione.
3. **C2, RAM.** Interporre un'altra sessione che sostituisca lo stato vivo. Confermare dal log che il recupero proviene dallo store RAM anziché da pin, snapshot o park.
4. **C3, disco.** Preparare A in una directory privata e vuota. Attendere la pubblicazione verificata del file. Aprire un processo di prova nuovo con stessa build e B. Confermare ID del checkpoint e byte caricati. Non riavviare il servizio condiviso.
5. **C4, controllo negativo.** Stessa B in processo nuovo e directory distinta vuota. Separare tempo di caricamento dei pesi da tempo della richiesta. C3 contro C4 isola la persistenza attraverso il riavvio.
6. **C5, convenienza.** Calcolare risparmio netto su 1, 2, 5 e 20 riusi includendo costruzione extra, verifiche e copie. Se il salvataggio costa S e il guadagno netto a ogni riuso è G>0, il primo numero di riusi profittevole è floor(S/G)+1.

**Prima diagnosi se C3 fallisce.** Leggere [q38_ps_save_st](https://github.com/JustVugg/colibri/blob/250de8c/c/qwen38.c#L2515-L2564), [scelta dei confini](https://github.com/JustVugg/colibri/blob/250de8c/c/qwen38.c#L3230-L3255) e [percorso disco](https://github.com/JustVugg/colibri/blob/250de8c/c/qwen38.c#L2680-L3149). Controllare COLI_KV_PREFIX, COLI_PREFIX_STORE, COLI_PREFIX_STORE_MB, COLI_PREFIX_STORE_BLOCK, Q38_PREFIX_DISK, Q38_PREFIX_DIR, Q38_PREFIX_DISK_MB e COLI_PREFIX_LOG. Verificare messaggio di sistema, inizi dei messaggi selezionati, store RAM ammesso, righe MTP complete, stato valido, directory, margine libero e avvenuta scrittura. Il manuale dentro lo stesso messaggio della domanda potrebbe non avere un confine utile. Conservare il ruolo originale del contenuto.

**Uscita.** Prova documentata della provenienza di ciascun hit e del mancato hit in C4. Se manca un punto salvabile, proporre un marcatore esplicito a livello motore e fermare la crescita della taglia. Tenere separata questa eventuale modifica dal test del codice originale.

## P2 · Integrità e compatibilità

- Verificare byte per byte i campi persistenti del medesimo checkpoint prima e dopo la lettura, escludendo puntatori, padding e buffer non inizializzati. Distinguere dati derivati ricostruiti, lunghezze valide ed eventuale ultimo token da rieseguire. Controllare i primi 128 passi imposti contro C0 e un turno naturale.
- Variare il confine di un token prima, sopra e dopo un multiplo del blocco effettivo. Coprire tutti i residui modulo 4 per QSA. Ripetere i casi critici senza MTP e con MTP nello stesso profilo per coppia. Tracciare token pendenti, posizioni, rollback, bozze accettate e scartate.
- Cambiare un token a inizio, metà e fine. Verificare risalita al checkpoint precedente la divergenza. Provare ordine BA dopo AB, cambio template e revisione. Un prefisso precedente ancora valido è un successo ammesso.
- Usare esclusivamente copie sacrificabili per file troncato, alterato, formato incompatibile e scrittura interrotta. Provare anche identità modello e permessi diversi. Atteso rifiuto prima di pubblicare uno stato parziale. Se il motore da solo non copre tenant o permessi, imporre isolamento esterno prima di una prova multiagente.
- Con due lettori e uno scrittore simulati, verificare che una sostituzione non invalidi un lettore in uso e che una revoca impedisca nuovi accessi. Nessuna directory di produzione coinvolta.

**Uscita.** Zero accettazioni indebite e zero differenze dei dati persistenti attivi. Per i risultati numerici, nessuna divergenza inspiegata oltre il controllo ripetuto. Conservare il primo strato e passo anomalo. Un fallimento di isolamento ferma le prove condivise.

## P3 · Crescita del contesto

Modello di costo da verificare. K/V FP16 e indici grezzi FP32 per dodici strati più una testa MTP completa danno 13 × (2 × 2 × 256 × 2 + 128 × 4) = 33.280 byte/token. DeltaNet in FP32 richiede 108 MiB di ricorrenze e 4,21875 MiB di storia convoluzionale per checkpoint. Aggiungere PLE, metadati, ID, MTP pendente e allineamenti. Distinguere allocazione massima, pagine residenti e dimensione realmente serializzata.

| Finestra nominale | Righe a piena capacità, MiB | Stato e righe, MiB circa | Decisione prima di salire |
|---:|---:|---:|---|
| 4.096 | 130 | 242 | Misurare costo fisso e convenienza minima |
| 16.384 | 520 | 632 | Riutilizzare P1 e P2 quando equivalenti |
| 32.768 | 1.040 | 1.152 | Confrontare con misure pregresse a identica occupazione |
| 65.536 | 2.080 | 2.192 | Primo obiettivo prestazionale operativo |
| 131.072 | 4.160 | 4.272 | Controllare il limite disco totale di default di 4.096 MiB |
| 262.144 | 8.320 | 8.432 | Controllare lo store automatico fino a 8.192 MiB e il picco di copie |

Due serie. Prima, prompt identico breve con limiti configurati diversi per misurare la sola prenotazione. Poi, contesto configurato fisso se sostenibile e prefisso realmente crescente. Per la taglia massima riservare almeno 2.048 posizioni fra suffisso e uscita, più l'eventuale margine interno richiesto. Indicare il conteggio reale anziché presentare 260.096 token come 262.144 di input. Oltre il limite nativo considerare più finestre con fonti tracciate.

Per ogni taglia conservare C0, C2 e C3, ripetere C1/C4 quando cambiano comportamento o costi. Separare file già nella page cache e letture fisiche documentate tramite contatori, senza svuotare la cache globale del sistema. Confrontare I/O fisico, byte verificati, copia host, eventuali trasferimenti e primo passo. I due passaggi logici del lettore originale non implicano due accessi fisici.

**Arresto.** Se la previsione del picco supera il margine approvato, se compare swap, fallback CPU imprevisto, perdita del lock o impatto sul servizio, interrompere la sola prova e registrare il limite. Nessun aumento automatico dei budget. A 256K possono coesistere stato attivo, store e immagine di scrittura per oltre 24 GiB oltre a pesi e workspace.

## P4 · Decisione

Obiettivo provvisorio a 64K con almeno 90% del prompt riusato, dimezzamento della mediana del tempo al primo testo e calo di velocità visibile inferiore al 5% rispetto al controllo. Riferire anche casi peggiori e correttezza. Se fallisce, separare prefill evitabile, verifica, copia, primo passo e generazione interna. Se prevale il ragionamento successivo, misurare l'alternativa con fonti più corte. Se prevale il disco, valutare L2 prima di aggiungere hardware. Risultato finale per taglia con intervallo di convenienza, causa limitante e massimo contesto sostenibile osservato.
