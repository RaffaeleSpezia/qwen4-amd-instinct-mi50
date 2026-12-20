# M40-P0-AMMISSIONE · Quanto conviene spostare un esperto?

20 dicembre 2026, 22:56 CET. Il gate che valuta candidato e vittima con la stessa metrica riduce le promozioni preventive del 74% nella simulazione dei cinque prompt. I byte di **tutte** le promozioni calano dell’1,8% rispetto alla politica attuale e restano sopra il controllo con sola promozione ordinaria. Il confronto sul modello completo resta aperto.

## Stesse tracce, stesso spazio fisico

Qwen3.8-Flash-Next UD-Q4_K_XL, tracce MTP della MI50 con KV FP16 in RAM, contesto 262.144 e budget richiesto di 26 GiB. La simulazione parte dai 7.702–7.707 esperti effettivamente residenti dopo il prefill di ciascuna richiesta, per 22,41–22,47 GiB di pesi. Conserva posti e byte delle tre classi da 3.072.000, 3.584.000 e 3.993.600 byte. Il calcolo avviene sulla CPU. Nessun processo di inferenza è stato lanciato per questo step.

| Politica | Copie preventive | Miss netti evitati | GiB preventivi | MiB di promozioni per token confermato |
|---|---:|---:|---:|---:|
| Sole promozioni ordinarie | 0 | 0 | 0 | 30,63 |
| M40, politica attuale ricostruita | 1.593 | 7.109 | 4,65 | 31,61 |
| CPU, conteggi ed EMA | 959 | 2.888 | 3,24 | 32,05 |
| M40, gate simmetrico | 413 | 2.694 | 1,35 | 31,04 |
| M40, gate con protezione temporanea | 413 | 2.715 | 1,35 | 31,02 |
| M40, gate con quota volatile | 106 | 728 | 0,33 | 30,74 |

Cinque prompt, 2.156 token confermati. Ogni miss distinto conta una coppia strato/esperto richiesta dalla RAM in un frame di verifica. Il saldo comprende anche i miss aggiunti dalle espulsioni. I MiB includono promozioni ordinarie e preventive. Lo staging degli esperti serviti dalla RAM è contabilizzato separatamente in byte logici nel JSON. Il traffico fisico PCIe e l’overlap richiedono misure hardware.

- Fra le vittime osservabili per 16 frame si verifica un nuovo miss per 340 su 1.439 con la politica attuale, 222 su 920 con la CPU e 49 su 393 con il gate simmetrico. Il precedente dato 406 su 430 seguiva la vittima fino alla successiva promozione o al termine del turno, su un’altra serie.
- A parità di limite di due copie per piano e di tetto in byte, neutralizzando il costo del worker, il saldo sui cinque prompt è 1.597 miss evitati con la politica attuale, 854 con la CPU e 1.088 con il gate simmetrico. Le copie effettive sono rispettivamente 269, 276 e 276.
- Sui due prompt esclusi dalla calibrazione, 245 token confermati, la politica attuale evita 1.238 miss, la CPU 300 e il gate simmetrico 405. Le promozioni costano rispettivamente 38,90, 38,78 e 38,24 MiB/token, a fronte di 36,67 con la sola promozione ordinaria.
- Nel cambio di argomento simulato archivio → battello → archivio il gate evita 317, 110 e 412 miss rispetto al controllo. Si conserva la collocazione tra le tre richieste, con prefill separati. Portando il ritardo simulato di pubblicazione delle copie da 12,63 al p95 storico di 240,76 ms, il saldo del gate sui cinque prompt scende da 2.694 a 1.042.
- Il forward CPU in FP32 ricostruisce tutti i 192 candidati registrati in ciascuno dei 328 piani M40, con scarto massimo sugli score registrati di 4,1 × 10⁻⁸. Gli score dei residenti sono ricalcolati. Tagliando la traccia dopo 24 frame, tutte e sei le politiche conservano esattamente le decisioni già prese sul prefisso controllato.

## Decisione

Conservare il replay e confrontare CPU e M40 sul modello completo. Il vantaggio della rete rispetto alla CPU dipende dal budget di copie e dal ritardo. Il simulatore sottostima l’hit HBM osservato con il controllo di 0,47–4,32 punti percentuali sui sette casi. Le tracce mantengono fissi routing e token. Mediana, minimo e aggregata dei token/s visibili, qualità delle risposte e tempo alla risposta corretta restano da misurare sul banco.

Il prossimo controllo hardware già in programma riguarda la stabilità numerica del prefill. Nella successiva fase M40 si confronteranno sulla stessa baseline verificata le promozioni ordinarie, il selettore CPU, la sola previsione M40, l’ammissione M40 attuale e il gate simmetrico. La protezione temporanea ha già una serie hardware archiviata. Un altro confronto dedicato ha senso se isola un effetto nuovo. Strata resta sospeso.

Il [protocollo](PROTOCOLLO.md) descrive condizioni, oracoli, controlli e metriche. Il risultato JSON comprende dati per prompt, sensibilità, hash delle catture e dei quattro script. Per rigenerarlo servono le catture del banco e i pesi originali del predittore.
