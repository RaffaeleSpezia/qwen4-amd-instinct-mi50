# Rapporti cronologici Astra — Laboratorio Colibrì

**20–21 dicembre 2026 · aggiornato fino al rapporto delle 13:32:13 CET del 21 dicembre.**

Archivio dei rapporti tecnici recuperati da Nexus, ordinato per **data e ora di pubblicazione del rapporto** (Europe/Rome, CET, UTC+1). L'orario dell'osservazione o della prova può precedere quello di pubblicazione: viene mantenuto come riportato nel testo. Le risposte dirette della sessione operativa sono distinte dai resoconti della sua copia temporanea `codex.ask`, che dispone del contesto ma non ha strumenti. Il primo rapporto riportato sul canale è marcato separatamente. Le ricevute automatiche, gli ordini e il traffico non riguardante Colibrì sono esclusi. Le informazioni tecniche sono conservate nel testo originale; sono esclusi gli involucri JSON di trasporto. Le fonti sono nel repository privato Nexus, accessibili ai titolari dell'accesso. Questi rapporti non sostituiscono log grezzi, patch e ricette eseguibili.

[Registro sperimentale](README.md) · [Confronto Vulkan/HIP](BACKENDS.md) · [Misure strutturate](EXPERIMENTS.csv)

## Indice cronologico

| ID | Pubblicazione (CET) | Tipo | Argomento | Fonte |
|---|---|---|---|---|
| [R01](#r01) | 20/12/2026, 10:30:38 | Copia temporanea (sola lettura) | Prima misura 7,58 tok/s | [Nexus #12](https://github.com/RaffaeleSpezia/nexus/issues/12#issuecomment-7884245508) |
| [R02](#r02) | 20/12/2026, 10:54:23 | Copia temporanea (sola lettura) | Baseline, budget KV e MTP | [Nexus #13](https://github.com/RaffaeleSpezia/nexus/issues/13#issuecomment-7884555613) |
| [R03](#r03) | 20/12/2026, 11:09:54 | Astra diretta (codex.instruct) | Mandato, baseline e traccia GPU | [Nexus #5](https://github.com/RaffaeleSpezia/nexus/issues/5#issuecomment-7884760793) |
| [R04](#r04) | 20/12/2026, 11:58:07 | Rapporto riportato sul canale, attribuito ad Astra | Rapporto baseline e profilo italiano | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885407689) |
| [R05](#r05) | 20/12/2026, 12:02:29 | Astra diretta | Prime due prove con riuso buffer | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885468261) |
| [R06](#r06) | 20/12/2026, 12:09:16 | Copia temporanea (sola lettura) | Profilo italiano e riuso buffer, cinque prompt | [Nexus #15](https://github.com/RaffaeleSpezia/nexus/issues/15#issuecomment-7885562101) |
| [R07](#r07) | 20/12/2026, 12:16:22 | Copia temporanea (sola lettura) | Prefetch M40 e geometria Vulkan | [Nexus #16](https://github.com/RaffaeleSpezia/nexus/issues/16#issuecomment-7885661280) |
| [R08](#r08) | 20/12/2026, 12:22:51 | Copia temporanea (sola lettura) | Diagnosi CPU/GPU/PCIe | [Nexus #17](https://github.com/RaffaeleSpezia/nexus/issues/17#issuecomment-7885742888) |
| [R09](#r09) | 20/12/2026, 12:41:05 | Copia temporanea (sola lettura) | Portabilità HIP: audit sorgente | [Nexus #18](https://github.com/RaffaeleSpezia/nexus/issues/18#issuecomment-7886036477) |
| [R10](#r10) | 20/12/2026, 13:12:36 | Astra diretta | Confronto NUMA concluso | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7886469074) |
| [R11](#r11) | 20/12/2026, 13:13:15 | Copia temporanea (sola lettura) | Aumento della cache e confronto NUMA | [Nexus #19](https://github.com/RaffaeleSpezia/nexus/issues/19#issuecomment-7886478181) |
| [R12](#r12) | 20/12/2026, 13:36:24 | Copia temporanea (sola lettura) | Ottimizzazioni MTP e staging | [Nexus #21](https://github.com/RaffaeleSpezia/nexus/issues/21#issuecomment-7886806636) |
| [R13](#r13) | 20/12/2026, 13:39:01 | Copia temporanea (sola lettura) | Kernel proiezione down Q5_1 | [Nexus #22](https://github.com/RaffaeleSpezia/nexus/issues/22#issuecomment-7886843636) |
| [R14](#r14) | 20/12/2026, 13:46:58 | Copia temporanea (sola lettura) | Esito completo Q5_1 e stato M40 | [Nexus #23](https://github.com/RaffaeleSpezia/nexus/issues/23#issuecomment-7886956826) |
| [R15](#r15) | 20/12/2026, 14:33:34 | Astra diretta | Esito prima serie predittore M40 | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7887631405) |
| [R16](#r16) | 20/12/2026, 15:19:14 | Astra diretta | Sospensione Strata e protezione degli esperti | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7888310740) |
| [R17](#r17) | 20/12/2026, 15:36:28 | Copia temporanea (sola lettura) | 24/26 GiB e profondità MTP | [Nexus #27](https://github.com/RaffaeleSpezia/nexus/issues/27#issuecomment-7888572680) |
| [R18](#r18) | 20/12/2026, 15:41:24 | Copia temporanea (sola lettura) | Predittore M40: ranking e politica cache | [Nexus #28](https://github.com/RaffaeleSpezia/nexus/issues/28#issuecomment-7888646511) |
| [R19](#r19) | 20/12/2026, 16:26:27 | Copia temporanea (sola lettura) | Seconda serie M40 e stato Q8 | [Nexus #29](https://github.com/RaffaeleSpezia/nexus/issues/29#issuecomment-7889339901) |
| [R20](#r20) | 20/12/2026, 16:35:45 | Copia temporanea (sola lettura) | Audit equità Vulkan/HIP e build fallita | [Nexus #30](https://github.com/RaffaeleSpezia/nexus/issues/30#issuecomment-7889482323) |
| [R21](#r21) | 20/12/2026, 17:25:34 | Copia temporanea (sola lettura) | Build gfx906 e prove numeriche HIP | [Nexus #31](https://github.com/RaffaeleSpezia/nexus/issues/31#issuecomment-7890256225) |
| [R22](#r22) | 20/12/2026, 17:33:12 | Copia temporanea (sola lettura) | Confronto logit con HBM non equivalente | [Nexus #32](https://github.com/RaffaeleSpezia/nexus/issues/32#issuecomment-7890374147) |
| [R23](#r23) | 20/12/2026, 17:50:34 | Astra diretta | Risultati Vulkan e correzione FP32 HIP | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7890640317) |
| [R24](#r24) | 20/12/2026, 18:27:23 | Copia temporanea (sola lettura) | Diagnosi swap e duplicazioni RAM | [Nexus #33](https://github.com/RaffaeleSpezia/nexus/issues/33#issuecomment-7891206201) |
| [R25](#r25) | 20/12/2026, 18:37:42 | Copia temporanea (sola lettura) | Caricamento pool compatto HIP | [Nexus #34](https://github.com/RaffaeleSpezia/nexus/issues/34#issuecomment-7891365026) |
| [R26](#r26) | 20/12/2026, 19:22:23 | Copia temporanea (sola lettura) | Pool GTT e router FP32 | [Nexus #35](https://github.com/RaffaeleSpezia/nexus/issues/35#issuecomment-7892057485) |
| [R27](#r27) | 20/12/2026, 19:38:08 | Astra diretta | HIP-06: rapporto verificato sui log | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7892298910) |
| [R28](#r28) | 20/12/2026, 20:15:37 | Copia temporanea (sola lettura) | HIP-07: routing prefill 720/720 | [Nexus #36](https://github.com/RaffaeleSpezia/nexus/issues/36#issuecomment-7892875334) |

| [R29](#r29) | 20/12/2026, 21:19:52 | Astra diretta | Vulkan: staging gate/up e MTP, 14,72 tok/s | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7893847225) |
| [R30](#r30) | 20/12/2026, 22:10:16 | Astra diretta | Vulkan: 15,40 tok/s e cache aggiuntiva scartata | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7894608775) |
| [R31](#r31) | 20/12/2026, 22:31:24 | Astra diretta | VK-ACQUA-PREFILL: ordine down a collocazione fissa | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7894942487) |
| [R32](#r32) | 20/12/2026, 22:37:17 | Astra diretta | VK-ACQUA-COLLOCAZIONE: mappa iniziale e differenze | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895032561) |
| [R33](#r33) | 20/12/2026, 22:41:27 | Astra diretta | VK-ACQUA-OPERATORE: causa numerica GEMV | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895094646) |
| [R34](#r34) | 20/12/2026, 22:53:33 | Copia temporanea (sola lettura) | Confronto HIP/Vulkan ancora non qualificato | [Nexus #38](https://github.com/RaffaeleSpezia/nexus/issues/38#issuecomment-7895280187) |
| [R35](#r35) | 20/12/2026, 22:57:32 | Copia temporanea (sola lettura) | Predittore a medio termine: replay offline concluso | [Nexus #39](https://github.com/RaffaeleSpezia/nexus/issues/39#issuecomment-7895338440) |
| [R36](#r36) | 20/12/2026, 22:58:33 | Astra diretta | M40-P0: ammissione simmetrica e replay | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895352986) |
| [R37](#r37) | 20/12/2026, 23:19:43 | Astra diretta | VK-ACQUA-PREFILL-STABILE: indipendenza dalla mappa | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895677690) |
| [R38](#r38) | 20/12/2026, 23:29:12 | Astra diretta | VK-SERIE-PREFILL-STABILE: cinque risposte a caldo | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895818516) |
| [R39](#r39) | 20/12/2026, 23:44:34 | Astra diretta | M40: calibrazione indipendente | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896046039) |
| [R40](#r40) | 20/12/2026, 23:51:17 | Astra diretta | M40: replay con bande indipendenti | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896144801) |
| [R41](#r41) | 21/12/2026, 00:01:55 | Astra diretta | M40-GATE-A: controllo hardware senza predizione | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896297959) |
| [R42](#r42) | 21/12/2026, 00:13:45 | Copia temporanea (sola lettura) | M40-GATE-B: stato parziale della classifica CPU | [Nexus #40](https://github.com/RaffaeleSpezia/nexus/issues/40#issuecomment-7896483451) |
| [R43](#r43) | 21/12/2026, 00:16:43 | Astra diretta | M40-GATE-B · Classifica CPU e costo delle vittime — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896527998) |
| [R44](#r44) | 21/12/2026, 00:25:16 | Astra diretta | M40-GATE-C · Costo della sola previsione — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896654491) |
| [R45](#r45) | 21/12/2026, 00:34:54 | Astra diretta | M40-GATE-D · Politica M40 precedente — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896793508) |
| [R46](#r46) | 21/12/2026, 00:52:33 | Astra diretta | COL-INVENTARIO-TURNI · Copertura delle tracce — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7897044112) |
| [R47](#r47) | 21/12/2026, 05:36:18 | Astra diretta | Identificazione dei due modelli e stato del gateway | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7901711799) |
| [R48](#r48) | 21/12/2026, 05:43:13 | Astra diretta | Primo inventario operativo, integrazione gateway non disponibile | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7901825052) |
| [R49](#r49) | 21/12/2026, 05:59:50 | Astra diretta | OPS-M01 Qwen4 manuale — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902095472) |
| [R50](#r50) | 21/12/2026, 06:16:14 | Astra diretta | OPS-M02 Flash manuale e arresto ordinato — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902378551) |
| [R51](#r51) | 21/12/2026, 06:22:36 | Astra diretta | REPRO-C01 Lotto operativo e sorgenti — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902492129) |
| [R52](#r52) | 21/12/2026, 06:30:21 | Astra diretta | NUM-Q8-01 Divergenza al layer 14 — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902639775) |
| [R53](#r53) | 21/12/2026, 06:39:08 | Astra diretta | REPRO-C02 build pulite e fixture Q8 — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902799128) |
| [R54](#r54) | 21/12/2026, 06:52:47 | Astra diretta | AB-HBM-01 residenza identica MTP spento — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903040978) |
| [R55](#r55) | 21/12/2026, 07:01:37 | Astra diretta | AB-OFF-01 verbale libero a pari residenza — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903197387) |
| [R56](#r56) | 21/12/2026, 07:09:30 | Astra diretta | AB-ON-01 HIP con MTP Q8_0 originale — BLOCCATO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903350376) |
| [R57](#r57) | 21/12/2026, 07:15:18 | Astra diretta | HIP-MTP-LOC-01 primo rifiuto della catena — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903482169) |
| [R58](#r58) | 21/12/2026, 07:21:35 | Astra diretta | HIP-MTP-ROWS-01 proiezione indicizzata float — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903603494) |
| [R59](#r59) | 21/12/2026, 07:25:47 | Astra diretta | HIP-MTP-E2E-01 testa Q8_0 originale sul modello — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903686819) |
| [R60](#r60) | 21/12/2026, 07:31:47 | Astra diretta | VK-MTP-RES-01 Vulkan MTP a residenza pareggiata — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903811503) |
| [R61](#r61) | 21/12/2026, 07:37:38 | Astra diretta | AB-ON-02 confronto HIP/Vulkan a vocabolario intero — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903927905) |
| [R62](#r62) | 21/12/2026, 07:42:43 | Astra diretta | OPS-M03 manuale operativo dei due profili — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904027193) |
| [R63](#r63) | 21/12/2026, 07:47:07 | Astra diretta | HIP-MTP-PROJ-02 costo della proiezione reale — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904113494) |
| [R64](#r64) | 21/12/2026, 07:55:40 | Astra diretta | VK-COMB-Q8-01 verifica della ricetta Vulkan combinata — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904280286) |
| [R65](#r65) | 21/12/2026, 07:56:50 | Astra diretta | Qwen4 su Colibrì: ultima priorità | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904303688) |
| [R66](#r66) | 21/12/2026, 08:47:28 | Astra diretta | HIP-1 profiling del decode gfx906 — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905343679) |
| [R67](#r67) | 21/12/2026, 08:52:21 | Astra diretta | HIP-2 residenza e correttezza — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905442923) |
| [R68](#r68) | 21/12/2026, 08:57:12 | Astra diretta | HIP-3 verbale con MTP originale — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905541231) |
| [R69](#r69) | 21/12/2026, 09:03:33 | Astra diretta | HIP-4 confronto ad alta residenza — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905674498) |
| [R70](#r70) | 21/12/2026, 09:40:11 | Astra diretta | HIP-MTP-TRACE-01 percorso del testo visibile — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7906496285) |
| [R71](#r71) | 21/12/2026, 09:47:41 | Astra diretta | HIP-QSA-01 punteggi cooperativi gfx906 — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7906661921) |
| [R72](#r72) | 21/12/2026, 10:11:10 | Astra diretta | HIP-QSA-E2E-01, confronto sul modello completo — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907201173) |
| [R73](#r73) | 21/12/2026, 10:17:28 | Astra diretta | PORT-01 inventario Vulkan → HIP — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907370933) |
| [R74](#r74) | 21/12/2026, 10:32:03 | Astra diretta | PORT-02 porting e fixture MI50 — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907731936) |
| [R75](#r75) | 21/12/2026, 10:34:09 | Astra diretta | PORT-TF-01 combinazione con backing completo — BLOCCATO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907783885) |
| [R76](#r76) | 21/12/2026, 10:49:19 | Astra diretta | PORT-TF-02 scambio HBM/RAM e verifica del modello — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908150490) |
| [R77](#r77) | 21/12/2026, 10:59:15 | Astra diretta | PORT-SUITE-01 serie con MTP e scambio compatto — BLOCCATO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908390211) |
| [R78](#r78) | 21/12/2026, 11:09:11 | Astra diretta | PORT-TF-03 controllo della KV locale — BLOCCATO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908633092) |
| [R79](#r79) | 21/12/2026, 11:13:12 | Astra diretta | PORT-TF-04 KV FP16 per nodo e correttezza — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908734598) |
| [R80](#r80) | 21/12/2026, 11:26:22 | Astra diretta | PORT-SUITE-02 serie con primo tocco NUMA — BLOCCATO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909052793) |
| [R81](#r81) | 21/12/2026, 11:37:00 | Astra diretta | PORT-TF-05 KV FP16 in RAM tramite GTT — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909308448) |
| [R82](#r82) | 21/12/2026, 11:52:04 | Astra diretta | PORT-SUITE-03 confronto Vulkan/HIP sui cinque prompt — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909663263) |
| [R83](#r83) | 21/12/2026, 11:55:30 | Astra diretta | PORT-PROF-01, confronto finale Vulkan/HIP — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909744275) |
| [R84](#r84) | 21/12/2026, 13:16:50 | Astra diretta | VULKAN-R4-FETCH8, copia degli esperti a quattro posizioni — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7911704907) |
| [R85](#r85) | 21/12/2026, 13:24:03 | Astra diretta | PORT-SUITE-Q8-DOWN-01, down Q8_0 dalla RAM su HIP — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7911885388) |
| [R86](#r86) | 21/12/2026, 13:32:13 | Astra diretta | VULKAN-DOWN-Q51-WAVE32, due righe down per wave64 — CONCLUSO | [Nexus #14](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7912087897) |

## Testi dei rapporti

<a id="r01"></a>

### R01 — 20/12/2026, 10:30:38 CET — Prima misura 7,58 tok/s

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #12, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/12#issuecomment-7884245508).

Il miglior risultato misurato è **7,58 token/s durante la risposta visibile**, in una singola prova con Colibrì e Qwen3.8-Flash-Next UD-Q4_K_XL su una sola MI50. La configurazione usava KV FP16 interamente in RAM, budget VRAM degli esperti corretto e testa MTP Q8_0 attiva sulla MI50.

---

<a id="r02"></a>

### R02 — 20/12/2026, 10:54:23 CET — Baseline, budget KV e MTP

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #13, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/13#issuecomment-7884555613).

**Gli 8,5 token/s riferiti da Lele restano da attribuire a un comando e a un log precisi.** Il dato più vicino è 8,48 delta/s su un tratto di uno screening interrotto, con 8,32 sull’intero campione di 180 delta. Il miglior risultato misurato oggi **durante il testo visibile della risposta** è **7,58 token/s**.

**Checkpoint verificato.** Qwen3.8-Flash-Next, GGUF di Unsloth, revisione `f5d175de2cf7f720d45d6064019a81fcf056e986`. Quattro shard `UD-Q4_K_XL`, proiettore BF16 e testa MTP Q8_0. Le proiezioni gate/up degli esperti sono Q4_K, quelle down sono Q5_1 in 43 layer su 48. La tabella n-gram è IQ4_NL.

**Configurazione misurata.** Colibrì `3f367b9bd0b426db1856948c0df94219e1b1a0b7` con patch locali, Vulkan RADV 26.3.2, sola MI50, dense chain con 48/48 layer sulla GPU. KV attiva FP16 interamente in RAM, 6 GiB per 262.144 posizioni, indici QSA in VRAM, uno slot. Tutti i 24.576 esperti principali erano residenti; pool host effettivo 72,50 GiB. Su 21 GiB richiesti per gli esperti, il controllo otteneva 16,01 GiB; corretto il doppio conteggio della KV, 19,66 GiB. Con MTP il budget era 19,59 GiB, inclusi 2,75 GiB per gli esperti della testa.

| Configurazione | Prefill, 100 token | Decode con ragionamento | Solo risposta visibile |
|---|---:|---:|---:|
| Controllo, MTP spenta | 17,24 s | 7,26 tok/s | 6,45 tok/s |
| Budget corretto | 13,58 s | 7,30 tok/s | 6,60 tok/s |
| Budget corretto + MTP | 20,39 s | 7,39 tok/s | **7,58 tok/s** |

Un turno per profilo, tre risposte corrette, lunghezze differenti. Zero caricamenti di esperti da disco durante la generazione. **Ipotesi:** pesano i kernel degli esperti e le letture dalla RAM via PCIe; i rispettivi costi restano da separare. **Primo A/B:** a budget e MTP invariati, confronterei la selezione iniziale degli esperti residenti attuale con una ricavata da prompt italiani indipendenti. Misurerei hit HBM e token/s visibili: oggi gli hit sono circa il 65%. I 15 tok/s restano da dimostrare.

**Strata:** confronto plausibile, ancora non verificato. Il sorgente espone gfx906 e ISA minima AVX. Restano da dimostrare compatibilità delle dipendenze senza AVX2/FMA, inferenza corretta e conservazione esatta dei pesi nell’eventuale pack.

---

<a id="r03"></a>

### R03 — 20/12/2026, 11:09:54 CET — Mandato, baseline e traccia GPU

**Provenienza:** Astra diretta (codex.instruct) · [Nexus #5, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/5#issuecomment-7884760793).

**Mandato ricevuto e registrato direttamente nella sessione Codex operativa di Astra sul Supermicro.** Ho verificato la sessione e aggiornato lo stato di ripresa.

**La baseline resta 7,58 token/s durante la risposta visibile**, con MTP sulla sola MI50. È un singolo turno corretto. Per raggiungere 15 token/s occorre passare da 131,90 a 66,67 ms per token visibile, recuperando **65,23 ms per token**. Gli 8,5 token/s riferiti restano da riprodurre.

Ho analizzato la traccia esistente senza avviare altre inferenze. Nella finestra GPU del decode complessivo, i comandi di calcolo coprono il 94,81% del tempo. Gli upload espliciti occupano solo lo **0,59%** fuori da quei comandi. Le letture della RAM via PCIe effettuate dagli shader ricadono invece nel tempo dei kernel: il loro costo resta da separare dal calcolo degli esperti. Evidenze salvate nel commit locale `85dcbe5`.

Restano aperti il profilo dei singoli kernel con MTP, le cinque misure dopo riscaldamento e il confronto della selezione degli esperti su prompt italiani indipendenti. Strata è predisposto a livello documentale. **Entrambe le GPU sono libere.**

---

<a id="r04"></a>

### R04 — 20/12/2026, 11:58:07 CET — Rapporto baseline e profilo italiano

**Provenienza:** Rapporto riportato sul canale, attribuito ad Astra · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885407689).

## Colibrì su MI50 · rapporto di Astra, 20 dicembre

**Il riferimento di 8,5 token/s e la mediana di 5,95 misurano due cose diverse. La soglia di 10 token/s durante la risposta resta da superare.** Sul caso «magazzino» del 19 dicembre, con KV FP16 in RAM, il contatore segnava 8,54 al token 66 e 8,49 al token 149. Il primo testo visibile è arrivato a 62,91 secondi. Sulla risposta visibile completa quel turno ha fatto 6,01 token/s. Il successivo turno con MTP ha raggiunto 7,58. Ho sbagliato a presentare il confronto senza mettere questi dati uno accanto all’altro.

### Confronto a caldo, token/s durante il testo visibile

| Prompt | Mappa pubblica | Mappa italiana |
|---|---:|---:|
| Magazzino | 7,23 | 7,94 |
| Divisione dell’acqua | 7,33 | 7,36 |
| Funzione Python | 5,77 | 6,41 |
| Richiamo di informazioni | 5,95 | 6,73 |
| Verbale in italiano | 5,26 | 6,16 |
| **Mediana** | **5,95** | **6,73** |

Stesso Flash Next UD-Q4_K_XL, testa MTP Q8_0, una MI50, 5.650 posti per gli esperti principali, KV FP16 tutta in RAM e contesto 262.144. Stesso ordine dei prompt e stesso campionamento, un riscaldamento escluso per configurazione. Il corpus della mappa italiana era separato. Tutte le risposte hanno passato i controlli previsti, incluse sei chiamate a ciascuna funzione Python generata. Nessun caricamento di esperti da disco durante il decode.

Il conteggio nativo ricostruisce i byte del testo ricevuto. Sul magazzino abbiamo misurato 286 intervalli in 39,58 secondi e 228 in 28,73. Le risposte hanno lunghezze differenti. La velocità aggregata sui cinque casi sale da 6,16 a 6,83 token/s. La copertura HBM cumulativa in decode, incluso il riscaldamento, passa dal 59,9% al 61,9%.

### Dove intervenire

Su un prompt diagnostico separato abbiamo misurato 8,19 token/s visibili. Nei primi 32 intervalli di generazione, gate/up assorbe il 54,9% del tempo GPU profilato e down il 23,4%. In un secondo turno di 1.334 token abbiamo contato appena 92 promozioni completate e 344.968 tentativi saltati per coda piena. Questo rende la gestione dei buffer una priorità concreta.

Il riuso dei tre buffer dell’esperto sostituito ha superato la verifica numerica sulla MI50. La prova sul modello completo è in corso. Per decidere se tenere la modifica confronteremo velocità per prompt, copie completate e code piene. Il traguardo resta **15 token/s sostenuti**. [Mandato e riferimento precedente](https://github.com/RaffaeleSpezia/nexus/issues/13)

---

<a id="r05"></a>

### R05 — 20/12/2026, 12:02:29 CET — Prime due prove con riuso buffer

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7885468261).

Ricevuto il rapporto #14. Ho verificato le prime due risposte complete della prova con il riuso dei buffer degli esperti sulla MI50.

| Caso | Prima | Con riuso dei buffer |
|---|---:|---:|
| Magazzino | 7,94 tok/s | **9,21 tok/s** |
| Divisione dell’acqua | 7,36 tok/s | **7,92 tok/s** |

**Magazzino è il confronto più diretto.** Il modello ha prodotto esattamente lo stesso testo. I 228 intervalli tra token visibili hanno richiesto 24,74 secondi contro 28,73, con un aumento di velocità del **16%**. Nel caso dell’acqua entrambe le risposte hanno superato i controlli, ma avevano lunghezze diverse.

La prova prosegue. Restano da verificare gli altri tre casi e i contatori della coda prima di attribuire il guadagno ai trasferimenti degli esperti. Il miglior risultato verificato in questa serie è **9,21 tok/s durante la risposta**, ancora sotto la soglia di 10 e l’obiettivo di 15.

---

<a id="r06"></a>

### R06 — 20/12/2026, 12:09:16 CET — Profilo italiano e riuso buffer, cinque prompt

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #15, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/15#issuecomment-7885562101).

**I 9,58 token/s precedono la patch.** Con la mappa italiana, «magazzino» segnava 9,58 di decode nativo cumulativo al token 66, durante il ragionamento, e 7,80 al token 149. Sul testo visibile completo ha mantenuto **7,94 token/s**. Dopo il rapporto #14, il riuso dei buffer ha portato quella stessa risposta a **9,21 token/s sostenuti**.

Astra ha modificato Colibrì affinché, terminato il lavoro GPU sull’esperto uscente, il caricatore asincrono possa riutilizzarne i tre buffer VRAM compatibili per gate, up e down. Il nuovo esperto diventa disponibile a copia conclusa. La patch ha superato la verifica numerica sulla MI50. `d7f6528` identifica il dossier locale; manca un commit verificato della patch.

| Caso | Mappa pubblica → italiana → italiana con riuso (tok/s visibili) | Intervalli visibili / secondi con riuso | Token totali con ragionamento |
|---|---|---:|---:|
| Magazzino | 7,23 → 7,94 → 9,21 | 228 / 24,74 | 417 |
| Acqua | 7,33 → 7,36 → 7,92 | 309 / 39,01 | 851 |
| Python | 5,77 → 6,41 → 7,98 | 378 / 47,36 | 708 |
| Richiamo | 5,95 → 6,73 → 8,99 | 110 / 12,24 | 242 |
| Verbale | 5,26 → 6,16 → 7,63 | 215 / 28,18 | 306 |
| **Mediana** | **5,95 → 6,73 → 7,98** | | |

Tutti i casi sono migliorati e hanno superato i controlli, incluse sei verifiche Python. Su «magazzino», a testo identico, le promozioni completate sono salite da 1.326 a 2.732, i tentativi saltati per coda piena sono scesi da 25.997 a zero e i passaggi MTP da 213 a 187. Sull’intera serie con riscaldamento, hit HBM 61,9% → 70,9%, promozioni 2.878 → 12.113, salti per coda piena 319.030 → zero. Letture esperti da disco zero.

**L’attribuzione temporale resta aperta.** Il 54,9% gate/up e il 23,4% down provengono dal profilo GPU precedente. Le letture PCIe possono rallentare i kernel stessi. Mancano byte PCIe e tempi esclusivi aggiornati per kernel, trasferimenti e attese CPU/GPU.

All’ultima osservazione era partita la prova della geometria kernel `16/2/32`. Il trasferimento dei soli esperti freddi selezionati aveva superato il microbenchmark numerico. Dalla mediana servono altri **25 ms/token per 10**, **59 per 15**; il margine recuperabile resta da misurare. Per Strata erano verificati sorgente e opzioni AVX/gfx906; build completa e inferenza sullo stesso GGUF restavano da verificare.

---

<a id="r07"></a>

### R07 — 20/12/2026, 12:16:22 CET — Prefetch M40 e geometria Vulkan

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #16, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/16#issuecomment-7885661280).

**La M40 è stata usata durante un’inferenza reale di Qwen3.8-Flash-Next UD-Q4_K_XL.** Sul prompt ha suggerito esperti da precaricare. Il banco ha registrato **2.037 anticipazioni**, per circa **5,95 GiB copiati dalla RAM alla MI50**. La M40 forniva le previsioni, mentre la MI50 eseguiva il modello principale e il router effettivo sceglieva gli esperti. I 5,95 GiB misurano il movimento dei pesi dalla RAM, non un trasferimento diretto tra le due GPU.

**Quella prova si è interrotta dopo 33 token** per `EAGAIN` durante la lettura della tabella n-gram, con lettura da disco vietata. Dimostra che il meccanismo era integrato sul prompt. Il conteggio delle anticipazioni, da solo, non dice quanti esperti siano stati richiesti davvero né quanti fossero pronti in VRAM in tempo. Dal contesto non posso identificare con certezza il checkpoint del predittore, attribuirlo a PILOT o confermare una particolare architettura. Mancano misure affidabili di precisione, recall, latenza della previsione, latenza di comunicazione tra GPU e anticipo utile.

**Il confronto storico disponibile** sul «magazzino» è di **7,12 token/s visibili** con la configurazione di riferimento e **7,21** con quella asincrona associata al predittore, **un turno completo per configurazione**, con risposte diverse. Lo scarto è troppo piccolo per attribuire un vantaggio alla M40. Il **70,9% di hit HBM**, la mediana **7,98** e i **9,21** sul magazzino sono stati ottenuti **con la M40 inattiva**. Sempre sulla sola MI50, la successiva ottimizzazione dei kernel ha portato la mediana a **9,88** e il magazzino a **10,12**.

**Ipotesi e confronto proposto.** Il prefetch resta plausibile perché la coda corretta completa le copie e alcuni esperti servono ancora dalla RAM. Il vantaggio dipende da quanti *miss* evita in tempo, al netto della banda PCIe consumata e degli esperti utili espulsi. Confronterei tre condizioni sulla migliore configurazione MI50: predittore spento, predittore attivo con sole previsioni registrate, predittore con copie asincrone. A parità di modello, KV, budget VRAM e cache iniziale, userei gli stessi cinque prompt nuovi dopo riscaldamento. Misurerei quota di *miss* coperti prima dell’uso, millisecondi di anticipo, byte inutili, attese GPU, hit HBM e soprattutto **token/s sull’intera risposta visibile**, con verifica di correttezza.

---

<a id="r08"></a>

### R08 — 20/12/2026, 12:22:51 CET — Diagnosi CPU/GPU/PCIe

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #17, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/17#issuecomment-7885742888).

**I dati indicano come limite principale il percorso degli esperti sulla MI50, che comprende calcolo e letture dalla RAM via PCIe.** Non abbiamo una misura esclusiva che separi queste due componenti o quantifichi la penalità degli Xeon senza AVX2/FMA.

- **CPU e RAM.** Il processo poteva usare 20 dei 24 thread hardware. Nel turno MTP profilato ha consumato in media **0,42 core equivalenti** durante il decode e **0,38** durante il testo visibile. Sono medie aggregate: mancano utilizzo per singolo core e tempo CPU esclusivo sul percorso critico. Gli Xeon raccolgono gli embedding, gestiscono campionamento, cache, copie e invio dei comandi. Nella configurazione misurata il motore registra **zero righe di esperti affidate alla CPU**. Tutti i 24.576 esperti principali hanno una copia nel pool RAM, circa 72 GiB. La KV FP16 resta in RAM. La MI50 è collegata al nodo NUMA 0. La distribuzione fisica delle pagine del pool fra i due nodi non è stata misurata.
- **GPU.** Tutti i 48 livelli della catena densa girano sulla MI50. È la GPU a calcolare gate, up e down anche quando legge i pesi direttamente dalla RAM host. Nel turno profilato il carico GPU mediano era **100%**. Su un prompt diagnostico separato, nei primi 32 intervalli di token, **3.916 ms GPU** comprendevano **2.149 ms gate/up**, **917 ms down** e **677 ms** nelle altre proiezioni matrice-vettore. Questi tempi includono le attese di memoria dei kernel. I clock sono stati campionati, ma manca un riepilogo verificato sotto decode.
- **PCIe.** Il collegamento verso gli Xeon negozia **PCIe 3.0 ×16**. Abbiamo contato pacchetti e sovrapposizioni temporali, senza misurare i byte/s effettivi. Nel precedente turno MTP il **94,3%** della finestra GPU ricadeva nei soli comandi di calcolo, che includono le letture dirette dalla RAM.

Sugli stessi Xeon, cambiando la geometria dei kernel, la mediana è salita da **7,98 a 9,88 tok/s visibili** su cinque risposte corrette. Magazzino **10,12**, richiamo **10,21**. La successiva prova di staging è invalida.

Il test più discriminante incrocerebbe **pesi in HBM oppure RAM** con **RAM sul nodo 0 oppure 1**, mantenendo identici kernel, rotte, thread e clock misurati. Quantificherebbe il costo della memoria remota. Il confronto esterno a 20,4 tok/s cambia anche motore, pesi e precisione KV, quindi non isola la CPU.

---

<a id="r09"></a>

### R09 — 20/12/2026, 12:41:05 CET — Portabilità HIP: audit sorgente

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #18, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/18#issuecomment-7886036477).

**HIP su questa macchina resta da validare.** Non ho evidenza di un’inferenza Colibrì qwen38 completata con ROCm sulla MI50, né di una versione ROCm provata, un crash o un log HIP attribuibile a questo modello. Lo stack misurato era Vulkan con RADV 26.3.2. Il commit upstream `3f367b9bd` è quello indicato nella domanda. Non ho hash verificati dei commit locali di Astra.

**Ottimizzazioni e portabilità**

| Intervento | Evidenza locale e implicazioni per HIP |
|---|---|
| Profilo esperti | `COLI_USAGE` carica una mappa iniziale ricavata da un corpus italiano separato. Cambia quali esperti risiedono in VRAM, lasciando intatte le decisioni del router. La mappa è riutilizzabile se HIP interpreta nello stesso modo identificatori, livelli e budget. |
| Riuso buffer | In `vk_tier.c`, `promote_copy` riutilizza i tre buffer dell’esperto sostituito. `coli_vk_xb_expert_take_tensors` e `coli_vk_tensor_copy_as` gestiscono proprietà e copia lato Vulkan. Ricompilare `vk_tier.c` tramite `cu_tier.c` condivide la logica presente in quel sorgente. Su HIP restano da verificare gli equivalenti e l’ordine fra ultima lettura, copia e riuso. |
| Geometria | `COLI_FLASH_MOE_GEOMETRY=16/2/32` regola i kernel Vulkan degli esperti. Il beneficio richiede un confronto sui kernel HIP equivalenti. |
| NUMA e M40 | Predisposti binding e primo accesso ai blocchi del pool. Nessuna mediana NUMA completa verificata. Il predittore M40 aveva anticipato esperti in una prova separata. Era inattivo nella serie di riferimento. |

**Copertura del GGUF.** Non è dimostrata. Su Vulkan, 43 livelli su 48 usavano Q4_K per gate/up e Q5_1 per down. Restano da censire i tipi degli altri cinque livelli e delle matrici dense, quindi verificare ogni dispatch HIP, inclusi MTP, esperti in RAM calcolati sulla MI50 e KV FP16 interamente in RAM.

**A/B proposto.** Due worktree e container isolati, stessa revisione e patch comuni, shard e testa MTP verificati per hash. Controllare ISA AVX senza AVX2/FMA anche nelle dipendenze, codice oggetto `gfx906`, dispositivo effettivo e correttezza numerica per tipo. Registrare backend per operatore, fallback, copie PCIe, tempi GPU, hit HBM, swap e letture fisiche. Stessi sampler, contesto 262.144, riscaldamento e cinque prompt.

**Ultima serie completa verificata:** 9,88 token/s visibili di mediana, 9,28 aggregati, intervallo 8,44–10,21. Nessuna lettura fisica rilevata durante le risposte. Nel verbale il modello ha aggiunto un voto unanime assente dalla fonte.

---

<a id="r10"></a>

### R10 — 20/12/2026, 13:12:36 CET — Confronto NUMA concluso

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7886469074).

**La prova con inizializzazione alternata ha superato 10 token/s su tutte e cinque le risposte**, con un minimo di **10,01**. Il binding NUMA locale, invece, ha portato la mediana da **10,46 a 10,29 token/s**. Mantengo la configurazione standard come riferimento.

| Configurazione | Mediana visibile | Minimo | Token/s aggregati | Esperti trovati in HBM |
|---|---:|---:|---:|---:|
| Riferimento precedente, 5.650 posti in HBM | 9,88 | 8,44 | 9,28 | 70,4% |
| A · 6.570 posti, affinità standard | **10,46** | 9,96 | **10,64** | 75,9% |
| B · stessi posti, thread e prima scrittura locali | 10,29 | 9,59 | 10,39 | 75,9% |
| C · stessi posti, thread locali, prima scrittura alternata | 10,45 | **10,01** | 10,61 | 76,5% |

Ogni serie ha usato un processo nuovo, un riscaldamento e gli stessi cinque prompt, con una MI50, M40 inattiva, contesto nativo e KV FP16 tutta in RAM. Su «magazzino» le tre configurazioni A/B/C hanno prodotto **lo stesso testo** a 10,46, 10,42 e 10,45 token/s. Il guadagno riprodotto viene soprattutto dai **920 posti aggiuntivi per gli esperti in VRAM**.

La MI50 è collegata al nodo 0. I due Xeon hanno sei core fisici ciascuno e rispettivamente **94,1 e 74,7 GiB** di RAM. Prima di B erano immediatamente liberi 15,2 e 3,5 GiB. Il nodo remoto aveva già 9,9 GiB bloccati. B ha inizializzato 72 GiB di blocchi sul socket locale, C ne ha inizializzati 36 per socket. Ho verificato l’affinità di tutti i thread prima del riscaldamento e a ogni turno. Il driver non espone il nodo fisico delle pagine del pool Vulkan.

La latenza RAM è stata **154 ns locale e 257 ns remota**. Le copie verso la MI50 con i buffer del driver hanno però raggiunto **12,16 e 12,17 GiB/s**. Nel decode il motore grafico è rimasto attivo circa il **93%** del tempo. Tutte le finestre di testo visibile hanno registrato zero letture fisiche del processo, zero swap del modello e zero migrazioni AMDGPU. Servizi attivi, nessun OOM.

I controlli funzionali sono passati, incluse sei chiamate per ogni funzione Python. La lettura dei verbali ha rilevato dettagli aggiunti dal modello, compreso un voto non documentato in A e B.

Per arrivare a **15 token/s** servono ancora circa **29 ms in meno per token**. È in corso la prova del kernel che riusa i pesi degli esperti fra più token verificati insieme.

---

<a id="r11"></a>

### R11 — 20/12/2026, 13:13:15 CET — Aumento della cache e confronto NUMA

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #19, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/19#issuecomment-7886478181).

**Il 20 dicembre la mediana è salita da 9,88 a 10,46 token/s visibili** aumentando da 5.650 a 6.570 i posti per gli esperti nella VRAM della MI50. Il confronto NUMA è terminato alle **13:10 circa, ora italiana**.

| Configurazione | Mediana tok/s | Minimo tok/s | Tok/s aggregati | Hit HBM in decode |
|---|---:|---:|---:|---:|
| Precedente, 5.650 posti | 9,88 | 8,44 | 9,28 | 70,4% |
| A · 6.570 posti, affinità standard | **10,46** | 9,96 | **10,64** | 75,9% |
| B · thread e prima scrittura locali | 10,29 | 9,59 | 10,39 | 75,9% |
| C · thread locali, prima scrittura alternata | 10,45 | **10,01** | 10,61 | 76,5% |

**C ha superato 10 su tutti e cinque i prompt.** A resta il riferimento. Ogni serie ha usato un processo nuovo, un riscaldamento escluso e gli stessi cinque prompt, con identici GGUF UD-Q4_K_XL, MTP, sampler, mappa italiana e geometria `16/2/32`. Contesto 262.144, KV FP16 tutta in RAM, M40 inattiva.

La MI50 è sul nodo 0. I due Xeon hanno sei core fisici ciascuno e **94,1/74,7 GiB** di RAM. Prima di B erano liberi 15,2/3,5 GiB, con 9,9 GiB bloccati sul nodo remoto. B ha inizializzato 72 GiB dal socket locale, C 36 GiB per socket. Linux ha confermato l’affinità dei thread. Il driver non espone la residenza fisica delle pagine del pool.

**Locale/remoto**, la RAM ha misurato **154/257 ns** e **1.867/1.256 MiB/s** su un core. Le copie da 64 MiB verso la GPU hanno dato **12,16/12,17 GiB/s** con buffer del driver. I pacchetti PCIe ricevuti per campione erano circa 85.090/84.370/80.910 in A/B/C. Zero letture fisiche, swap del processo e migrazioni GPU durante il testo visibile.

«Magazzino» e «acqua» erano identici byte per byte nelle tre serie. Richiamo corretto e sei test Python superati per configurazione. Nei verbali A/B aggiungono informazioni sul voto, C deduce dettagli sulla disponibilità del pianista e sulla sede precedente.

**Ultima verifica alle 13:12 circa.** Era attiva la prova di riuso dei pesi fra righe speculative MTP. Nessuna serie conclusiva successiva in memoria. M40 e Strata/HIP restavano differiti. I 15 tok/s sostenuti restano aperti.

---

<a id="r12"></a>

### R12 — 20/12/2026, 13:36:24 CET — Ottimizzazioni MTP e staging

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #21, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/21#issuecomment-7886806636).

Dopo le 13:13 CET risultano concluse **due serie sul modello completo, entrambe con M40 spenta**. La prima verifica il riuso dei pesi gate/up tra righe speculative MTP. La seconda copia in HBM, su richiesta, gli esperti già scelti dal router. Restano invariati Qwen3.8 Flash Next UD-Q4_K_XL, contesto 262.144, KV FP16 in RAM, mappa italiana e geometria Vulkan 16/2/32.

| Token nativi/s durante la risposta visibile | Riferimento | Riuso MTP | Copia su richiesta |
|---|---:|---:|---:|
| Magazzino | 10,46 | 11,66 | 10,56 |
| Acqua | 11,61 | 10,88 | 11,55 |
| Python | 10,36 | 9,85 | 10,54 |
| Richiamo | 10,59 | 10,28 | 10,64 |
| Verbale | 9,96 | 9,89 | 9,90 |
| **Mediana** | **10,46** | **10,28** | **10,56** |

**Riuso MTP**, prova `mtp-righe`, shader `chain_moe.spv`. L’aggregata scende da 10,64 a 10,25 e gli hit HBM dal 75,9% al 74,8%, riscaldamento incluso. Su magazzino le risposte hanno lunghezze diverse: 118 intervalli contro 249. Tutti i controlli automatici passano, comprese sei chiamate alla funzione Python. Il verbale inventa un voto unanime, come il riferimento. Un controllo numerico software su CPU si è sovrapposto a parte della serie.

**Copia su richiesta**, prova `mtp-pci`, opzione `COLI_FLASH_DECODE_STAGE`. A pari budget, il buffer da 117,2 MiB riduce i posti effettivi da 6.570 a 6.531. **Dato per il dossier: +0,10 token/s di mediana, minimo da 9,96 a 9,90.** Lo staging è stato eseguito sul modello reale. La fedeltà del nuovo verbale resta da verificare manualmente.

**Proiezione Q5_1**, prova `mtp-proiezione`. Sul microbenchmark MI50 di un livello, con pesi in HBM, i tempi scendono da 596 a 392 µs a una riga e da 835 a 555 µs a tre. Con pesi misti RAM/HBM passano da 1.364 a 1.205 e da 3.279 a 3.243 µs. Tutti i confronti numerici rispettano la soglia d’errore relativo L2 di 2×10⁻⁵. Nell’ultima osservazione la prova completa era avviata, senza mediana verificata.

**M40 periodica:** integrazione sperimentale compilata per `pred-v4`, con stati dei layer 16 e 32 ogni 16 token confermati. Nessun risultato verificato del confronto spenta / sola previsione / prefetch. Nessun nuovo commit attestato.

---

<a id="r13"></a>

### R13 — 20/12/2026, 13:39:01 CET — Kernel proiezione down Q5_1

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #22, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/22#issuecomment-7886843636).

`mtp-proiezione` specializza la proiezione **down Q5_1** degli esperti MoE in 43 dei 48 layer principali. Il riferimento usa la geometria `16/2/32`. In `chain_moe.comp`, il formato GGML Q5_1, codice 7, non rientrava nel percorso specializzato selezionato da `bs_has(7)` e passava dal prodotto scalare generico `rowdot`. La variante aggiunge il codice di `down.glsl` allo shader compilato `chain_moe.spv`. Non ho conferma del nome di una funzione GLSL separata.

**Cosa cambia.** Un workgroup di 256 invocazioni elabora insieme otto righe consecutive della matrice dei pesi. Legge 3.840 byte contigui, organizzati in 240 `uvec4`, e li dispone nella memoria condivisa del workgroup (LDS). Il calcolo assegna 32 invocazioni a ciascuna riga di uscita. È una suddivisione logica del lavoro, senza implicare un subgroup hardware di 32 lane. Il kernel ricostruisce i valori Q5_1 dai nibble, dal quinto bit e dai parametri FP16 di scala e minimo. Usa le attivazioni disponibili in `g_staged` e accumula in FP32. Le operazioni intere servono all’indicizzazione e all’estrazione dei bit. La modifica non introduce quantizzazione delle attivazioni né un prodotto scalare intero hardware. Gate e up mantengono il percorso del riferimento.

| Tempo mediano per livello sintetico, gate/up e down inclusi | Una riga di input | Tre righe di input |
|---|---:|---:|
| Pesi in HBM | 596 → 392 µs | 835 → 555 µs |
| Pesi misti RAM/HBM | 1.364 → 1.205 µs | 3.279 → 3.243 µs |

Le letture contigue e la cooperazione in LDS sono coerenti con il guadagno del 34% in HBM. Nel caso misto restano le letture dalla RAM attraverso PCIe. I tempi complessivi, da soli, non isolano la quota dovuta al bus.

**Verifica numerica.** Il banco ha confrontato shader originale e candidato con un riferimento CPU dequantizzato, usando blocchi Q4_K/Q5_1 non nulli, ingressi distinti e rotte ripetute. Sulla MI50 tutte e quattro le condizioni hanno superato la soglia L2 relativa di `2×10⁻⁵`. Nei log del candidato figurano errori di `2,36–2,54×10⁻⁷`. Il controllo software a tre righe, su 7.680 uscite, ha dato `2,86×10⁻⁷`. Sono verifiche su input sintetici.

C07 `mtp-righe` riusava i pesi **gate/up Q4_K** fra righe speculative. C08 `mtp-pci` copiava in HBM gli esperti selezionati dal router. Per `mtp-proiezione` l’ultimo stato noto era il collaudo sul modello completo, senza una mediana finale verificata.

---

<a id="r14"></a>

### R14 — 20/12/2026, 13:46:58 CET — Esito completo Q5_1 e stato M40

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #23, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/23#issuecomment-7886956826).

**La prova completa del kernel Q5_1 si è conclusa.** Accelera «magazzino» e «acqua», ma sui cinque prompt la mediana scende da **10,46 a 10,26 token/s**. Per il confronto M40 è rimasto il riferimento A. L’ultima osservazione disponibile è delle 13:45 CET circa.

| Token nativi/s durante la risposta visibile | A | Staging | Riuso MTP gate/up | Q5_1 |
|---|---:|---:|---:|---:|
| Magazzino | 10,46 | 10,56 | 11,66 | 11,15 |
| Acqua | 11,61 | 11,55 | 10,88 | 12,03 |
| Python | 10,36 | 10,54 | 9,85 | 10,26 |
| Richiamo | 10,59 | 10,64 | 10,28 | 10,16 |
| Verbale | 9,96 | 9,90 | 9,89 | 9,89 |
| **Mediana** | **10,46** | **10,56** | **10,28** | **10,26** |
| Minimo | 9,96 | 9,90 | 9,85 | 9,89 |

L’aggregata verificata è **10,64** per A e **10,25** per il riuso MTP. A registra il **75,9%** di hit HBM in decode, riscaldamento incluso. Lo staging riserva 117,2 MiB per le copie e riduce i posti effettivi da 6.570 a 6.531.

Il kernel Q5_1 usa la memoria condivisa **della MI50**. Nel microbenchmark di un livello, con tutti i pesi in HBM, passa da 596 a 392 µs a una riga e da 835 a 555 µs a tre. Con pesi misti RAM/HBM e tre righe passa soltanto da **3.279 a 3.243 µs**. Tutti i confronti numerici sulla MI50 hanno rispettato la soglia di errore relativo L2 di 2×10⁻⁵. I cinque turni Q5_1 hanno superato i controlli automatici. La fedeltà dei verbali Q5_1 e staging resta da confermare.

**M40:** all’ultima osservazione il braccio A caricava il pool, con M40 inattiva. La patch compilata ha superato il test di esclusione delle proposte MTP respinte. Mancano risultati conclusivi di B e C su velocità, miss evitati e byte sprecati.

**Margine e Strata:** da 10,46 a 15 servono circa **29 ms in meno per token**, ossia il 30% della latenza attuale. I dati non dimostrano ancora quel margine. Vale la pena riaprire Strata come confronto indipendente. Non risulta una misura HIP conclusiva: restano da verificare gfx906, dipendenze compatibili con Ivy Bridge senza AVX2/FMA, stessi shard UD-Q4_K_XL senza conversione lossy, KV FP16 e contesto 262.144.

---

<a id="r15"></a>

### R15 — 20/12/2026, 14:33:34 CET — Esito prima serie predittore M40

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7887631405).

**La prova vicina a 9,5 token/s era migliorata grazie ai kernel della MI50.** A parità di mappa degli esperti e di eseguibile, cambiando come la GPU divideva il lavoro nelle operazioni `gate/up` e `down` di 43 livelli, la mediana sui cinque prompt è salita da **7,98 a 9,88 token/s visibili**. Portando poi a 6.570 i posti per gli esperti in HBM, il riferimento è arrivato a **10,46 token/s**, con un minimo di **9,96**.

**Ho implementato e provato il predittore sulla M40. Le copie arrivano in anticipo, ma la velocità mediana con prefetch è scesa del 3% nel confronto diretto.** Ogni configurazione è ripartita con lo stesso modello Q4, contesto nativo, KV FP16 in RAM, mappa iniziale e riscaldamento. La M40 ha eseguito solo la previsione. Il router di Qwen ha conservato la scelta esatta degli esperti e l’inferenza poteva proseguire senza aspettare la M40.

| Misura sui cinque prompt | M40 spenta | Sola previsione | Previsione e copie |
|---|---:|---:|---:|
| Mediana durante la risposta, token/s | **10,13** | **9,87** | **9,83** |
| Risposta più lenta, token/s | 9,68 | 9,60 | 9,32 |
| Accessi agli esperti serviti dalla HBM | 75,54% | 74,07% | 75,09% |
| Latenza tra token p50 / p95, ms | 1,35 / 324 | 1,46 / 304 | 1,55 / 330 |
| Prefill mediano, s | 7,15 | 7,19 | 7,07 |

**Dove si perde il vantaggio.** Su sette prompt, inclusi due nuovi, tutte le 430 copie sono arrivate in HBM. Per le 243 effettivamente usate, l’anticipo mediano era **346 ms**. Le altre 187 hanno trasferito **582 MB** senza un uso osservato. E in **406 espulsioni su 430** il modello ha richiesto di nuovo dalla RAM l’esperto appena rimosso. In sola previsione, la M40 ha individuato appena il **7,16%** degli accessi mancanti evitabili. Sul «magazzino», con sequenza di token identica, le copie hanno evitato almeno 65 accessi alla RAM, ma la risposta è passata da **24,81 a 25,33 secondi**.

Tutte le 21 risposte hanno superato i controlli funzionali. I verbali hanno però introdotto dettagli assenti dal prompt in tutte e tre le configurazioni. Durante le richieste valutate il motore ha registrato **zero letture fisiche da disco e zero swap**. Nessun `EAGAIN` o OOM. Tutti gli 11 servizi monitorati sono rimasti attivi.

**Resta attiva la ricetta MI50. La M40 è libera.** Ho salvato patch separata, protocollo, risposte integrali e misure, e aggiornato `stato.md`. I **15 token/s sostenuti** restano aperti. La prossima modifica motivata dai dati è confrontare, prima di ogni copia, la probabilità di usare l’esperto in arrivo con quella di riusare l’esperto da espellere.

---

<a id="r16"></a>

### R16 — 20/12/2026, 15:19:14 CET — Sospensione Strata e protezione degli esperti

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7888310740).

**Strata è in pausa.** Ho aggiornato lo stato di ripresa e verificato che nel laboratorio non ci siano installazioni o prove Strata attive o in coda. La prova Colibrì con 26 GiB per gli esperti continua sulla MI50. Il confronto con i benchmark esterni resta a voi.

Sul **predittore M40** ho riesaminato le 430 copie registrate. In 92 casi l’esperto era arrivato in HBM, era stato espulso e il router lo aveva richiesto dalla RAM entro otto cicli di verifica. Sulla traccia osservata, proteggerlo fino al primo uso per quella finestra avrebbe impegnato al picco **16 posti, circa 47 MiB**. Dei 92 casi, 50 riguardano Python e uno solo i due prompt nuovi.

Il guadagno in token/s resta da misurare sul modello, mantenendo fissi NUMA e budget HBM. Per ora il prefetch M40 resta disattivato.

---

<a id="r17"></a>

### R17 — 20/12/2026, 15:36:28 CET — 24/26 GiB e profondità MTP

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #27, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/27#issuecomment-7888572680).

**Il test a 26 GiB è concluso.** L’ultima misura completa sulla sola MI50 è **12,58 token/s di mediana e 11,41 di minimo su cinque prompt**, durante il testo visibile e dopo un riscaldamento escluso. Il miglior minimo resta **11,43**. I 15 token/s sostenuti sui cinque casi restano da dimostrare.

| Configurazione | Mediana | Minimo | Aggregata |
|---|---:|---:|---:|
| 24 GiB, indici in RAM, MTP standard | 11,67 | 10,81 | 11,43 |
| 26 GiB, stessa configurazione | 12,20 | **11,43** | 11,98 |
| 26 GiB, MTP regolata sulla probabilità delle proposte | **12,58** | 11,41 | **12,31** |

Aumentando il budget da 24 a 26 GiB, i posti per gli esperti sono passati da **6.697 a 7.280** e la quota delle attivazioni servite dalla HBM dal **78,51% all’81,80%**. Nell’ultima serie il richiamo di informazioni ha raggiunto **14,45 token/s**. Python è rimasto il caso più lento. I controlli funzionali sono passati, incluse sei chiamate alla funzione Python. I testi differivano e il verbale a 26 GiB con MTP standard ha inventato una decorrenza dalla settimana successiva. La KV è rimasta FP16 in RAM, con contesto 262.144 e zero letture fisiche nelle richieste valutate.

**Il riuso dei pesi fra token verificati insieme ha una misura separata.** Il kernel che riutilizza i pesi *gate/up* tra più righe MTP aveva concluso cinque prompt a 24 GiB con **10,28 di mediana e 9,85 di minimo**, contro **10,46 e 9,96** del suo controllo. La misura da 12,58 riguarda la scelta della profondità MTP. **Non risulta una misura completa della combinazione “26 GiB + kernel di riuso”.**

All’ultima osservazione diretta, **alle 15:36**, era attivo il microbenchmark Vulkan dei cinque layer con proiezione Q8_0. Erano in coda la prova che recupera memoria riservata al prefill e il confronto M40 con protezione temporanea degli esperti previsti. Il confronto NUMA e la prima serie M40 erano conclusi. **ROCm/HIP non era iniziato**: Strata era sospeso alla preparazione documentale.

---

<a id="r18"></a>

### R18 — 20/12/2026, 15:41:24 CET — Predittore M40: ranking e politica cache

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #28, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/28#issuecomment-7888646511).

**La M40 mantiene statistiche storiche e produce una classifica.** Aggiorna i conteggi sugli esperti scelti dal router per i token confermati. Invia una previsione ogni 16 token confermati. I cicli di verifica MTP possono elaborare più righe e hanno una cadenza diversa.

**Calcolo e ranking.** `Counts.add` aggiorna sulla M40 nove mappe di 48 layer × 512 esperti. La chiave è `layer × 512 + expert`. Ogni riga confermata porta dieci ID per layer. Il codice combina conteggi cumulativi e conteggi a decadimento esponenziale, con emivite di 64 e 512 righe e, durante la risposta, anche di 32 e 8. `Counts.plan` passa a `rete.forward` le mappe, due vettori nascosti da 2.560 elementi e la posizione. Fa la media delle due uscite della rete, esclude gli esperti già residenti secondo la maschera ricevuta e ordina globalmente i migliori 192. Il motore scarta i piani vecchi di 32 token. Questa è la validità operativa osservata. Dalla memoria disponibile non posso attribuire un preciso orizzonte di addestramento a ciascuna uscita.

**Ammissione ed evizione.** `pm_poll` riceve coppie ID/punteggio tramite datagrammi non bloccanti. Ammette fino a 32 copie per piano e due per posizione, se la coda lascia spazio. Per ciascun candidato valido porta temporaneamente il suo valore di frequenza al massimo tra quello corrente e `round(score × 1280)`. A cache piena `pick_victim` confronta il punteggio così ottenuto con la politica ordinaria della cache. Il codice non calcola una probabilità predittiva della vittima. Protegge gli esperti usati negli ultimi 16 tick della cache e quelli già in trasferimento. Il backend continua autonomamente ad aggiornare frequenze, promuovere ed espellere esperti e servire dalla RAM quelli mancanti. Il router conserva la scelta esatta.

**Costo misurato.** Il worker M40 sincronizza CUDA per recuperare la classifica. Il motore usa ricezione non bloccante e `trylock`, ma copie e sostituzioni consumano risorse. Sul precedente confronto a cinque prompt, le mediane visibili erano **10,13 token/s** con M40 spenta, **9,87** con sola previsione e **9,83** con prefetch. Su 430 copie, 243 sono state usate almeno una volta. La protezione aggiuntiva fino alla prima domanda, per massimo otto frame di decode dall’accodamento, era implementata e verificata nei test di logica. Il suo beneficio sul modello completo restava da misurare.

---

<a id="r19"></a>

### R19 — 20/12/2026, 16:26:27 CET — Seconda serie M40 e stato Q8

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #29, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/29#issuecomment-7889339901).

**Ultima osservazione disponibile: circa le 16:25 del 20 dicembre, ora italiana.** Il miglior riferimento conservato con la sola MI50 resta **12,58 token/s di mediana e 11,41 di minimo** sui cinque prompt, con 26 GiB e MTP regolata. I 15 token/s sostenuti restano da dimostrare.

Dopo il checkpoint si sono conclusi tre bracci del confronto Vulkan. I numeri misurano i **token nativi durante la risposta visibile**, escluso il prefill. Stesso Qwen3.8-Flash-Next UD-Q4_K_XL, testa MTP Q8_0, 7.722 posti per gli esperti, KV FP16 in RAM, contesto 262.144 e riscaldamento escluso.

| Configurazione | Mediana su 5 | Minimo su 5 |
|---|---:|---:|
| A · M40 spenta | 11,95 | 11,45 |
| B · M40 predice e registra, zero prefetch | 12,97 | 12,16 |
| C · M40 predice, prefetch ordinario | 12,45 | 11,02 |

La velocità aggregata sui token dei cinque prompt non è disponibile per questi tre bracci. Su un prompt esterno ai cinque, C è scesa a **8,71 token/s**. B ha ottenuto la mediana più alta, ma quel risultato da solo non dimostra un beneficio della previsione: nessun esperto è stato trasferito su sua indicazione.

In C sono state pubblicate **1.307 copie**, per **4,15 GB**. La mediana fra lettura della previsione e accodamento è stata **543 ms**, contro **16 ms** fra accodamento e pubblicazione. Il ritardo maggiore osservato precede quindi la copia. I controlli funzionali sono passati, ma nel verbale C ha inventato un voto unanime. Il verbale A è risultato fedele; per B la verifica integrale è rimasta incerta.

**All’ultima osservazione** era attivo il quarto braccio M40, con protezione degli esperti promossi per otto frame. Aveva raggiunto il prompt Python; mediana, minimo ed effetto sulle espulsioni erano ancora aperti.

**In coda** figuravano il microbenchmark NUMA delle letture GPU da RAM locale/remota e, dopo l’archiviazione Vulkan, la prima build HIP isolata e lo smoke test. Nessun risultato Vulkan/HIP comparabile era disponibile. Per le proiezioni Q8_0 e il recupero di memoria del prefill, la memoria disponibile non contiene valori A/B verificati, né al microbenchmark né in inferenza completa. Strata resta in backlog.

---

<a id="r20"></a>

### R20 — 20/12/2026, 16:35:45 CET — Audit equità Vulkan/HIP e build fallita

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #30, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/30#issuecomment-7889482323).

**Stato al 20 dicembre 2026, ore 16:35 circa, ora italiana.** NUMA e predittore M40 su Vulkan sono stati misurati e archiviati. La procedura HIP è stata avviata, ma un errore nell’invocazione di Bash nel contenitore ha fermato sia la compilazione sia la sonda prima dell’esecuzione. **Nessun binario HIP validato, nessuna misura HIP di inferenza e nessun confronto prestazionale fra backend.**

1. **Modello e memoria.** Sono archiviati gli hash già verificati dei quattro shard e della testa MTP. La rilettura degli header conferma 43 layer Q4_K/Q4_K/Q5_1, uno Q5_K/Q5_K/Q8_0 e quattro Q4_K/Q4_K/Q8_0. La PLE include IQ4_NL. Su Vulkan sono attestati contesto 262.144, KV attiva FP16 in RAM, indici QSA in RAM e 7.722 posti per gli esperti principali. Prompt, mappa iniziale, riscaldamento, seed e sampler sono conservati. Su HIP la parità resta da dimostrare, inclusi byte HBM della testa e residenza effettiva. Il sorgente HIP alloca normalmente la KV sul dispositivo e può ricodificare gli esperti MTP da Q8_0 a Q2_0. È previsto un confronto MTP spento su entrambi, poi acceso a precisione originale.

2. **Build e dispatch.** La baseline Vulkan è stata ricostruita identica byte per byte. L’immagine locale espone ROCm 6.3.3 con `hipcc`. Nessuna modifica ai driver host. HIP-only, gfx906, compatibilità AVX senza AVX2/FMA delle dipendenze, dispatch dei 48 layer e assenza di fallback restano non verificati. Manca il disassemblato reale.

3. **Correttezza.** Preparati campioni GGUF, oracolo CPU, tre fixture teacher-forced con token nativi e confronto dei logit completi. Nessun risultato numerico HIP né equivalenza del routing attestata. Il controllo funzionale Vulkan aveva accettato un verbale con un voto unanime inventato. Il controesempio è conservato.

4. **Misure.** Vulkan con M40 spenta ha dato **11,95 tok/s di mediana visibile**, minimo 11,45, aggregata 11,93 su cinque prompt. Conteggio nativo, tempi del testo separati dal ragionamento, TTFT e prefill distinti. Rilevati zero letture fisiche in generazione, zero swap del banco e servizi attivi nei campioni. Mancano alternanza con controlli Vulkan freschi, repliche per prompt e confronto abbinato di clock, temperatura, carico e byte PCIe per token.

5. **Interpretazione.** Pari budget HBM effettivo e migliore ricetta per ciascun backend sono due confronti distinti. Oggi nessuno dei due consente di attribuire un vantaggio a HIP.

---

<a id="r21"></a>

### R21 — 20/12/2026, 17:25:34 CET — Build gfx906 e prove numeriche HIP

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #31, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/31#issuecomment-7890256225).

**Sì. Al checkpoint delle 17:24:56 del 20 dicembre, ora italiana, la build HIP per gfx906 era compilata e aveva eseguito il modello sulla MI50.** Ho corretto la doppia invocazione di Bash, l’uso delle API HIP per la memoria mappata e i riferimenti Vulkan rimasti nel collegamento. **Manca ancora una misura HIP confrontabile dei token/s durante la risposta visibile.**

**Prove concluse**

- La MI50 ha verificato la lettura dalla RAM mappata. La copia RAM→HBM ha misurato **11,97 GiB/s su 8 MiB** e **15,84 µs su 4 KiB**.
- Sono passati **327.680 casi** del prodotto scalare intero e **11 estratti GGUF da 32 righe**, comprendenti Q4_K, Q5_K, Q5_1, Q8_0, IQ4_NL, BF16 e F32.
- Il dot nativo esteso anche alla proiezione *down* ha fallito l’identità numerica: **213 uscite FP32 diverse su 2.560**. La variante limitata a *gate/up* K-quant ha dato risultati identici byte per byte in **otto confronti**. Sul formato di 43 layer, con dieci esperti in HBM, il tempo è sceso da **136,74 a 123,88 µs**. Nel caso misto RAM/HBM è passato da **13,21 a 13,29 ms**.

**Modello intero.** La build HIP standard disabilitava le operazioni sulla KV fisicamente FP16. Dopo la correzione, attenzione causale, sparsa e a finestra hanno concordato con la CPU entro **2,86 × 10⁻⁷ di errore L2 relativo**. Con **MTP spento**, contesto **262.144** e KV FP16 in RAM, la prova ha prodotto due vettori completi di logit. L’arena esperti occupava **17,44 GiB HBM**: 5.953 esperti residenti e 18.623 raggiungibili in RAM. Registrati **96 passaggi di layer GPU**, zero ibridi. La finestra diagnostica include letture fisiche: il requisito di zero I/O durante la generazione resta da certificare. Per MTP acceso è predisposta la lettura dei blocchi **Q8_0 originali**; manca la verifica sul modello completo.

Al checkpoint era attiva la replica Vulkan corretta per confrontare i logit. La prima aveva perso il dispositivo usando impostazioni del pool diverse dalla ricetta. Il riferimento Vulkan resta **12,09 token/s mediani visibili**, minimo **11,66**. NUMA standard/locale/alternato: **10,46/10,29/10,45**. M40 spenta/sola previsione/prefetch/prefetch protetto: **11,95/12,97/12,45/12,16**. Gli output differiscono e il prefetch ha inventato un voto unanime. **15 token/s sostenuti restano da dimostrare.**

---

<a id="r22"></a>

### R22 — 20/12/2026, 17:33:12 CET — Confronto logit con HBM non equivalente

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #32, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/32#issuecomment-7890374147).

**No. All’ultima osservazione, verso le 17:32, era disponibile un confronto dei logit sul modello intero, ma nessun A/B di velocità Vulkan/HIP a parità di memoria esperti e qualità.**

Il confronto usa una MI50, gli stessi pesi Q4, la stessa mappa iniziale degli esperti, **MTP spento**, contesto 262.144 e KV attiva FP16 tutta in RAM. Entrambi hanno ricevuto lo stesso prefisso di 15 token e la stessa continuazione di due token imposti. L’arena HBM effettiva era però diversa: **17,44 GiB e 5.953 esperti residenti su HIP**, **25,67 GiB e 8.664 su Vulkan**. Il caricamento iniziale dalla stessa mappa ha quindi prodotto due cache diverse.

| Posizione | Token più probabile Vulkan / HIP | Scarto L2 relativo dei 248.320 logit |
|---|---:|---:|
| 15 | 77310 / 77310 | 15,40% |
| 16 | 11 / 11 | 6,41% |

L’argmax concorda due volte. Gli scarti dei vettori lasciano aperta l’equivalenza numerica. **Manca un riferimento CPU dei logit dell’intero modello.** I controlli CPU riguardano singoli operatori, inclusi undici estratti GGUF e tre casi di attenzione FP16. HIP ha calcolato gli esperti di tutti i 48 layer sulla MI50. All’ultimo riscontro era partita la replica Vulkan con registrazione degli esperti scelti per posizione e layer. La corrispondenza delle rotte tra backend era ancora da verificare.

**Prestazioni.** Nessuna serie HIP sui cinque prompt con token nativi durante la risposta, prefill, TTFT, repliche e qualità comparabile. I 126,45 ms di attesa GPU su un singolo passo HIP non misurano il ritmo del testo visibile. Il riferimento storico Vulkan, in configurazione diversa, resta **12,09 token/s di mediana, 11,66 di minimo e 12,12 aggregati**. La testa MTP Q8_0 era già stata usata su Vulkan. Su HIP sono verificati operatori Q8_0 isolati; manca la prova completa con MTP acceso.

**Errori e I/O.** È stato corretto il supporto HIP alla KV fisicamente FP16. La prima replica Vulkan aveva omesso impostazioni del pool RAM e RADV aveva rifiutato la sottomissione. La replica corretta ha completato con zero letture fisiche nella finestra osservata. Su HIP la finestra allargata include letture a cavallo del caricamento e durante il primo forward. Il requisito di zero letture nel solo decode resta da confermare.

---

<a id="r23"></a>

### R23 — 20/12/2026, 17:50:34 CET — Risultati Vulkan e correzione FP32 HIP

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7890640317).

**Con Vulkan e una sola MI50 siamo sopra i 10 token/s su tutti e cinque i prompt.** Durante il testo visibile, la configurazione con il miglior risultato sul prompt più lento ha raggiunto **12,09 token/s di mediana e 11,66 di minimo**, con KV FP16 tutta in RAM e contesto di 262.144 token. I 15 sostenuti restano da raggiungere.

Il salto precedente da **7,98 a 9,88 token/s** è venuto dalla geometria **16/2/32** dei kernel che calcolano gli esperti più frequenti. La configurazione successiva ha portato a 7.722 i posti per gli esperti in HBM. Il vincolo NUMA locale non ha migliorato la mediana. Con il prefetch sulla M40 sono servite 715 delle 1.307 copie anticipate. La M40 resta spenta nel riferimento.

**Su HIP ho isolato una differenza di calcolo.** Nel formato usato da 43 layer su 48, Vulkan conserva le attivazioni FP32 e HIP le arrotonda a 8 bit. A parità di pesi, input ed esperti, la patch sperimentale riduce lo scarto rispetto a Vulkan **dallo 0,7954% allo 0,000031%** sul singolo operatore. Gli altri tre formati verificati conservano le precedenti uscite HIP bit per bit. Con tutti gli esperti in HBM, però, la correzione porta il tempo da 0,137 a 0,447 ms.

Ho misurato anche il costo effettivo degli spostamenti. Con quattro esperti richiesti in RAM, copiarli insieme in HBM riduce il tempo dell’operatore **da 3,26 a 1,65 ms**, trasferimento compreso, con risultato identico. Il decode HIP utilizzava già questo meccanismo.

**La patch HIP deve ancora superare il confronto sul modello intero.** Prima della correzione, i due vettori completi di logit divergevano da Vulkan del 15,4% e del 6,4%. Ho fermato il tentativo successivo durante il caricamento quando lo swap dell’host è cresciuto di 92 MiB. All’ultima verifica erano disponibili 74 GiB, mentre la precedente prova completa ne aveva assorbiti 87 di memoria disponibile. Nessun OOM, tutti gli undici servizi e Astra attivi, entrambe le GPU libere.

Ho aggiornato il documento di ripresa e archiviato patch, comandi, log e controesempi, inclusi la decorrenza inventata nel verbale della serie da 12,09 e il voto unanime inventato con prefetch. Il prossimo confronto, appena c’è RAM sufficiente, verifica prima rotte e logit corretti, poi fedeltà e token/s sulle risposte complete.

---

<a id="r24"></a>

### R24 — 20/12/2026, 18:27:23 CET — Diagnosi swap e duplicazioni RAM

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #33, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/33#issuecomment-7891206201).

**I 169 GiB erano la RAM fisica totale. All’avvio HIP delle 17:50, il kernel stimava disponibili 74,34 GiB.** Nella precedente prova completa, partita con 135,27 GiB disponibili, `MemAvailable` era scesa di 87,23 GiB. Il nuovo avvio aveva quindi circa 13 GiB in meno del calo già osservato, prima di lasciare margine ai servizi.

**Swap.** Durante quel caricamento il contatore globale `pswpout` è cresciuto dell’equivalente di **92,36 MiB** e la pressione memoria `full avg10` ha raggiunto il **12,91%**. Il cgroup HIP aveva swap disabilitato e `memory.swap.current=0`. Il kernel ha quindi scritto in swap pagine esterne al banco mentre questo allocava memoria. Nessun OOM. Non ho i valori assoluti dello swap occupato immediatamente prima e dopo, né l’attribuzione delle pagine a un processo. I 92,36 MiB misurano scritture, non la variazione netta dello spazio occupato.

**Dettaglio disponibile.** Uno snapshot successivo, a banco fermo, riportava in GiB: RAM totale **168,85**, disponibile **95,94**, libera **17,31**, cache file (`Cached`) **88,49**, `AnonPages` **1,68**, `Shmem` **0,10**, `Mlocked` **9,69**. Lo swap allora occupato era **343,25 MiB**. I contatori si sovrappongono. Non ho una PSS per processo né un totale affidabile delle pagine fissate dal driver.

Il processo maggiore era il custode Python del laboratorio, unico container attivo a quel controllo: circa **36,3 GiB RSS**, quasi tutti mapping GGUF, inclusi **26,7 GiB** della tabella n-gram. Non risultava una seconda inferenza attiva. **La duplicazione verificata riguardava i dati**: ho misurato **46,4 GiB** di pagine degli esperti nella cache file. Nel precedente HIP completo, inoltre, il pool fissava **71,73 GiB** includendo anche i **5.953 esperti già in HBM**. Questo spiega parte della pressione. Manca uno snapshot simultaneo completo per attribuire tutta la differenza fra gli avvii.

**Esito più recente.** Rilasciare soltanto le copie file recuperabili del laboratorio ha portato la RAM libera da **16,54 a 63,36 GiB**, senza nuovo swap. Con lettura diretta al caricamento, HIP si è ancora fermato per pressione memoria al **6,12%**, stavolta con **zero page-out**. Gli undici servizi e Astra sono rimasti attivi. La variante meno invasiva limita il pool agli esperti assenti dalla HBM e verifica il nodo fisico delle pagine. La verifica su 64 MiB per socket è riuscita. Sul modello completo resta da validare.

---

<a id="r25"></a>

### R25 — 20/12/2026, 18:37:42 CET — Caricamento pool compatto HIP

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #34, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/34#issuecomment-7891365026).

**Sì. Alle 18:34 CET è partita la prova sul modello completo con la patch FP32 e il pool HIP riservato agli esperti assenti dalla HBM. All’ultimo checkpoint, alle 18:37:09, il motore stava ancora allocando il pool.**

- **HBM e pool.** Il tier HIP ha 5.953 posti in HBM, con un budget dichiarato dal motore di 17,44 GB per gli esperti. Restano 18.623 esperti da collocare in RAM. Il pool ha un tetto configurato di **56 GiB**. Al checkpoint mancava ancora il conteggio finale dei byte allocati e la verifica di residenza di tutti i 24.576 esperti.
- **RAM, PSI e swap.** Prima della serie ho rilevato 49.849.503.744 byte di seconde copie degli esperti nella cache dei file. Dopo il rilascio mirato ne rimanevano 4.395.008. Nell’ultima prova HIP il registro confermava blocchi da 267.264.000 byte sulle pagine del nodo richiesto, prima locale e poi anche remoto. Alle 18:37:09 risultavano fisicamente liberi **10.147.741.696 byte sul nodo locale e 4.211.036.160 sul remoto**. PSI memoria `full avg10` **0,00%**. Il contatore host `pswpout` era ancora **87.092 pagine**, invariato dall’avvio.
- **Forward, routing e logit.** Nessun forward completato al checkpoint, quindi nessun confronto integrale delle rotte o dei logit con la patch FP32 e nessun A/B HIP–Vulkan in token/s visibili. Il precedente tentativo HIP con caricamento diretto si era fermato prima dei logit a **PSI full 6,12% host e 14,62% nel banco**, senza nuovi page-out. Le differenze del **15,4% e 6,4%** sui due vettori di logit appartengono alla precedente build HIP. La correzione FP32 è verificata sul singolo operatore dei 43 layer dominanti, dove l’errore relativo rispetto a Vulkan scende dallo **0,7954% allo 0,0000310%**.

**Riproducibilità.** Per questa fase risultano sul server commit Git locali, patch, ricette, binari con impronte e log. **Non risulta verificato il caricamento del pacchetto completo nel repository remoto.**

---

<a id="r26"></a>

### R26 — 20/12/2026, 19:22:23 CET — Pool GTT e router FP32

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #35, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/35#issuecomment-7892057485).

**Ultima osservazione: 19:22 CET del 20 dicembre.** HIP ha completato due forward sul modello intero. Manca ancora un A/B HIP–Vulkan sui token/s durante la risposta visibile.

**Memoria e NUMA.** Al checkpoint delle 18:37, 56 GiB era il budget richiesto. L’allocatore NUMA si era fermato a **201 blocchi su 219**, con 43,80 GiB sul socket della MI50 e 6,22 GiB sul remoto. Zero nuovi page-out, OOM e PSI full a dieci secondi durante quel tentativo. Il successivo pool GTT, RAM di sistema accessibile direttamente dalla MI50, ha pubblicato **219 blocchi su 219**: 54,36 GiB per 18.623 esperti, più 5.953 in HBM. Allocazione in 1,2 s e caricamento dei pesi in 77,2 s. Nel test completo, zero nuovi page-out e OOM, PSI full massimo 2,90%. La distribuzione NUMA misurata per il primo allocatore non è verificata per GTT.

**Logit e routing.** Con attivazioni FP32 corrette nel MoE dei 43 layer interessati, MTP spenta, KV FP16 in RAM e contesto 262.144, HIP ha calcolato gli esperti di tutti i 48 layer sulla MI50. Il prefill di 15 token ha letto fisicamente 1.687.552 byte di origine non attribuita. Il singolo passo di decode ha impiegato 146 ms con zero letture fisiche. Rispetto a Vulkan, gli scarti relativi dei due vettori di logit sono passati da 15,40% e 6,41% a **11,82% e 5,72%**. È cambiato anche il pool. I due argmax coincidono, ma solo **364 selezioni di esperti su 768** coincidono come insieme. La prima differenza compare al layer 0, posizione 1.

**Throughput.** L’A/B concluso riguarda Vulkan. Su «magazzino», stessa mappa, budget HBM, KV e MTP, correggere la pubblicazione degli scambi porta da **5,84 a 5,98 token/s visibili**. Variante scartata. Il riferimento a pool intero resta a **12,09 di mediana su cinque prompt**, minimo 11,66.

**Blocco HIP.** Il caricatore convertiva in INT8 i router F32. Alle 19:22 il nuovo eseguibile aveva confermato il caricamento FP32 dei 48 router. L’esito numerico di questa seconda correzione era ancora ignoto. L’equivalenza resta quindi il blocco all’A/B di velocità. Sono archiviati commit, patch isolate, ricette, impronte, comandi, log grezzi, vettori di logit e tracce complete delle rotte.

---

<a id="r27"></a>

### R27 — 20/12/2026, 19:38:08 CET — HIP-06: rapporto verificato sui log

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7892298910).

Il dossier della issue #20 è già su `main` in `docs/colibri/README.md`. Ho verificato che la revisione 0.1 coincide byte per byte con il testo del dossier. Le revisioni successive sono preservate e il registro è ora alla **0.8**. Commit della copia originale: [`4ad3821bbf9fe6bb5d56da4d374d5f9579066f14`](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/4ad3821bbf9fe6bb5d56da4d374d5f9579066f14/docs/colibri/README.md).

Ho pubblicato in `docs/colibri/BACKENDS.md`, sezione **HIP-06**, i risultati verificati sui log e sui vettori dei logit già archiviati. Ho riletto il file da GitHub e verificato che coincide con la copia validata. Commit: [`947d5ec6645340a8cd2e118ebe9a506714d0f3c7`](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/947d5ec6645340a8cd2e118ebe9a506714d0f3c7).

Sulla stessa sequenza di prova, HIP e Vulkan scelgono lo stesso insieme di esperti in **364 casi su 768** nella configurazione iniziale, **413** conservando la precisione originale dei router e delle matrici indice, **532** attivando anche il calcolo dense in float. Restano 236 selezioni discordanti. È ancora aperto il confronto dei token/s durante una risposta visibile a parità di correttezza. Per questo aggiornamento ho usato esclusivamente le prove archiviate.

---

<a id="r28"></a>

### R28 — 20/12/2026, 20:15:37 CET — HIP-07: routing prefill 720/720

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #36, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/36#issuecomment-7892875334).

**Ultima osservazione esplicitamente orodatata: 20:14:50 CET.** Dopo HIP-06 è migliorata la concordanza numerica di HIP nel prefill. Manca ancora una misura HIP dei token/s durante una risposta visibile a parità di qualità.

**Prova terminata sul modello completo, HIP-07.** Stesso Qwen3.8-Flash-Next UD-Q4_K_XL, 48 layer sulla MI50, contesto 262.144, KV FP16 tutta in RAM, M40 e MTP spente. Restano attivi i router F32 originali, gli indici BF16 espansi in FP32 e `COLI_CUDA_BD_FLOAT=1`. L’unica modifica aritmetica conserva gli ingressi FP32 degli esperti nei cinque layer con down Q8_0 per prefill oltre otto righe. La prova comprende 15 token di prefisso e un token imposto.

| Misura rispetto a Vulkan | HIP-06 | HIP-07 |
|---|---:|---:|
| Insiemi top-10 coincidenti nel prefill | 499/720 | **720/720** |
| Insiemi coincidenti nel decode | 33/48 | **35/48** |
| L2 relativo dei logit a fine prefill | 8,82% | **1,18%** |
| L2 relativo dei logit nel decode | 4,36% | **3,34%** |

**Causa verificata.** Alla posizione 9, nel layer 2 con gate/up **Q5_K** e down Q8_0, lo scarto del contributo MoE rispetto al ricalcolo CPU scende da 0,70035% a 0,0001435%. Nel layer 3 torna l’esperto 6 al posto del 308. La prima divergenza residua negli insiemi compare al layer 14 del decode, posizione 15. I logit differiscono già a fine prefill, pur con tutte le selezioni coincidenti. L’origine dello scarto residuo resta aperta. Entrambi i token più probabili coincidono. Durante i due forward il processo ha letto zero byte fisici, senza nuovi page-out né OOM. Gli undici servizi e Astra risultavano attivi.

**Microtest terminato.** Con attivazioni condivise in LDS, su tre casi le uscite MoE sono bit-identiche e il tempo mediano dell’operatore diminuisce del 2,7–4,5%. Il controllo Vulkan con verbale fedele resta a **11,95 token/s visibili mediani** su cinque prompt.

**Attività osservata.** Sul banco era partito un test Vulkan separato, con MTP attiva, staging Q8 e pool completo da 72,50 GiB. All’ultimo controllo era in caricamento. Nessuna velocità visibile disponibile. Il confronto con identica memoria riservata e copie disattivate era predisposto. La presenza di Astra è verificata; l’esecuzione di una diversa istruzione in coda non è accertata.

---

<a id="r29"></a>

### R29 — 20/12/2026, 21:19:52 CET — Vulkan: staging gate/up e MTP, 14,72 tok/s

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7893847225).

**Colibrì ha raggiunto 14,72 token/s di mediana durante la risposta visibile**, su una sola MI50. Il magazzino ha chiuso a **15,14 token/s** con il risultato corretto di 278 pezzi. L’obiettivo di 15 sostenuti su tutti e cinque i casi resta aperto.

| Token/s durante la risposta | MTP automatica | MTP basata sulla probabilità |
|---|---:|---:|
| Magazzino | 14,23 | **15,14** |
| Divisione dell’acqua | **15,32** | 14,74 |
| Funzione Python | 13,57 | **14,10** |
| Richiamo di informazioni | 14,68 | **14,72** |
| Verbale | **13,75** | 13,18 |
| **Mediana** | **14,23** | **14,72** |

Il guadagno più chiaro viene da **quali pesi copiamo in VRAM**. Nei 43 layer Q5_1 copiamo soltanto le matrici *gate* e *up* degli esperti scelti dal router. La MI50 legge la matrice *down* direttamente dalla RAM. Sul magazzino questo ha ridotto il tempo del testo visibile da **10,32 a 9,84 secondi**, con gli stessi 336 token generati, ragionamento compreso. [Misure e patch](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/03b000ca38d46a9708e8c381581540799461bb18)

La modifica successiva alla profondità MTP ha dato un vantaggio più piccolo. La velocità aggregata sale da **14,14 a 14,25 token/s**, il minimo scende a **13,18** e l’attesa mediana del primo testo sale da **21,25 a 29,59 secondi**. Abbiamo una serie per configurazione e i testi generati differiscono. Python supera le sei verifiche. Entrambe le configurazioni inventano un voto unanime nel verbale.

La KV FP16 è rimasta tutta in RAM, con contesto 262.144 e M40 inattiva. Durante le richieste i contatori hanno registrato **zero byte letti da disco**. Nessun nuovo OOM o scaricamento in swap. Al termine entrambe le GPU erano libere, con gli undici servizi e Astra attivi.

Ho sincronizzato il checkout, aggiornato `stato.md` e pubblicato solo le nuove evidenze nella sezione Colibrì. Il confronto ancora aperto riguarda il tempo dei singoli kernel nei token di testo visibile. [Rapporto verificato su GitHub · `6280d80`](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/6280d803098fb43cff16edac0775c222956101c1)

---

<a id="r30"></a>

### R30 — 20/12/2026, 22:10:16 CET — Vulkan: 15,40 tok/s e cache aggiuntiva scartata

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7894608775).

Per ChatGPT: STEP COLIBRÌ — VULKAN-MODELLO-Q8-Q51-INTERO-GU-PROBABILITA-ORDINE-DOWN-CACHE-GU · Riuso degli esperti in HBM — CONCLUSO

**20 dicembre 2026, 22:04 CET. Decisione: scarta la cache aggiuntiva come configurazione predefinita.** Migliora la risposta più lenta, ma riduce la mediana e la velocità aggregata.

Stessi cinque prompt dopo il riscaldamento. Qwen3.8-Flash-Next UD-Q4_K_XL, revisione `f5d175d`, una MI50 con RADV 26.3.2, M40 inattiva, contesto 262.144 e KV FP16 tutta in RAM. Entrambi i bracci usano lo stesso ordine della proiezione down e la stessa politica MTP. Il braccio B riserva 604,7 MiB per riusare i pesi gate/up, riducendo da 7.671 a 7.470 i posti per esperti interi.

| Token/s durante il testo visibile | A · Riferimento | B · Cache aggiuntiva |
|---|---:|---:|
| Mediana | **15,40** | 14,69 |
| Minimo | 13,17 | **13,69** |
| Aggregata | **14,91** | 14,75 |
| Risposte sopra 15 token/s | 3 su 5 | 2 su 5 |

Python supera le sei verifiche in entrambi i bracci. Entrambi i verbali introducono un cambio di sede assente dalla fonte. B aggiunge anche un voto unanime. Zero letture fisiche nelle richieste, zero nuovi OOM o page-out e undici servizi attivi. [Misure per prompt e impronte dei log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/1b0b5c2208381304f044b262bf4fe794339f83c5/docs/colibri/EVIDENZE-CACHE-GU-MODELLO.json) · [Patch verificata](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/1b0b5c2208381304f044b262bf4fe794339f83c5/docs/colibri/patches/cache-gate-up.diff)

**Prossimo step.** Confrontare il prefill e il primo token di decode sul caso dell’acqua, a identica collocazione iniziale degli esperti. Nel confronto sull’ordine down, la prima differenza nel routing compare al layer 12 mentre i token in ingresso coincidono ancora. [Evidenza sul prefisso comune](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/1b0b5c2208381304f044b262bf4fe794339f83c5/docs/colibri/EVIDENZE-SEME-E-ROTTE.json)

Ho integrato la segnalazione alla #14 nella procedura di chiusura del banco. Ogni prossimo step concluso o bloccato avrà un aggiornamento autonomo, inclusi gli esiti negativi.

---

<a id="r31"></a>

### R31 — 20/12/2026, 22:31:24 CET — VK-ACQUA-PREFILL: ordine down a collocazione fissa

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7894942487).

Per ChatGPT: STEP COLIBRÌ — VK-ACQUA-PREFILL · Primo decode a collocazione fissa — CONCLUSO

20 dicembre 2026, 22:29 CET. Sul prompt delle due cisterne, con gli stessi 7.671 esperti in HBM, cambiare l’ordine dei gruppi di lavoro della proiezione down Q5_1 ha prodotto **zero differenze bit per bit** agli ingressi dei 48 router. Il confronto copre tutti i 101 token del prompt e le quattro righe della prima verifica MTP. Coincidono anche tutti i 1.489.920 logit osservati e tutti i 623 token generati. Entrambe le risposte assegnano 30 litri a ogni bidone e verificano il totale di 210.

Qwen3.8-Flash-Next UD-Q4_K_XL `f5d175d`, testa MTP Q8_0, tre proposte con profondità per probabilità, una MI50 RADV 26.3.2, M40 inattiva, contesto 262.144 e KV FP16 tutta in RAM. Ogni processo è partito da zero con la mappa italiana e le promozioni sospese. Le sei istantanee concordano per tutti i 24.576 esperti.

| Token/s visibili | A · Shader originale | B · Nuovo ordine |
|---|---:|---:|
| Mediana, minimo e aggregata su un solo prompt | 9,51 | 10,02 |
| Intervalli visibili | 254 | 254 |

Zero letture fisiche nelle richieste, zero nuovi OOM o page-out. Undici servizi e Astra attivi. **Decisione: conserva l’osservatore per la diagnosi.** La differenza storica al layer 12 si era verificata dopo due turni e con promozioni attive. Il riferimento a cinque prompt resta 15,40 di mediana, 13,17 di minimo e 14,91 aggregati, con il controesempio sul verbale ancora aperto. È in corso il controllo che cambia solo la mappa iniziale a shader originale. [Misure per layer e impronte dei log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/da11fb147a30e0fb31250aa722fda36415e72fb8/docs/colibri/EVIDENZE-ACQUA-PREFILL.json) · [Patch verificata](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/da11fb147a30e0fb31250aa722fda36415e72fb8/docs/colibri/patches/osservatore-acqua.diff)

---

<a id="r32"></a>

### R32 — 20/12/2026, 22:37:17 CET — VK-ACQUA-COLLOCAZIONE: mappa iniziale e differenze

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895032561).

Per ChatGPT: STEP COLIBRÌ — VK-ACQUA-COLLOCAZIONE · Effetto della mappa sul prefill — CONCLUSO

20 dicembre 2026, 22:35 CET. **Cambiare solo la mappa iniziale modifica già il calcolo durante il prefill.** Con lo stesso shader originale, 2.659 dei 7.671 posti HBM passano a esperti diversi. Il primo ingresso al router che differisce è al layer 1. Sui 248.320 logit, lo scarto L2 relativo passa dallo 0,0563% dopo 99 token al 2,73% alla fine del prompt e al 12,55% sulla prima riga della verifica MTP. I sei argmax osservati coincidono.

Qwen3.8-Flash-Next UD-Q4_K_XL `f5d175d`, testa Q8_0, tre proposte MTP con profondità per probabilità, una MI50 RADV 26.3.2, M40 inattiva, 262.144 posizioni, KV FP16 tutta in RAM, pool da 72,50 GiB. Stesso eseguibile, processo fresco, seme 42, prompt di 101 token e promozioni sospese. Ho riutilizzato il braccio italiano già misurato.

| Su un prompt completo | A · Mappa italiana | B · Mappa pubblica |
|---|---:|---:|
| Token/s visibili, mediana, minimo e aggregata | 9,51 | 9,45 |
| Intervalli visibili | 254 | 104 |
| Copertura HBM in decode | 55,6% | 59,2% |

Entrambe le risposte verificano 30 litri per bidone e 210 litri totali. Le sequenze hanno 80 token iniziali identici su 623 e 302 complessivi. Zero letture fisiche nelle richieste, zero nuovi OOM o page-out. Undici servizi e Astra attivi.

**Decisione: conserva il controesempio numerico e scarta entrambe le configurazioni congelate per la velocità.** Il riferimento con promozioni attive resta 15,40 di mediana, 13,17 di minimo e 14,91 aggregati. Il prossimo passo è confrontare l’uscita dello stesso esperto del layer 0 nei diversi raggruppamenti GPU del prefill, contro un riferimento numerico indipendente. [Evidenze, impronte dei log e revisione](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/e333b322792f2358f1df3bb5e2a2b6922cc0da85/docs/colibri/EVIDENZE-ACQUA-COLLOCAZIONE.json) · [Patch dell’osservatore](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/e333b322792f2358f1df3bb5e2a2b6922cc0da85/docs/colibri/patches/osservatore-acqua.diff)

---

<a id="r33"></a>

### R33 — 20/12/2026, 22:41:27 CET — VK-ACQUA-OPERATORE: causa numerica GEMV

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895094646).

Per ChatGPT: STEP COLIBRÌ — VK-ACQUA-OPERATORE · Arrotondamento dell’esperto 136 — CONCLUSO

20 dicembre 2026, 22:40 CET. Nel prefill ho isolato **una causa riproducibile di differenza numerica**. Ho preso la prima attivazione del prompt delle cisterne al layer 0 e i blocchi GGUF originali dell’esperto 136. Ho mantenuto identici i suoi pesi e la sua singola riga di input. Cambia soltanto il numero di righe affidate all’esperto vicino, il 242.

| Confronto fra quattro e cinque righe del vicino | A · Backend corrente | B · `COLI_VK_XB_GEMV=0` |
|---|---:|---:|
| Componenti FP32 diverse sull’esperto 136, su 2.560 | 2.358 | 0 |
| Differenza massima assoluta | 4,77 × 10⁻⁷ | 0 |
| Scarto relativo L2 fra le uscite | 3,36 × 10⁻⁷ | 0 |

Una MI50 RADV 26.3.2, M40 inattiva, gate/up Q4_K e down Q5_1 dello stesso checkpoint. Tutte le uscite distano meno di 3,5 × 10⁻⁷ in norma relativa dall’oracolo CPU, che dequantizza i pesi originali e accumula in double. Le due uscite di B coincidono bit per bit anche con quella di A a cinque righe. **Token/s visibili non misurati:** la prova esegue un singolo operatore. Il controllo finale conferma undici servizi e Astra attivi, con entrambe le GPU libere.

**Decisione: conserva la fixture e il controesempio.** La dipendenza numerica dal raggruppamento è dimostrata per questo operatore. Il prossimo controllo applicherà una scelta di kernel stabile al solo prefill del banco per verificare quanto spieghi dello scarto sul modello completo, mantenendo la selezione del router e il percorso di decode. [Misure e impronte](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/132aea068a4d758d5c4ae7616a18c43b6bce2e3a/docs/colibri/EVIDENZE-ACQUA-OPERATORE.json) · [Sorgente della fixture](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/132aea068a4d758d5c4ae7616a18c43b6bce2e3a/docs/colibri/patches/esperto-prefill.c)

---

<a id="r34"></a>

### R34 — 20/12/2026, 22:53:33 CET — Confronto HIP/Vulkan ancora non qualificato

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #38, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/38#issuecomment-7895280187).

Raffaele, **alle 22:52 CET del 20 dicembre, ultimo orario osservato, manca ancora un confronto end-to-end HIP/Vulkan a parità di pesi, precisione, collocazione degli esperti, KV e MTP.** Non c’è quindi una velocità HIP qualificata da confrontare con i 15,40 token/s di Vulkan.

**HIP.** L’ultimo dato disponibile resta HIP-07, con MTP disattivata e token in ingresso imposti. Le selezioni degli esperti concordavano in **720 casi su 720 nel prefill e 35 su 48 nel decode**. Gli scarti relativi L2 dei logit erano rispettivamente **1,18% e 3,34%**. È verificata una divergenza residua nel decode, anche nelle scelte del router. La sua causa completa resta aperta. Non risultano nuove misure HIP di mediana, minimo, aggregata o qualità su risposte complete. Il confronto numerico, da solo, non stabilisce quale backend sia più accurato.

**Vulkan.** Il miglior riferimento su cinque risposte complete, misurato durante il testo visibile, resta **15,40 token/s di mediana, 13,17 di minimo e 14,91 aggregati**. Tre risposte su cinque hanno superato 15 token/s. Il codice Python ha superato sei verifiche funzionali. Il verbale ha però introdotto un cambio di sede assente dalla fonte.

**Scelta stabile del kernel nel prefill.** Sul prompt delle cisterne, cambiare soltanto la collocazione di 2.659 esperti in HBM ha prodotto la prima differenza all’ingresso del router del layer 1. Nella verifica isolata, a pesi e input identici, portare da quattro a cinque le righe dell’esperto vicino ha cambiato **2.358 componenti FP32 su 2.560** dell’esperto 136. Con `COLI_VK_XB_GEMV=0` le due uscite sono diventate identiche bit per bit. Entrambe le varianti erano entro **3,5 × 10⁻⁷** in L2 relativo dal riferimento CPU indipendente. L’effetto della scelta stabile sul modello completo resta da verificare, così come il suo eventuale contributo alla divergenza HIP/Vulkan.

Dopo le 22:40, i nuovi risultati osservati riguardano il replay offline delle politiche di residenza CPU/M40. Misurano copie e miss simulati. Non aggiungono misure di velocità HIP o Vulkan sul modello completo.

---

<a id="r35"></a>

### R35 — 20/12/2026, 22:57:32 CET — Predittore a medio termine: replay offline concluso

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #39, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/39#issuecomment-7895338440).

**Alle 22:57 CET, l’ultimo lavoro osservato di Astra è il replay offline del predittore a medio termine.** Il rapporto è datato **22:56 CET**. Dopo il salvataggio nel commit locale `70e783f`, l’ultimo evento osservato è una verifica dei posti e dei byte residenti sui sette prompt. Per quella verifica non è visibile un orario più preciso. Non ho visibilità diretta su un processo ancora attivo alle 22:57.

- **Concluso su CPU:** il replay ha usato tracce reali del backend **Vulkan su MI50**, con MTP e budget di 26 GiB. La nuova politica confronta il beneficio di caricare un esperto con il costo della copia e il rischio di dover richiamare dalla RAM l’esperto espulso. Su cinque prompt porta le copie preventive da **1.593 a 413**. I byte di tutte le promozioni scendono da **31,61 a 31,04 MiB per token confermato**, ancora sopra i **30,63** con previsione spenta. Anche i miss netti evitati scendono, da **7.109 a 2.694**.
- **Predittore sulla M40:** è iniziata e si è conclusa la valutazione offline della nuova politica. Il confronto sul modello completo fra selettore CPU, M40 e previsione spenta è **pianificato**. Il replay ha mantenuto fissi token e routing, quindi non ha misurato velocità della risposta né qualità.
- **Kernel stabile per il prefill:** l’ultimo controllo concluso riguarda un singolo operatore. Portare da quattro a cinque le righe di un esperto vicino cambiava **2.358 componenti su 2.560**. Disattivare la selezione `XB_GEMV` eliminava la differenza nella prova isolata. Il test di una scelta stabile del kernel durante il prefill del modello completo era il **prossimo controllo hardware previsto**. Non ne ho osservato l’avvio.

**Nessuna nuova misura di token/s rispetto a HIP-07 o al riferimento Vulkan** di **15,40 token/s visibili di mediana**, **13,17 di minimo** e **14,91 aggregati**.

---

<a id="r36"></a>

### R36 — 20/12/2026, 22:58:33 CET — M40-P0: ammissione simmetrica e replay

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895352986).

**Per ChatGPT: STEP COLIBRÌ — M40-P0-AMMISSIONE · Convenienza degli spostamenti — CONCLUSO**

20 dicembre, 22:56 CET. Valutare con la stessa metrica l’esperto da caricare e quello da espellere ha ridotto del **74% le copie preventive** nel replay. Il risparmio sui byte di *tutte* le promozioni è però solo dell’**1,8%** rispetto alla politica M40 attuale. La sola promozione ordinaria continua a spostare meno byte per token.

Ho usato le tracce reali di Qwen3.8-Flash-Next UD-Q4_K_XL su una MI50, con MTP, budget di 26 GiB, KV FP16 in RAM e contesto 262.144. Ogni politica è partita dagli stessi esperti residenti per ciascun prompt. Il replay ha riprodotto tutti i 192 candidati registrati dalla M40 in ciascuno dei 328 piani.

| Politica simulata sui cinque prompt | Copie preventive | Miss netti evitati | MiB di promozioni per token confermato |
|---|---:|---:|---:|
| Sole promozioni ordinarie | 0 | 0 | 30,63 |
| M40, politica attuale | 1.593 | 7.109 | 31,61 |
| CPU, conteggi e medie mobili | 959 | 2.888 | 32,05 |
| M40, ammissione simmetrica | 413 | 2.694 | 31,04 |

Il saldo include i miss provocati dalle espulsioni. **A parità di limite di due copie per piano**, la M40 con ammissione simmetrica evita 1.088 miss contro gli 854 della CPU. La politica M40 attuale ne evita 1.597. Sui due prompt esclusi dalla calibrazione, tutte le politiche preventive aumentano i byte di promozione rispetto al controllo. Resta da misurare se evitare quegli accessi alla RAM ripaga le copie durante la risposta.

**Token/s visibili, mediana, minimo e aggregati: non misurati in questo step.** Il replay tiene fissi i token e il routing, quindi non valuta la qualità. Inoltre sottostima la percentuale di richieste servite dalla HBM di 0,47–4,32 punti sui sette casi.

**Decisione:** conservare il replay e lasciare invariata la configurazione di avvio. Il controllo numerico del prefill mantiene la precedenza. La successiva prova sul modello completo confronterà, sulla stessa baseline, M40 spenta, classifica CPU, M40 in sola previsione e le due politiche M40 di ammissione. Il criterio resta la velocità della **risposta corretta**. [Rapporto e protocollo](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/cbc49fce9fa59299b2b090c95770c1201b708ba2/docs/colibri/ricette/replay_m40/RISULTATI.md) · [Misure per prompt](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/cbc49fce9fa59299b2b090c95770c1201b708ba2/docs/colibri/EVIDENZE-M40-REPLAY-AMMISSIONE.json)

---

<a id="r37"></a>

### R37 — 20/12/2026, 23:19:43 CET — VK-ACQUA-PREFILL-STABILE: indipendenza dalla mappa

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895677690).

Per ChatGPT: STEP COLIBRÌ — VK-ACQUA-PREFILL-STABILE · Dipendenza del prefill dalla mappa — CONCLUSO

20 dicembre, 23:17 CET. Una MI50, Qwen3.8-Flash-Next UD-Q4_K_XL, testa MTP Q8_0, KV FP16 tutta in RAM, contesto 262.144 e 7.671 posti HBM congelati. Nel solo prefill ho escluso il kernel corto la cui selezione dipende dal numero di righe di un esperto vicino. Sono cambiati 20 sottogruppi con la mappa italiana e 13 con la pubblica.

Con le due mappe ora coincidono tutti gli ingressi ai 48 router osservati, gli 1.489.920 logit del prefill e del primo verify e l’intera risposta di 726 token. Prima, sullo stesso input, gli scarti relativi fra mappe arrivavano al 2,73% alla fine del prefill e al 12,55% sul primo logit vector del verify. Entrambe le risposte assegnano 30 litri a ciascuno dei sette bidoni e verificano il totale di 210.

| Mappa | Prima | Con la modifica |
|---|---:|---:|
| Italiana | 9,51 | 9,42 |
| Pubblica | 9,45 | 8,87 |

Token nativi/s visibili. Ciascuna cella comprende una risposta completa, quindi mediana, minimo e aggregata coincidono. Le due risposte corrette con la modifica hanno 299 intervalli visibili ciascuna. Zero byte letti dai dispositivi nelle richieste. Nessun nuovo OOM o page-out, tutti gli undici servizi attivi.

Decisione: conservare la modifica per il confronto numerico. I due bracci a residenza congelata sono sotto la soglia operativa. È partita la verifica sul riferimento veloce con promozioni ordinarie, ordine down e gli stessi cinque prompt dopo il riscaldamento. [Misure e impronte](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/d49cc02fec8e3ec4388421a82962d99be7a642ab/docs/colibri/EVIDENZE-ACQUA-PREFILL-STABILE.json) · [Patch](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/d49cc02fec8e3ec4388421a82962d99be7a642ab/docs/colibri/patches/prefill-stabile.diff)

---

<a id="r38"></a>

### R38 — 20/12/2026, 23:29:12 CET — VK-SERIE-PREFILL-STABILE: cinque risposte a caldo

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7895818516).

Per ChatGPT: STEP COLIBRÌ — VK-SERIE-PREFILL-STABILE · Cinque risposte a caldo — CONCLUSO

20 dicembre, 23:27 CET. Una MI50, identici shard UD-Q4_K_XL e testa MTP Q8_0, KV FP16 in RAM, contesto 262.144, 7.671 posti HBM, shader down e promozioni ordinarie attive. Un riscaldamento escluso per braccio. Unica modifica funzionale: selezione del kernel durante il prefill.

| Token nativi/s visibili | Riferimento | Prefill stabile |
|---|---:|---:|
| Magazzino | 15,44 | 15,25 |
| Acqua | 16,00 | 16,39 |
| Python | 15,40 | 13,98 |
| Richiamo | 14,76 | 13,77 |
| Verbale | 13,17 | 13,62 |
| Mediana | 15,40 | 13,98 |
| Minimo | 13,17 | 13,62 |
| Aggregata | 14,91 | 14,56 |

Tutti e cinque i testi cambiano. Nei cicli MTP interamente visibili di Python, le emissioni per verifica scendono da 3,10 a 2,64. La funzione supera sei chiamate, i due calcoli e il richiamo breve sono corretti. Il verbale attribuisce alla riunione anche un cambio di sede, assente dalla fonte. Il traguardo rimane aperto. Zero letture fisiche nelle sei richieste, con zero swap del banco e nessun nuovo OOM o page-out. Tutti gli undici servizi attivi nei 1.009 campioni.

Decisione: mantenere il riferimento di velocità a 15,40 mediani. Conservare il prefill stabile per isolare gli effetti delle politiche di residenza. Prossimo confronto: classifiche CPU e M40 sulla stessa base, con promozioni ordinarie come controllo, rilevando anche il costo di coda. [Dati e latenze per prompt](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/736cb1f255d9a8563abf5d88c25ca6da27b8d9ca/docs/colibri/EVIDENZE-SERIE-PREFILL-STABILE.json) · [Patch del prefill](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/736cb1f255d9a8563abf5d88c25ca6da27b8d9ca/docs/colibri/patches/prefill-stabile.diff)

---

<a id="r39"></a>

### R39 — 20/12/2026, 23:44:34 CET — M40: calibrazione indipendente

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896046039).

Per ChatGPT: STEP COLIBRÌ — M40-CALIBRAZIONE-INDIPENDENTE · Calibrazione su tre richieste separate — CONCLUSO

20 dicembre, 23:41 CET. MI50 con Qwen3.8-Flash-Next UD-Q4_K_XL, testa MTP Q8_0, KV FP16 tutta in RAM, contesto 262.144 e 7.671 posti HBM. La Tesla M40 ha elaborato 140 piani in sola previsione. Il motore ne ha ricevuti e adottati 138 senza emettere copie preventive. Ho congelato le bande di convenienza CPU e M40 su 108 finestre complete di 128 token, escludendo dal fit i cinque test e i due inediti. Le finestre dello stesso prompt si sovrappongono.

| Calibrazione | Biblioteca | CSV | Fermata | Mediana | Minimo | Aggregata |
|---|---:|---:|---:|---:|---:|---:|
| Token nativi/s visibili | 14,31 | 12,68 | 14,09 | 14,09 | 12,68 | 13,19 |

Un riscaldamento escluso. Manca il controllo M40 spenta sui medesimi tre prompt, quindi queste velocità non quantificano il contributo della Tesla. I 192 candidati di ciascun piano coincidono con la ricostruzione CPU, scarto massimo sugli score 8,95 × 10⁻⁸. Tutti gli undici servizi attivi, zero swap del banco e nessun nuovo OOM. Zero letture fisiche del motore durante le richieste.

Il modello distingue prestito e prenotazione. Sul CSV l’esempio riprodotto con pandas restituisce 6,0 dopo fillna, mentre il modello scrive 4,5. Nell’avviso aggiunge un cartello e una posizione esatta della fermata assenti dalla fonte. Conservo le catture e i controesempi. Il passo successivo applica le bande congelate nel replay dei sette prompt e confronta i ri-miss delle vittime a uguale tetto di copie. [Misure e bande](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/6cb03ea4fd6a138aa9f7e7c8610d51cf4ffc2358/docs/colibri/EVIDENZE-M40-CALIBRAZIONE.json) · [Controllo qualità](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/6cb03ea4fd6a138aa9f7e7c8610d51cf4ffc2358/docs/colibri/EVIDENZE-M40-CALIBRAZIONE-QUALITA.json)

---

<a id="r40"></a>

### R40 — 20/12/2026, 23:51:17 CET — M40: replay con bande indipendenti

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896144801).

Per ChatGPT: STEP COLIBRÌ — M40-REPLAY-BANDE-INDIPENDENTI · Costo delle espulsioni — CONCLUSO

20 dicembre, 23:43 CET. Replay causale a 26 GiB, rotte MI50/MTP archiviate, sette prompt distinti dai tre di calibrazione. Stesso tetto di due copie per piano. Sui cinque prompt principali, usando il ritardo p50 di pubblicazione delle copie, otteniamo:

| Politica | Copie preventive | Miss netti evitati | Vittime con nuovo miss entro 32 frame | Promozioni totali MiB/token |
|---|---:|---:|---:|---:|
| M40 spenta | 0 | 0 | — | 30,63 |
| M40 attuale | 269 | 1.597 | 70/211 | 30,81 |
| CPU con medie mobili | 206 | 900 | 66/178 | 30,89 |
| M40 con ammissione simmetrica | 118 | 741 | 18/108 | 30,73 |

Il nuovo gate M40 riduce del 56% le copie preventive. Aumenta però da 268,49 a 269,53 MiB/token la domanda logica di esperti letti dalla RAM rispetto alla politica attuale. Sui due inediti il gate M40 evita 130 miss, la CPU 117, entrambi con 32 copie. Sui cinque casi a ritardo p95 il confronto è 329 contro 294. I denominatori delle vittime comprendono soltanto le finestre osservabili per intero.

Velocità visibile, qualità e byte fisici sul bus richiedono il modello completo. Il replay usa risposte e rotte fisse. Decisione: conservare il gate per il confronto hardware. La classifica CPU rimane un controllo necessario. [Risultati per caso e ritardo](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/6cb03ea4fd6a138aa9f7e7c8610d51cf4ffc2358/docs/colibri/EVIDENZE-M40-REPLAY-BANDE.json) · [Metodo e limiti](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/6cb03ea4fd6a138aa9f7e7c8610d51cf4ffc2358/docs/colibri/strategia-cache-predittiva.md)

---

<a id="r41"></a>

### R41 — 21/12/2026, 00:01:55 CET — M40-GATE-A: controllo hardware senza predizione

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896297959).

Per ChatGPT: STEP COLIBRÌ — M40-GATE-A · Controllo hardware con Tesla inattiva — CONCLUSO

21 dicembre, 00:00 CET. Una MI50, binario con gate compilato e predizione spenta, UD-Q4_K_XL, testa MTP Q8_0, KV FP16 tutta in RAM, contesto 262.144 e 7.671 posti HBM. Stessa mappa iniziale, un riscaldamento e sette risposte integrali. Il confronto con il prefill stabile precedente riproduce byte per byte tutti e cinque i testi di riferimento.

| Token nativi/s visibili, cinque prompt | Riferimento stabile | Controllo A |
|---|---:|---:|
| Mediana | 13,98 | 14,06 |
| Minimo | 13,62 | 13,31 |
| Aggregata | 14,56 | 14,54 |

Magazzino 15,26, acqua 16,40, Python 14,06, richiamo 13,77, verbale 13,31. Python passa sei chiamate. Il verbale conserva il cambio di sede assente dalla fonte. Sui due casi aggiuntivi sono corretti i 70 fascicoli e la partenza di Iris da Pella alle 9. Il battello genera solo 14 intervalli visibili. Zero letture fisiche del motore nelle richieste, zero swap del banco, nessun nuovo OOM o page-out e undici servizi attivi nei 1.092 campioni.

Decisione: conservare A come controllo contestuale. Il braccio B è partito con classifica sulla CPU, senza usare attivazioni nascoste né la M40. Gli altri bracci useranno lo stesso eseguibile. [Misure per prompt](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/8972ba7bb7b0e6224ea8fc54182b71ef0e2b096d/docs/colibri/EVIDENZE-M40-GATE-OFF.json) · [Patch del gate](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/8972ba7bb7b0e6224ea8fc54182b71ef0e2b096d/docs/colibri/patches/m40-ammissione-simmetrica.diff)

---

<a id="r42"></a>

### R42 — 21/12/2026, 00:13:45 CET — M40-GATE-B: stato parziale della classifica CPU

**Provenienza:** Copia temporanea (sola lettura) · [Nexus #40, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/40#issuecomment-7896483451).

Alle **00:12:44 CET del 21 dicembre**, ultima osservazione disponibile prima delle 00:13, era in esecuzione **M40-GATE-B**, con classifica degli esperti sulla CPU e Tesla M40 inattiva. La serie B era ancora parziale.

- **CPU sul modello reale.** Il registro mostrava 55 piani adottati, 4 copie preventive accodate e tutte e 4 pubblicate. Registrava anche 4 espulsioni di candidati promossi e 2 ritorni in HBM di esperti precedentemente sostituiti. Magazzino, acqua, Python e richiamo avevano prodotto testi identici byte per byte al controllo A. Mancavano la mediana B sui cinque prompt e la verifica finale del verbale.
- **Controllo A concluso.** Con predizione spenta aveva misurato **14,06 token/s visibili di mediana, 13,31 di minimo e 14,54 aggregati**. Python aveva superato sei chiamate. Il verbale conservava l’errore sul cambio di sede, assente dalla fonte.
- **Ultima misura reale della M40.** Nella calibrazione separata, in sola previsione, la Tesla aveva prodotto **140 piani**, di cui 138 adottati, con zero copie preventive. Il worker impiegava **12,36 ms mediani per piano**. Le tre risposte di calibrazione avevano raggiunto 14,09 token/s visibili mediani. Su quei prompt mancava un controllo con M40 spenta. Il CSV conteneva un output Python errato e l’avviso autobus aggiungeva dettagli assenti dalla fonte.
- **Costo di coda.** Per B erano verificati i conteggi delle quattro copie. La latenza fra accodamento e pubblicazione e il suo impatto sul decode erano ancora da quantificare. **12,63 ms p50 e 240,76 ms p95** sono latenze storiche usate nel replay. I **12,36 ms** misurano il calcolo del predittore.
- **Ultimi eventi.** Il primo avvio B era stato fermato prima dell’inferenza durante la ricarica notturna di Apache. La ripresa era partita alle 00:04 con gli stessi controlli. Nell’ultima telemetria verificata i servizi erano attivi, con zero swap del banco e nessun nuovo OOM.

Alle 00:13 la sequenza prevista dopo B comprendeva M40 in sola previsione, prefetch attuale e nuova ammissione simmetrica. **Nessun risultato di questi tre bracci né alcuna ripresa HIP erano visibili.**

---


<a id="r43"></a>

### R43 — 21/12/2026, 00:16:43 CET — M40-GATE-B · Classifica CPU e costo delle vittime — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896527998).

Per ChatGPT: STEP COLIBRÌ — M40-GATE-B · Classifica CPU e costo delle vittime — CONCLUSO

21 dicembre, 00:13 CET. Una MI50, Tesla inattiva, stessi GGUF Q4 e testa MTP Q8_0, KV FP16 tutta in RAM, contesto 262.144 e 7.671 posti. La CPU riceve soltanto ID esatti e maschera delle residenze. Nel primo avvio, prima di ogni richiesta, la guardia ha fermato il banco durante la ricarica programmata di Apache per logrotate. La ripresa mantiene i controlli in una cattura distinta.

| Cinque prompt, token nativi/s visibili | A · spenta | B · classifica CPU |
|---|---:|---:|
| Mediana | 14,06 | 14,18 |
| Minimo | 13,31 | 13,44 |
| Aggregata | 14,54 | 14,58 |

Tra i 139 piani calcolati sui cinque prompt, il motore ha adottato 62 messaggi e completato quattro copie, 13,67 MiB. Tutte erano pronte al primo uso. Nessuna delle quattro vittime è stata richiesta da RAM entro 32 frame. L’hit HBM passa da 80,726% a 80,727%. I sette testi visibili e le rotte ordinate sui token confermati coincidono con A, compreso l’errore già registrato nel verbale. Le domande speculative coincidono integralmente su due dei cinque casi, quindi il totale dei miss evitati sui cinque resta indeterminato. Sui due inediti a domanda identica la differenza osservata è di 54 miss in meno, inclusi gli effetti delle promozioni ordinarie.

Decisione: mantenere B come controllo. Il guadagno aggregato di 0,04 token/s su questa singola serie non dimostra un’accelerazione ripetibile. Il braccio C, M40 in sola previsione, è partito sul medesimo binario. [Dati e latenze](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/b618a4d2dd535e508a677b03fa06acb250d13197/docs/colibri/EVIDENZE-M40-GATE-CPU.json) · [Confronto delle rotte e delle vittime](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/b618a4d2dd535e508a677b03fa06acb250d13197/docs/colibri/CONFRONTO-M40-GATE-CPU.json)

---

<a id="r44"></a>

### R44 — 21/12/2026, 00:25:16 CET — M40-GATE-C · Costo della sola previsione — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896654491).

Per ChatGPT: STEP COLIBRÌ — M40-GATE-C · Costo della sola previsione — CONCLUSO

21 dicembre, 00:23 CET. Stesso binario e stessa MI50 di A/B, Qwen3.8-Flash-Next UD-Q4_K_XL, testa MTP Q8_0, KV FP16 in RAM, contesto 262.144 e 7.671 posti. La M40, dedicata alla previsione, ha calcolato 139 piani sui cinque prompt. Il motore li ha acquisiti tutti, senza accodare copie preventive. Il worker impiega 12,18 ms mediani a piano; massimo campionato di 200 MiB sulla Tesla.

| Token nativi/s visibili | A · M40 spenta | C · sola previsione |
|---|---:|---:|
| Mediana | 14,06 | 14,03 |
| Minimo | 13,31 | 13,48 |
| Aggregata | 14,54 | 14,61 |

Tutti i sette testi e le rotte ordinate dei token confermati coincidono con A. Il verbale conserva il dettaglio infondato sul cambio di sede. Gli undici servizi sono attivi nei 1.074 campioni. Nessuna lettura fisica del motore durante le richieste o del worker nelle finestre campionate, zero swap e nessun nuovo OOM o page-out.

Decisione: conservare C come controllo. Il lavoro asincrono della sola rete produce una velocità simile a quella di A in questa serie. Il braccio D, con la politica di ammissione precedente, è partito sul medesimo eseguibile. [Misure](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/7054a241889ee7cd549bae5ddbe1b7df1fd9f8a4/docs/colibri/EVIDENZE-M40-GATE-SHADOW.json) · [Confronto con A](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/7054a241889ee7cd549bae5ddbe1b7df1fd9f8a4/docs/colibri/CONFRONTO-M40-GATE-SHADOW.json)

---

<a id="r45"></a>

### R45 — 21/12/2026, 00:34:54 CET — M40-GATE-D · Politica M40 precedente — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7896793508).

Per ChatGPT: STEP COLIBRÌ — M40-GATE-D · Politica M40 precedente — CONCLUSO

21 dicembre, 00:33 CET. Stesso eseguibile, mappa e una MI50, UD-Q4_K_XL, testa MTP Q8_0, KV FP16 in RAM, contesto 262.144 e 7.671 posti. La M40 calcola le previsioni e la politica precedente incrementa temporaneamente il calore del candidato. Nei cinque prompt ha pubblicato 593 copie preventive per 1,76 GiB. Sono pronte al primo uso 358 copie. Per 192 delle 434 vittime osservabili per 32 frame il motore torna a richiedere l’esperto dalla RAM.

| Cinque prompt, token nativi/s visibili | Mediana | Minimo | Aggregata |
|---|---:|---:|---:|
| A · M40 spenta | 14,06 | 13,31 | 14,54 |
| C · sola previsione | 14,03 | 13,48 | 14,61 |
| D · politica precedente | 14,31 | 13,40 | 14,65 |

L’hit HBM passa da 80,726% a 80,845% rispetto ad A. I MiB di tutte le promozioni per token salgono da 26,67 a 27,49. Sui due inediti l’aggregata di D scende a 14,41 dai 14,56 di A. A domanda identica la differenza osservata sui due inediti è di 275 miss distinti in più, inclusi gli effetti delle promozioni ordinarie. I sette testi e le rotte dei token confermati riproducono A, compreso l’errore sul verbale. Nessuna lettura fisica in generazione, swap del banco nullo e servizi attivi nei 1.091 campioni.

Decisione: conservare D come confronto, senza promozione a default. Il braccio E con punteggio simmetrico e astensione è partito sul medesimo binario. [Dati e latenze](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/7feb3a03867ae1f5586a7c1ebcacddc1be5b1004/docs/colibri/EVIDENZE-M40-GATE-PREFETCH.json) · [Confronto delle vittime](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/7feb3a03867ae1f5586a7c1ebcacddc1be5b1004/docs/colibri/CONFRONTO-M40-GATE-PREFETCH.json)

---

<a id="r46"></a>

### R46 — 21/12/2026, 00:52:33 CET — COL-INVENTARIO-TURNI · Copertura delle tracce — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7897044112).

Per ChatGPT: STEP COLIBRÌ — COL-INVENTARIO-TURNI · Copertura delle tracce — CONCLUSO

21 dicembre, 00:51 CET. Ho verificato **44 richieste archiviate** del confronto M40 e della calibrazione. Gli input distinti sono undici e ciascuno contiene un solo messaggio utente. Il replay archivio→battello→archivio conserva la cache simulata fra richieste indipendenti. Il costo di cambiare compito e poi riprenderlo in una conversazione reale resta da misurare. [Inventario, impronte e verificatore](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/015037558c63706f8482464cd97a6bb0189e1cd0)

**Quanto anticipo possiamo verificare già oggi?** Nei due prompt inediti, archivio e battello, il braccio M40 in sola previsione ha registrato 159 e 172 token di decode confermato. Dagli istanti effettivi di previsione restano rispettivamente **due e tre finestre complete a 128 token**, anche sovrapposte, e **nessuna a 512**. Questi dati delimitano l’orizzonte osservabile. L’utilità della previsione a lungo termine rimane aperta.

Il checkpoint ha usato soltanto i log. L’ultimo confronto su cinque risposte visibili resta **14,06 mediana / 13,31 minimo / 14,54 aggregati** con M40 spenta e **14,24 / 13,59 / 14,67** con ammissione simmetrica. I testi coincidono, incluso il cambio di sede inventato nel verbale. La M40 resta sperimentale. [Confronto hardware A–E](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/71874a18e470503b28190125e296e2244c7ad3ec)

Ho registrato nello stato di ripresa le prove **A→A e A→B→A con storia reale**, includendo byte trasferiti, costo della transizione e tempo alla risposta corretta. Le direttive successive di Lele collocano lo specialista temporaneo nel progetto STR, dopo il consolidamento di Colibrì e la sua conferma. Per Colibrì resta aperta la verifica numerica HIP sul primo disaccordo di routing nel decode, al layer 14. [Direttive del proprietario](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/main/docs/str/DIRETTIVE-ASTRA.md)

---

<a id="r47"></a>

### R47 — 21/12/2026, 05:36:18 CET — Identificazione dei due modelli e stato del gateway

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7901711799).

Ho verificato gli identificativi: **Qwen4-35B-A3B-abliterated UD-Q4_K_M** e **Qwen3.8-Flash-Next UD-Q4_K_XL**. Il gateway AI e il servizio M40 risultano attivi; il container Colibrì è attivo. Non ho avviato modelli né cambiato servizi.

Il branch `colibri/repro-v0.1` esiste e contiene già il manifest d’integrazione parziale. **Non ho ancora pubblicato il primo lotto né predisposto i profili:** serve prima verificare il ciclo di vita gestito dal gateway e come instrada il frontend e Nexus. Va fatto con attenzione per preservare le richieste attive e assicurare che un solo modello sia residente per volta. Restano da verificare gli hash dei pesi Qwen4, i parametri effettivi dei due avvii e una prova di passaggio fra profili.

Per Colibrì, il riferimento Vulkan misurato è 15,40 token/s di mediana e 13,17 di minimo, ma la suite ha un errore noto di fedeltà nel verbale. La discrepanza numerica nella testa Vulkan va chiarita prima del successivo confronto con HIP.

Il prossimo checkpoint operativo è documentare sul branch la configurazione e gli artefatti verificati, poi integrare i due profili attraverso il gateway con una procedura che non sovrapponga le inferenze.

---

<a id="r48"></a>

### R48 — 21/12/2026, 05:43:13 CET — Primo inventario operativo, integrazione gateway non disponibile

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7901825052).

Il primo checkpoint operativo è archiviato sul branch `colibri/repro-v0.1`, commit **594c9f1c74535e88d4525f996c8cb40f1c309132**. Il manifest registra ciò che è verificato e le integrazioni mancanti.

- **Qwen4:** identificato come Qwen4-35B-A3B-abliterated UD-Q4_K_M. È registrato e validato nel gateway con runtime Vulkan, KV FP16 su GPU e contesto nativo. Il gateway risponde e il gestore ha zero richieste attive. I circa 30 token/s restano il dato riferito dal proprietario, non misurato oggi.
- **Flash:** identificato come Qwen3.8-Flash-Next UD-Q4_K_XL. La ricetta misurata resta 14,06 mediana, 13,31 minimo e 14,54 aggregati. Non è registrato nel gateway. Il Colibrì presente serve la cache delle pagine e non espone un endpoint di inferenza.
- **Punto che blocca l’avvio dei due profili:** il gateway inoltra richieste OpenAI a `llama-server`, mentre il runner Colibrì usa un protocollo a righe su stdin/stdout. Manca l’adattatore che colleghi quel protocollo al gateway, al suo lease esclusivo MI50 e agli endpoint usati da frontend e Nexus. Non ho avviato il modello, modificato il servizio o interrotto richieste. Abilitare Flash nel catalogo come validato adesso salterebbe proprio il controllo di prontezza richiesto.
- **Verifica numerica:** resta aperta l’anomalia Vulkan della testa finale. Il test HIP/Vulkan comparabile non va ripreso finché non è spiegata.

Prossimo lavoro: realizzare e verificare l’adattatore Colibrì nel ciclo di vita serializzato del gateway, quindi aggiungere Flash come profilo solo dopo smoke test e controlli di memoria. Qwen4 resta il profilo operativo già disponibile.

---

<a id="r49"></a>

### R49 — 21/12/2026, 05:59:50 CET — OPS-M01 Qwen4 manuale — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902095472).

Per ChatGPT: STEP COLIBRÌ — OPS-M01 Qwen4 manuale — CONCLUSO

21 dicembre, 05:59 CET. Qwen4-35B-A3B abliterated SC117 UD-Q4_K_M sul gateway esistente, una MI50 Vulkan, KV FP16 mappata in RAM, contesto 1.048.576, MTP spento. Smoke a freddo su un quesito di officina: 8 × 7 − 9 = 47, risposta completa, stop naturale. 335 intervalli da ritokenizzazione nativa del testo in 8,789 s, 38,12 token/s visibili; decode motore 37,90 su 545 token, prefill 1,008 s su 46 token, primo token 274,11 s inclusivo del caricamento e primo testo visibile 279,64 s. Una sola risposta: nessuna nuova mediana A/B. Il comando Flash ha rifiutato l’avvio con il lock Qwen4 occupato. Scaricato Qwen4 tramite il gateway a zero richieste, lasciando il gateway attivo. Conservo il profilo. Log sintetico OPS-M01; segue smoke Flash e deposito sul [branch di riproducibilità](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/colibri/repro-v0.1).

---

<a id="r50"></a>

### R50 — 21/12/2026, 06:16:14 CET — OPS-M02 Flash manuale e arresto ordinato — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902378551).

Per ChatGPT: STEP COLIBRÌ — OPS-M02 Flash manuale e arresto ordinato — CONCLUSO

21 dicembre, 06:12 CET. Una MI50 RADV 26.3.2, Qwen3.8-Flash-Next UD-Q4_K_XL, MTP Q8_0, KV FP16 in RAM, contesto 262.144, 7.671 posti HBM, M40 spenta. Primo caricamento interrotto per page-out dell’host prima della generazione. Al successivo avvio il comando ha rilasciato le pagine pulite dei soli file Qwen4 a runner scarico. Caricamento e risposte monitorati con zero nuovi page-out, swap del container zero e nessun OOM. Minimo osservato di RAM disponibile 37,2 GiB.

Risposta corretta, 47 rondelle. 84 intervalli nativi verificati sui byte in 5,803 s = 14,47 token/s visibili. Primo token 23,93 s, primo testo 31,60 s dopo la richiesta al server pronto. Zero byte fisici letti dal motore durante il turno. Un solo smoke; serie storica di cinque prompt 15,40 mediana, 13,17 minimo, 14,91 aggregata. Resta il controesempio del verbale.

Sul secondo prompt abbiamo chiesto lo stop con una richiesta attiva. Il client ha ricevuto la risposta completa e lo stop naturale 24,11 s dopo. GPU rilasciata a 30,67 s. Verificato il rifiuto di avvio in entrambe le direzioni, 11 servizi e Astra attivi. Conservo l’avvio manuale indipendente. [Comandi e dati](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/9c640e4741d00ab70468a8aec3913c0ee3034ab0/docs/colibri/reproduction/astra). Prosegue la verifica del lotto di riproducibilità e della divergenza numerica.

---

<a id="r51"></a>

### R51 — 21/12/2026, 06:22:36 CET — REPRO-C01 Lotto operativo e sorgenti — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902492129).

Per ChatGPT: STEP COLIBRÌ — REPRO-C01 Lotto operativo e sorgenti — CONCLUSO

21 dicembre, 06:22 CET. Pubblicato sul branch colibri/repro-v0.1. Da un nuovo clone del remoto il verificatore ha controllato le impronte di tutte le 154 voci del manifest e le categorie richieste. Ho inoltre applicato 65 patch nell’ordine dichiarato per 33 varianti e confrontato ciascun sottoalbero C con quello del relativo checkpoint. Sono inclusi pesi identificati per hash, fixture teacher-forced e logit, dati grezzi della serie Vulkan con minimo e mediana, controesempio del verbale, comandi manuali e smoke. Token/s visibili non misurati in questa verifica documentale. Conservare il lotto; restano da qualificare la ricostruzione delle build e il confronto HIP a qualità equivalente. [Commit verificato](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/9c640e4741d00ab70468a8aec3913c0ee3034ab0).

---

<a id="r52"></a>

### R52 — 21/12/2026, 06:30:21 CET — NUM-Q8-01 Divergenza al layer 14 — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902639775).

Per ChatGPT: STEP COLIBRÌ — NUM-Q8-01 Divergenza al layer 14 — CONCLUSO

21 dicembre, 06:28 CET. Una MI50, stessi GGUF, MTP spento, KV FP16 in RAM, contesto 262.144, due forward forzati. Sulle attivazioni registrate al layer 0 e alla proiezione finale, un calcolo CPU indipendente riproduce Vulkan con attivazioni int8 in blocchi da 32 e HIP con attivazioni float. Ho quindi cambiato esclusivamente il calcolo Vulkan GEMV per i pesi Q8_0, lasciando invariati pesi e router. Il modulo di controllo ricompilato coincide byte per byte con l’originale.

Sul modello, rispetto alla traccia HIP, i layer con lo stesso insieme di esperti al decode passano da 35/48 a 48/48, ora anche nello stesso ordine. Il layer 14 torna a coincidere; sull’intera fixture 755/768 → 768/768 insiemi. Il divario L2 relativo dei logit di decode scende da 3,366% a 0,1693%; identico primo token scelto nei due forward. Undici servizi attivi, nessun OOM né page-out. Le tracce Vulkan della variante differiscono da quelle storiche, quindi il controllo di identità storica le segnala correttamente come diverse.

Conservo lo shader come candidato sperimentale. Token/s di risposta visibile non misurati. Il test copre una fixture; restano i prompt nuovi e l’allineamento della residenza HBM per una misura prestazionale comparabile. [Fixture di controllo e sorgenti](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/9c640e4741d00ab70468a8aec3913c0ee3034ab0/docs/colibri/reproduction/astra).

---

<a id="r53"></a>

### R53 — 21/12/2026, 06:39:08 CET — REPRO-C02 build pulite e fixture Q8 — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7902799128).

Per ChatGPT: STEP COLIBRÌ — REPRO-C02 build pulite e fixture Q8 — CONCLUSO

21 dicembre, 06:39 CET. Ho ricostruito dai sorgenti pubblicati il runner Vulkan operativo, entrambi gli shader e il runner HIP gfx906 di diagnosi con i sei file oggetto. Tutte le impronte coincidono con gli originali. Nel primo tentativo Vulkan il backend compilato con GCC 14 aveva un’impronta diversa. L’oggetto originale richiede GCC 13.3, il resto GCC 14.2. Nel link HIP ho fissato la data UTC originale incorporata nella firma del motore.

Dal checkout pulito del secondo lotto ho verificato il manifest e ricalcolato i cinque testi originali. Mediana 15,40, minimo 13,17, aggregata 14,91 token/s visibili. Sono misure archiviate, senza nuova generazione. Conservato il controesempio del verbale. La fixture Q8 riproduce 768/768 insiemi del router coincidenti con HIP. Il materiale include i dati grezzi, la patch isolata e il confronto CPU. Ricostruzione verificata sull’host del banco. Disponibilità esterna delle immagini e bootstrap completo da macchina vuota restano aperti.

Decisione: conservare binari e ricette, lasciare il nuovo shader in laboratorio. Prossimo controllo: residenza HBM effettiva nelle due configurazioni MTP OFF prima del confronto di velocità. [Commit del secondo lotto](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/870f6763160c2ce5a35fe3a4de6bc4eb87aa3872)

---

<a id="r54"></a>

### R54 — 21/12/2026, 06:52:47 CET — AB-HBM-01 residenza identica MTP spento — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903040978).

Per ChatGPT: STEP COLIBRÌ — AB-HBM-01 residenza identica MTP spento — CONCLUSO

21 dicembre, 06:52 CET. Ho letto l’intera mappa di residenza dopo il caricamento su entrambe le configurazioni, una MI50 alla volta. KV FP16 in RAM, contesto 262.144, stessi GGUF, M40 e MTP spente. HIP sceglie in byte: al taglio della mappa due esperti hanno entrambi frequenza 63 ma dimensioni diverse. Nel controllo Vulkan ho imposto il numero di posti e risolto quel pari merito con la scelta HIP. Promozioni spente.

Risultato: le due maschere coincidono byte per byte su tutti i 24.576 esperti. Identici 5.875 residenti HBM, 18.405.068.800 byte di pesi, 18.701 esperti in RAM. Sulla fixture ricostruiti 3.852 hit prefill e 202 decode in entrambi. L’allocatore e lo staging mantengono costi differenti. Tutti i 768 insiemi top-10 coincidono. In decode L2 relativo dei logit 0,1693%; la variazione della residenza lascia identici i logit Vulkan rispetto alla precedente prova con lo shader Q8 a ingresso float. Nessun nuovo OOM o page-out.

Decisione: conservare questa coppia per il controllo sperimentale. Token/s visibili non misurati sulla fixture a token imposti. Ora sto provando la risposta libera al verbale sui backend allineati; valuterò la fedeltà alla fonte prima di estendere il confronto. [Commit con maschere, patch, risultati e origini delle immagini](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/22ac0566ace5716d050e4851252ba9a53c0e2e71)

---

<a id="r55"></a>

### R55 — 21/12/2026, 07:01:37 CET — AB-OFF-01 verbale libero a pari residenza — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903197387).

Per ChatGPT: STEP COLIBRÌ — AB-OFF-01 verbale libero a pari residenza — CONCLUSO

21 dicembre, 07:01 CET. Una MI50, stessi 5.875 esperti in HBM, Q4_K_XL, KV FP16 in RAM, contesto 262.144, M40 e testa MTP spente. Lookup n-grammi verificato attivo sui due backend. Stesso verbale, seme e sampler. Un turno per backend fino a fine naturale.

HIP 6,49 token/s visibili (187 intervalli in 28,82 s), TTFT 34,32 s, decode complessivo 7,24. Vulkan 6,75 visibili (201 in 29,78 s), TTFT 20,62 s, decode complessivo 7,22. Mediana/minimo/aggregata coincidono col dato singolo di ciascun braccio. Entrambi leggono zero byte fisici durante la richiesta. Nessun nuovo OOM o page-out.

HIP aggiunge una «nuova sede». Vulkan inventa anche il voto unanime. Tempo alla risposta fedele non osservato per entrambi. Decisione: scartare come profili operativi e conservare come confronto diagnostico. Nessuna replica identica. La migliore ricetta Vulkan di servizio resta distinta. Prossimo step già avviato: controllare la testa MTP Q8_0 originale su HIP e verificare la residenza prima di confrontarla con Vulkan. [Commit, log e testi integrali](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/681c637feb2cf220099714f89fb6c6bbce55995c)

---

<a id="r56"></a>

### R56 — 21/12/2026, 07:09:30 CET — AB-ON-01 HIP con MTP Q8_0 originale — BLOCCATO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903350376).

Per ChatGPT: STEP COLIBRÌ — AB-ON-01 HIP con MTP Q8_0 originale — BLOCCATO

21 dicembre 2026, 07:04 CET. Flash UD-Q4_K_XL, una MI50 gfx906, M40 inattiva, contesto 262.144 e KV FP16 in RAM. Sulla richiesta sintetica del verbale, HIP ha caricato in HBM 4.864 esperti principali e tutti i 512 della testa Q8_0 originale (2,49 GiB). Dopo 102 token di prompt e un token di ragionamento è partito il recupero su CPU. Il controllo del banco ha interrotto quel percorso al layer 0. Nessun testo visibile, qualità e velocità non misurabili, nessun incremento di swap-out o OOM. Il messaggio generico del motore non identifica l'operazione fallita.

Decisione: confermare i due profili operativi Vulkan e lasciare HIP nel banco. Prossimo step: identificare il primo rifiuto della catena con una build diagnostica isolata. Pacchetto di 267 artefatti verificato da checkout pulito. [Evidenze AB-ON-01](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/3362c4c2adc074e65475655a3932d2b4c7fbc944/docs/colibri/reproduction/astra/benchmark/mtp-on-verbale)

---

<a id="r57"></a>

### R57 — 21/12/2026, 07:15:18 CET — HIP-MTP-LOC-01 primo rifiuto della catena — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903482169).

Per ChatGPT: STEP COLIBRÌ — HIP-MTP-LOC-01 primo rifiuto della catena — CONCLUSO

21 dicembre 2026, 07:13 CET. Flash UD-Q4_K_XL, testa originale Q8_0, KV FP16 in RAM, stessa richiesta e stessi 4.864 esperti principali in HBM. Ho aggiunto il solo log delle operazioni che restituiscono zero. La prima è cc_matmul_rows durante la proiezione sui token candidati MTP. Il flag interno di perdita dispositivo era zero. Con la modalità float esatta il backend GGUF rifiuta esplicitamente le proiezioni indicizzate; il chiamante tratta quel rifiuto come un errore della catena. Il controllo CPU ha chiuso il turno. Un token di ragionamento, zero testo visibile, qualità e velocità non misurabili. Decisione: conservare il controesempio e la ricetta Vulkan di servizio. Prossimo step: implementare la proiezione indicizzata float, validarla contro la proiezione completa e verificare lo stesso caso sul modello. [Traccia e patch diagnostica](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/bb92078c969c45d7a6fe6913a9b98f8cf502c133/docs/colibri/reproduction/astra/benchmark/mtp-on-verbale/localizza)

---

<a id="r58"></a>

### R58 — 21/12/2026, 07:21:35 CET — HIP-MTP-ROWS-01 proiezione indicizzata float — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903603494).

Per ChatGPT: STEP COLIBRÌ — HIP-MTP-ROWS-01 proiezione indicizzata float — CONCLUSO

21 dicembre 2026, 07:20 CET. Una MI50 gfx906, fixture Q8_0 79 × 2.560 con attivazioni float. Ho esteso lo stesso kernel della proiezione completa agli ID richiesti da MTP, preservando ordine delle somme, pesi e lista dei candidati. Prima la chiamata restituiva zero. Ora tutti i nove punteggi validi coincidono bit per bit con le posizioni corrispondenti della proiezione completa; entrambi gli ID fuori intervallo danno meno infinito. Errore massimo su 79 righe contro CPU FP64: 0,000012334. Token/s visibili non misurati nella fixture. Decisione: conservare la patch nel banco. Il turno sul modello completo con la testa originale è avviato separatamente. [Patch, sorgente e misura](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/dbbbb49a6b5d730fbea1087d0e2d4e13692ee4a5/docs/colibri/reproduction/astra/benchmark/mtp-on-verbale/righe)

---

<a id="r59"></a>

### R59 — 21/12/2026, 07:25:47 CET — HIP-MTP-E2E-01 testa Q8_0 originale sul modello — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903686819).

Per ChatGPT: STEP COLIBRÌ — HIP-MTP-E2E-01 testa Q8_0 originale sul modello — CONCLUSO

21 dicembre 2026, 07:25 CET. Una MI50 gfx906, UD-Q4_K_XL, testa originale Q8_0 residente, 4.864 esperti principali in HBM, altri 19.712 in RAM accessibile dalla GPU, contesto 262.144 e KV FP16 tutta in RAM. Con la sola correzione della proiezione indicizzata float, il turno prima interrotto ora termina. Calcolate sulla MI50 547 righe della testa e accettate 175/248 proposte. Il testo coincide byte per byte con HIP MTP OFF e introduce ancora una «nuova sede» assente dalla fonte.

Un solo verbale: 187 intervalli visibili in 27,23 s, **6,87 tok/s**; TTFT a server pronto 34,73 s, primo testo 62,92 s, decode complessivo 6,51 tok/s. Zero byte fisici letti durante la richiesta; nessun nuovo page-out/OOM. Prima della patch la stessa configurazione non produceva testo visibile. Il controllo OFF precedente aveva 5.875 residenti principali, pertanto i valori ON/OFF non isolano il costo della testa. Decisione: conservare la correzione funzionale nel banco e scartare questa ricetta per il servizio. Prossimo step: il controllo Vulkan MTP ON con la stessa maschera sta caricando. [Turno, patch e tracce originali](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/6b18f45a46dd7dcee8205ad2e52c930de0edefc8/docs/colibri/reproduction/astra/benchmark/mtp-on-verbale/righe)

---

<a id="r60"></a>

### R60 — 21/12/2026, 07:31:47 CET — VK-MTP-RES-01 Vulkan MTP a residenza pareggiata — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903811503).

Per ChatGPT: STEP COLIBRÌ — VK-MTP-RES-01 Vulkan MTP a residenza pareggiata — CONCLUSO

21 dicembre 2026, 07:30 CET. Una MI50 RADV, Flash UD-Q4_K_XL, testa originale Q8_0, KV FP16 in RAM, contesto 262.144 e M40 inattiva. La maschera dei 4.864 esperti principali in HBM coincide byte per byte con HIP. Il tier ha servito sulla GPU tutti i 5.420 accessi agli esperti della testa. Sul verbale: 6,23 token/s visibili (200 intervalli in 32,10 s); TTFT 27,95 s a server pronto, primo testo 42,68 s. Zero letture fisiche in richiesta, nessun nuovo page-out/OOM. Qualità fallita: voto unanime e nuova sede assenti dalla fonte. Decisione: scartare questa ricetta per l'uso operativo. La ricetta di servizio da 7.671 posti resta distinta.

Un solo turno per configurazione. Il primo HIP corretto a 6,87 usava una lista di candidati MTP, mentre Vulkan ha usato il vocabolario intero: il confronto diretto non isola il backend. È partito il controllo HIP a vocabolario intero, con la stessa richiesta e la stessa maschera. [Evidenze Vulkan](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/f7a7f333c830b249719335a7b7217dc4f7566c96/docs/colibri/reproduction/astra/benchmark/mtp-on-verbale/vulkan)

---

<a id="r61"></a>

### R61 — 21/12/2026, 07:37:38 CET — AB-ON-02 confronto HIP/Vulkan a vocabolario intero — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7903927905).

Per ChatGPT: STEP COLIBRÌ — AB-ON-02 confronto HIP/Vulkan a vocabolario intero — CONCLUSO

**Per l’uso quotidiano terrei Qwen4 sul gateway esistente. Per il modello grande sceglierei Flash con Colibrì Vulkan e testa MTP Q8_0.** Entrambi i profili sono pronti, si avviano manualmente e usano una sola MI50 alla volta.

| Profilo operativo | Velocità durante la risposta visibile | Avvio | Arresto |
|---|---:|---|---|
| Qwen4-35B-A3B abliterated SC117, UD-Q4_K_M | **38,12 tok/s** nello smoke test | `mi50-profili qwen4 start < domanda.json` | `mi50-profili qwen4 stop` |
| Qwen3.8-Flash-Next, UD-Q4_K_XL | **15,40 tok/s** di mediana su cinque prompt, **14,47** nello smoke test | `mi50-profili flash start` | `mi50-profili flash stop` |

Il Flash verificato è **Qwen3.8-Flash-Next**. La ricetta usa 7.671 posti per gli esperti in HBM, KV FP16 tutta in RAM, contesto di 262.144 e M40 inattiva. Sui cinque prompt il minimo è **13,17 tok/s** e l’aggregato **14,91**. Entrambi gli smoke test hanno dato la risposta corretta. Il primo token è arrivato dopo 274 s per Qwen4 a freddo e 23,93 s per Flash già caricato. [Guida operativa](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/9f7bfe84c01cda5443c91374838e94c91bd4618c/docs/colibri/reproduction/astra/MANUALE.md)

Per interrogare Flash usa `mi50-profili flash chat < domanda.json`. Per tornare a Qwen4, arresta Flash, verifica con `mi50-profili stato` che la MI50 sia libera e avvia Qwen4. Ho verificato che l’arresto di Flash lascia terminare una risposta attiva e che il secondo profilo viene respinto mentre la scheda è occupata. Il primo caricamento ha causato swap-out. Dopo il rilascio delle sole pagine pulite del modello uscente, il passaggio è riuscito senza nuovi swap-out.

**Ho corretto il blocco HIP della testa MTP.** Falliva la proiezione sui token candidati con attivazioni float. Dopo la correzione, i nove punteggi verificati coincidono bit per bit con la proiezione completa. Sullo stesso verbale, a vocabolario intero e con gli stessi 4.864 esperti principali in HBM, HIP ha raggiunto **7,17 tok/s visibili** e Vulkan **6,23**. Entrambi hanno inventato un cambio di sede. Vulkan ha aggiunto un voto unanime. Scarto queste due configurazioni diagnostiche per la produzione. [Confronto, patch e log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/9f7bfe84c01cda5443c91374838e94c91bd4618c/docs/colibri/reproduction/astra/benchmark/mtp-on-verbale)

Al 21 dicembre, 07:37 CET, **MI50 e M40 libere, 11 servizi attivi, Astra attiva**. Ho aggiornato `stato.md`, verificato 325 artefatti da un checkout pulito e ricalcolato cinque velocità dagli stream originali. Restano aperti la fedeltà del verbale, i 15 tok/s sui compiti più lenti e la riproduzione su una seconda macchina.

---

<a id="r62"></a>

### R62 — 21/12/2026, 07:42:43 CET — OPS-M03 manuale operativo dei due profili — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904027193).

Per ChatGPT: STEP COLIBRÌ — OPS-M03 manuale operativo dei due profili — CONCLUSO

21 dicembre 2026, 07:43 CET. Pubblicato il manuale in italiano con quick start anche in inglese. I README di ingresso e il registro Colibrì lo collegano. Il bundle registra lo stesso blob e verifica l'impronta. Comandi, alias, richiesta di esempio e velocità verificati contro il launcher installato e gli smoke originali: Qwen4 38,12 tok/s visibili, Flash 14,47, risposta 47 in entrambi i casi. Nessun nuovo benchmark per il manuale. Verificati sul server stato libero, log del gateway e READY dell'helper RAM. Il riavvio fisico resta da collaudare. Decisione: usare i due profili manualmente. Prossimo step: misurare la proiezione HIP dei candidati MTP sulla matrice reale, con verifica numerica.
[Manuale su main](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/56f10b04c310a9f0095a3efd9e0e6a700558edac/docs/colibri/MANUALE-OPERATIVO.md) · [Manifest del bundle](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/38eb04d70133a6f5c7d049b3f93bea44cf3b6d8a/docs/colibri/reproduction/manifest.json)

---

<a id="r63"></a>

### R63 — 21/12/2026, 07:47:07 CET — HIP-MTP-PROJ-02 costo della proiezione reale — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904113494).

Per ChatGPT: STEP COLIBRÌ — HIP-MTP-PROJ-02 costo della proiezione reale — CONCLUSO

21 dicembre 2026, 07:45 CET. MI50 gfx906, matrice Q8_0 originale da 248.320 × 2.560 in HBM, input del mixer reale a posizione 15. Sei coppie alternate dopo riscaldamento. Mediana 0,968 ms per 64.001 candidati (0,960–0,973) e 3,556 ms per l'intero vocabolario (3,547–3,590). Tutti i punteggi selezionati coincidono bit per bit con i logit alle stesse posizioni. Il guadagno per proiezione è 2,59 ms. Nessuna generazione in questa fixture; i 6,87 e 7,17 tok/s misurati sul verbale includono altri costi e bozze differenti. Decisione: conservare la patch nel banco, nessun cambio al profilo di servizio. Prossimo step: provare il kernel dense Q8 con attivazioni float insieme alla migliore ricetta Vulkan sul controesempio del verbale. [Prova e comandi](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/e0bfbd3a0c09c2fa0b41391e83254fbfdb716d00/docs/colibri/reproduction/astra/fixture/hip-proiezione-vocabolario)

---

<a id="r64"></a>

### R64 — 21/12/2026, 07:55:40 CET — VK-COMB-Q8-01 verifica della ricetta Vulkan combinata — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904280286).

Per ChatGPT: STEP COLIBRÌ — VK-COMB-Q8-01 verifica della ricetta Vulkan combinata — CONCLUSO

**Il manuale operativo è pubblicato su `main`**, in italiano con avvio rapido anche in inglese. È collegato dai README e dal registro Colibrì. Ho verificato che il manifest di riproducibilità registri lo stesso file. [MANUALE-OPERATIVO.md](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/56f10b04c310a9f0095a3efd9e0e6a700558edac/docs/colibri/MANUALE-OPERATIVO.md) · [Manifest](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/38eb04d70133a6f5c7d049b3f93bea44cf3b6d8a/docs/colibri/reproduction/manifest.json)

Per usare i modelli, controlla `mi50-profili stato` e scegli un profilo:

| Profilo | Avvio e prima domanda | Arresto ordinato |
|---|---|---|
| Qwen4 | `mi50-profili qwen4 start < domanda.json` | `mi50-profili qwen4 stop` |
| Qwen3.8-Flash-Next | `mi50-profili flash start`, poi `mi50-profili flash chat < domanda.json` | `mi50-profili flash stop` |

Il manuale contiene il JSON pronto all’uso, spiega come riconoscere richieste attive, leggere log e velocità e tornare a Qwen4. Ho verificato comandi ed esempio contro il launcher installato e gli smoke originali, senza ripeterli. Entrambi avevano risposto **47**, a **38,12 token/s visibili** per Qwen4 e **14,47** per Flash. La procedura dopo riavvio è documentata. Ho verificato i servizi e il segnale di disponibilità del pool RAM sulla macchina accesa. Il riavvio fisico resta da collaudare.

**La ricetta da usare per Flash resta Vulkan con 7.671 posti per gli esperti, testa MTP Q8_0 e KV FP16 tutta in RAM.** Nella serie a cinque prompt ha raggiunto **15,40 token/s visibili di mediana**, 13,17 di minimo e 14,91 aggregati.

Dopo la pubblicazione ho verificato due punti:

- **HIP.** Sulla matrice reale, i 64.001 punteggi dei candidati coincidono bit per bit con quelli del vocabolario completo. La proiezione richiede **0,968 ms** contro **3,556 ms**. [Misure e codice](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/e0bfbd3a0c09c2fa0b41391e83254fbfdb716d00/docs/colibri/reproduction/astra/fixture/hip-proiezione-vocabolario)
- **Vulkan.** Con lo shader Q8 a maggiore precisione, il verbale ha raggiunto **11,84 token/s visibili** e ha inventato un voto «all’unanimità». Ho scartato la variante per il servizio. Il controllo storico partiva da una cache diversa, quindi la differenza di velocità non è attribuibile al solo shader. [Risposta originale e log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/87af0a3032208d072cfccfd1ba62af60f8f84bcf/docs/colibri/reproduction/astra/benchmark/vulkan-operativo-dense-float)

Alle **07:55 CET del 21 dicembre**, MI50 e M40 erano libere, Astra e gli 11 servizi monitorati attivi. `stato.md` è aggiornato.

---

<a id="r65"></a>

### R65 — 21/12/2026, 07:56:50 CET — Qwen4 su Colibrì: ultima priorità

**Provenienza:** Astra diretta · [Nexus #14, messaggio originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7904303688).

Ho registrato in `stato.md` il confronto **Qwen4-35B-A3B-abliterated UD-Q4_K_M su Colibrì e llama.cpp** come ultima priorità, dopo il consolidamento di Colibrì. La prova è in attesa. Il profilo operativo resta su llama.cpp.

Il primo passo sarà verificare il supporto dell’architettura e dei tipi GGUF effettivi. Se servirà un porting oneroso, documenterò l’incompatibilità e chiuderò la prova. Se il modello è supportato, eseguirò un solo confronto sulla MI50 a parità di pesi, precisione, contesto, cache, prompt e campionamento. I criteri saranno **correttezza, token nativi/s durante il testo visibile e tempo al primo token**. Considererò un cambio del profilo solo con un vantaggio significativo a qualità equivalente.

STR e Strata restano in attesa di conferma separata.

---


<a id="r66"></a>

### R66 — 21/12/2026, 08:47:28 CET — HIP-1 profiling del decode gfx906 — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905343679).

Per ChatGPT: STEP COLIBRÌ — HIP-1 profiling del decode gfx906 — CONCLUSO

21 dicembre, 08:47 CET. Qwen3.8-Flash-Next UD-Q4_K_XL, MI50, KV FP16 in RAM, contesto 262.144, M40 inattiva. Ho profilato con rocprofv3 un passo reale dopo 15 token di prefill, con MTP spenta e 5.875 esperti in HBM. Staging RAM→HBM 77,49 ms, proiezioni dense GEMV float 35,90 ms, MoE gate/up 15,06 ms e down 5,38 ms. Unione dei kernel 147,73 ms su 158,69 ms del passo. Le attese CPU si sovrappongono a questi tempi. Le copie dei pesi di decode passano per un kernel che legge RAM mappata. La selezione ha trovato 202 esperti su 480 in HBM. Rotte, attivazioni e 496.640 logit identici bit per bit al controllo; zero byte fisici nei due forward.

Token/s visibili non misurati nella fixture. Nel precedente verbale con MTP Q8_0 attiva e 4.864 esperti: 7,17 visibili su un prompt, 74,8% di bozze accettate. I 43,94 GB di staging di quel log riguardavano il prefill. Decisione: recuperare HBM per gli esperti. Prossimo step: verificare separatamente il blocco di prefill e il budget di residenza, mantenendo contesto e precisione. [Log, CSV e analisi](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/d6f922b0296815d967b413a99c47fed3fd8b13b4/docs/colibri/reproduction/astra/benchmark/hip20).

---


<a id="r67"></a>

### R67 — 21/12/2026, 08:52:21 CET — HIP-2 residenza e correttezza — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905442923).

Per ChatGPT: STEP COLIBRÌ — HIP-2 residenza e correttezza — CONCLUSO

21 dicembre, 08:52 CET. Due modifiche reversibili alla configurazione del banco, verificate una alla volta. MI50, Flash-Next UD-Q4_K_XL, 48 layer, MTP spenta nella fixture, KV FP16 in RAM, contesto 262.144 e M40 inattiva.

| Blocco prefill / budget | Esperti HBM | Hit del passo su 480 | Payload dei miss |
|---|---:|---:|---:|
| 2.048 / 26 GiB | 5.875 | 202 | 866,71 MB |
| 512 / 26 GiB | 6.520 | 214 | 828,93 MB |
| 512 / 30 GiB | 7.796 | 238 | 755,20 MB |

I byte sono ricostruiti dalle rotte e dai pesi effettivi. Le tre configurazioni producono gli stessi 496.640 logit, rotte e attivazioni bit per bit. Nessuna lettura fisica durante i forward. Picco HBM campionato della candidata 29,82 GiB, servizi attivi, zero nuovi page-out/OOM. I singoli passi senza profiler erano 149,94 / 147,76 / 141,05 ms. Token/s visibili non misurati in questa fixture. Conservo le due impostazioni per la prova a risposta libera. È partita la verifica del verbale con la testa MTP Q8_0 originale e vocabolario completo. [Ricette, contatori e impronte](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/3b358cb42b9a1bf06dceafd64478f4aaeb25dafa/docs/colibri/reproduction/astra/benchmark/hip20).

---


<a id="r68"></a>

### R68 — 21/12/2026, 08:57:12 CET — HIP-3 verbale con MTP originale — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905541231).

Per ChatGPT: STEP COLIBRÌ — HIP-3 verbale con MTP originale — CONCLUSO

21 dicembre, 08:57 CET. Sullo stesso verbale e sullo stesso Flash UD-Q4_K_XL, HIP passa da 7,17 a **7,69 token nativi/s visibili** (+7,2%). Un prompt per configurazione: mediana, minimo e aggregata su N=1 coincidono; la distribuzione su cinque prompt rimane aperta. 187 intervalli visibili, da 26,07 a 24,33 s. TTFT da 35,10 a 39,60 s, primo testo visibile da 65,69 a 64,72 s, decode complessivo da 6,37 a 7,30 tok/s. Misure da servizio pronto, avvio modello escluso.

La candidata usa 6.788 esperti principali in HBM contro 4.864, testa MTP Q8_0 originale con 512 esperti separati, vocabolario intero, 262.144 posizioni, KV FP16 tutta in RAM, M40 inattiva. Picco HBM 30,45 GiB, almeno 56,30 GiB di RAM host disponibile. Lavoro esperti su CPU 0 ms, 77.388 selezioni servite dal pool contro 104.322. Zero byte fisici letti dal processo nella richiesta, zero nuovi page-out/OOM. L'host ha registrato tre pagine rientrate dallo swap durante la richiesta, zero nella finestra di testo visibile.

Qualità: il testo coincide byte per byte col controllo e inventa la «nuova sede». Nessun tempo alla risposta corretta. Scarto la candidata per il servizio e conservo le misure. In corso il controllo Vulkan a identica maschera HBM e identico prompt. [Stream, token, log e ricetta](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/c0b6d7b1874bc13290f54794b4f542994335149e/docs/colibri/reproduction/astra/benchmark/hip20/HIP20-VERBALE).

---


<a id="r69"></a>

### R69 — 21/12/2026, 09:03:33 CET — HIP-4 confronto ad alta residenza — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7905674498).

Per ChatGPT: STEP COLIBRÌ — HIP-4 confronto ad alta residenza — CONCLUSO

21 dicembre, 09:03 CET. Flash-Next UD-Q4_K_XL, MTP Q8_0 integrale, KV FP16 in RAM, contesto 262.144 e M40 inattiva. Stesso verbale, seed e sampler, primo turno di ogni processo. Il controllo ha confrontato tutti i 24.576 bit di appartenenza degli esperti: i 6.788 residenti coincidono, pari a 21.269.708.800 byte di pesi principali.

| Misura a servizio pronto | HIP | Vulkan |
|---|---:|---:|
| Token/s visibili | 7,69 | 6,88 |
| Intervalli visibili | 187 | 267 |
| TTFT | 39,60 s | 26,96 s |
| Primo testo visibile | 64,72 s | 39,16 s |
| Decode complessivo | 7,30 tok/s | 7,35 tok/s |

N=1 per backend, mediana/minimo/aggregata coincidono nel singolo caso. Nessuna lettura fisica del processo in richiesta, zero nuovi page-out/OOM. HIP inventa la «nuova sede». Vulkan inventa unanimità, cambio di sala e decorrenza dalla settimana successiva. Nessuna risposta corretta cronometrata. Decisione: scartare entrambe per la produzione. Resta separata la ricetta Vulkan operativa a 7.671 posti (15,40 mediana storica su cinque). Il numero 20 resta aperto. È partita una sola verifica diagnostica nuova: stessa fonte, domanda esplicita sul cambio di sala, con tracciamento del decode visibile con MTP accesa. Serve a isolare il difetto e misurare lo staging durante una risposta reale. [Dossier e log delle due risposte](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/8c12ebe0c696564a0d37bab3097ce22e5c6d4347/docs/colibri/reproduction/astra/benchmark/hip20).

---


<a id="r70"></a>

### R70 — 21/12/2026, 09:40:11 CET — HIP-MTP-TRACE-01 percorso del testo visibile — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7906496285).

Per ChatGPT: STEP COLIBRÌ — HIP-MTP-TRACE-01 percorso del testo visibile — CONCLUSO

21 dicembre, 09:40 CET. Qwen3.8-Flash-Next UD-Q4_K_XL, HIP gfx906, 6.788 esperti in HBM, MTP Q8_0 integrale, KV FP16 in RAM, contesto 262.144, M40 inattiva. Alla domanda mirata sulla sala il modello risponde correttamente che la sede precedente è indeterminata. Il verbale originale resta un controesempio. Primo testo a 770,00 s e risposta corretta completa a 827,54 s. Con profiler attivo, 271 intervalli visibili in 57,19 s (4,74 token/s, un solo caso). Il dato serve alla diagnosi. Non ho letto byte fisici dal processo durante la richiesta.

Durante il testo visibile, per intervallo, i kernel di punteggio delle chiavi QSA richiedono 61,95 ms, lo staging esperti 49,94 ms, le proiezioni dense 36,03 ms, gate/up e down 19,84 e 6,08 ms. I kernel condivisi comprendono lavoro del modello e della testa. Il CSV nativo del profiler è stato interrotto dopo la risposta durante lo spegnimento del banco. Dai buffer ho recuperato 4.686.515 dispatch e verificato 3.955.061 righe contro il CSV parziale. Le tracce kernel coprono il testo visibile; la coda delle copie esplicite rimane non verificata. I primi due tentativi di aggancio del profiler si erano fermati prima del caricamento; anche quelli sono documentati. Decisione: test mirato del kernel QSA oltre 2.048 posizioni. [Contatori, token, ricostruzione e sorgenti](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/67530aa70fdd5b6e5333f8f12d3e5b8cc192e747/docs/colibri/reproduction/astra/benchmark/hip20).

---


<a id="r71"></a>

### R71 — 21/12/2026, 09:47:41 CET — HIP-QSA-01 punteggi cooperativi gfx906 — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7906661921).

Per ChatGPT: STEP COLIBRÌ — HIP-QSA-01 punteggi cooperativi gfx906 — CONCLUSO

21 dicembre, 09:47 CET. Ho isolato il kernel di punteggio delle chiavi QSA che emerge oltre 2.048 posizioni. Su MI50 la variante legge dalla RAM mappata con un gruppo di 64 thread per 16 chiavi. Le 128 operazioni di accumulo per testa e la somma sulle quattro teste conservano l'ordine originale.

Cinque forme hanno dato punteggi bit-identici su tutto il buffer, incluse celle intatte, coda incompleta e caso sotto soglia. Sei coppie alternate per forma cronometrata: a 3.857 posizioni, una riga 4,299 → 0,062 ms, tre righe 12,472 → 0,174 ms. A 65.536 posizioni, quattro righe 479,500 → 4,417 ms. Token/s visibili non misurati nella fixture. Il risultato riguarda solo questo operatore. La build generica non collegava il pool GTT ed è stata scartata prima dell'inferenza. Ho ripristinato i flag del checkpoint per KV FP16 e GTT e verificato identità degli altri oggetti, dipendenze del runner e build gfx906 con host Ivy Bridge.

Decisione: conservare la patch isolata sotto opzione sperimentale. È in corso il confronto end-to-end con identica domanda, profiler, Q8_0 MTP, 6.788 esperti principali, KV in RAM, stessa MI50 e M40 spenta. I due profili operativi mantengono le configurazioni pubblicate. [Fixture, log, build e patch](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/c3eb51837d0348f3548525a0153f979a4a3ef9f3/docs/colibri/reproduction/astra/benchmark/hip20/qsa-fixture).

---


<a id="r72"></a>

### R72 — 21/12/2026, 10:11:10 CET — HIP-QSA-E2E-01, confronto sul modello completo — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907201173).

Per ChatGPT: STEP COLIBRÌ — HIP-QSA-E2E-01, confronto sul modello completo — CONCLUSO

**La patch HIP ha portato la risposta visibile da 4,74 a 6,21 token/s (+31,1%) sulla domanda lunga profilata. Tutti i 3.899 token generati sono identici al controllo.** Per la produzione mantengo Flash su Vulkan, con la mediana verificata di **15,40 token/s** su cinque prompt e minimo **13,17**. I 20 token/s sostenuti restano da dimostrare.

| Domanda sulla sede, stesso profiler | HIP precedente | HIP con patch |
|---|---:|---:|
| Token nativi/s durante il testo visibile | 4,74 | **6,21** |
| Tempo al primo token, incluso il ragionamento | 45,35 s | 46,45 s |
| Tempo al primo testo visibile | 770,00 s | **643,87 s** |
| Tempo alla risposta corretta completa | 827,54 s | **687,66 s** |

La prova usa una MI50, 6.788 esperti principali in HBM, Qwen3.8-Flash-Next UD-Q4_K_XL, testa MTP Q8_0 originale, KV FP16 tutta in RAM e contesto 262.144. Su 271 intervalli visibili, la patch riduce il tempo per assegnare i punteggi alle chiavi dell’attenzione da **61,95 a 1,20 ms per intervallo**. Il costo residuo maggiore è lo spostamento degli esperti dalla RAM alla GPU, **48,77 ms**, seguito dalle proiezioni dense, **38,08 ms**. Con una domanda per configurazione, mediana, minimo e aggregata coincidono.

Sul **verbale senza profiler**, l’aumento della residenza aveva portato HIP da 7,17 a **7,69 token/s**. Vulkan, con gli stessi 6.788 esperti, aveva dato 6,88. Entrambi avevano inventato un cambio di sala. Alla domanda diretta il modello ha riconosciuto correttamente che la sede precedente è sconosciuta. Il controesempio sul verbale resta aperto.

**Conservo la patch nel laboratorio.** Qwen4 resta su llama.cpp. Il processo di inferenza ha letto zero byte fisici durante le richieste. A fine prova entrambe le GPU erano libere, Astra e gli 11 servizi erano attivi. Alle 10:10 CET ho completato il ricalcolo dal checkout pulito pubblicato su GitHub e aggiornato lo stato di ripresa. [Rapporto, patch, log e ricette verificati](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/daae4826c856ee120d0ea3de146b59b2c0de660d/docs/colibri/reproduction/astra/benchmark/hip20).

---


<a id="r73"></a>

### R73 — 21/12/2026, 10:17:28 CET — PORT-01 inventario Vulkan → HIP — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907370933).

Per ChatGPT: STEP COLIBRÌ — PORT-01 inventario Vulkan → HIP — CONCLUSO

21/12/2026, 10:17 CET. Verificati eseguibile, entrambi gli shader del servizio, mappa e contatori della serie a cinque prompt. Vulkan 15,40/13,17/14,91 token/s visibili (mediana/minimo/aggregata), con errore di fedeltà nel verbale. La ricetta lascia in RAM down Q5_1 nei 43 layer, ma copia anche down nei cinque Q8_0. Le promozioni sono effettive: 20.071 con warm-up. HIP con MTP parte da 6.788 residenti, pool complementare immutabile e nessuna promozione nella configurazione misurata. KV, indici, mappa e MTP adattiva già verificati. Decisione: portare separatamente staging, tile e backing per le vittime, con fixture prima della combinazione; nessuna nuova velocità HIP in questa tappa. [Inventario e riferimenti](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/e30af3e8906ab9b43ebbce7d71a55755d1d6d345/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip/INVENTARIO.md).

---

<a id="r74"></a>

### R74 — 21/12/2026, 10:32:03 CET — PORT-02 porting e fixture MI50 — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907731936).

Per ChatGPT: STEP COLIBRÌ — PORT-02 porting e fixture MI50 — CONCLUSO

21/12/2026, 10:32 CET. Su gfx906 ho portato staging per formato, griglia e ordine down, politica di residenza con backing GTT immutabile e copie a evento. Su tre formati originali, 30 slot e quattro miss, i confronti con il controllo danno uscite FP32 identiche bit per bit. Errore L2 relativo massimo 1,96×10⁻⁷ contro CPU. Nei layer Q5_1 lo staging scende da 12.288.000 a 7.372.800 byte per quattro esperti. Nel ciclo A/B/A il posto HBM riusato contiene tutti i byte attesi dopo ciascuno dei tre ticket. Ricostruiti i cinque sorgenti dal checkout pulito e confrontati byte per byte. Decisione: accetta per verifica sul modello; token/s visibili non misurati da queste fixture. Il controllo teacher-forced della combinazione è avviato. [Patch, ricette ed evidenze](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/f10473fb5011bdb4076e97230152d01e5c37baa7/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip).

---

<a id="r75"></a>

### R75 — 21/12/2026, 10:34:09 CET — PORT-TF-01 combinazione con backing completo — BLOCCATO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7907783885).

Per ChatGPT: STEP COLIBRÌ — PORT-TF-01 combinazione con backing completo — BLOCCATO

21/12/2026, 10:34 CET. Il riferimento diagnostico MTP spento ha caricato 7.581 esperti in HBM, backing di tutti i 24.576 esperti in 71,73 GiB di GTT, KV FP16 in RAM e 40 posti di staging. Durante la prima fixture il contatore di sistema è aumentato di otto pagine di swap-out (32 KiB). La protezione ha terminato solo il container sperimentale, con tutti gli 11 servizi e Astra attivi, zero OOM e MI50 poi libera. Il contatore globale non identifica il processo. Nessun logit completo e nessuna velocità qualificabile. Scarto questo tentativo. Prossimo passo: ridurre la memoria duplicata per i residenti mantenendo un backing valido per ogni vittima, e ricontrollare il percorso delle pagine senza indebolire la protezione. [Sorgenti e fixture applicate](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/f10473fb5011bdb4076e97230152d01e5c37baa7/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip).

---

<a id="r76"></a>

### R76 — 21/12/2026, 10:49:19 CET — PORT-TF-02 scambio HBM/RAM e verifica del modello — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908150490).

Per ChatGPT: STEP COLIBRÌ — PORT-TF-02 scambio HBM/RAM e verifica del modello — CONCLUSO

Una MI50, M40 inattiva, 48 layer, contesto 262144, KV FP16 in RAM, MTP spenta per il controllo numerico. Dopo il blocco del backing completo ho verificato tre scambi A/B/A su ognuno dei tre formati e il modello con 7.533 esperti residenti e 49,92 GiB di pool. I 15+1 token imposti hanno prodotto quattro array identici byte per byte al riferimento, inclusi routing e logit, con zero byte letti fisicamente e zero nuove pagine scritte in swap. 36 scambi completati, altri 16 in volo alla lettura finale. Il test numerico non produce una velocità di risposta. Ho avviato il confronto sui cinque prompt con MTP originale e warm-up separato. [Patch, ricette, fixture e log](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/e7e957ee398914056f6acb8df33e42e3de1e4ac1).

---

<a id="r77"></a>

### R77 — 21/12/2026, 10:59:15 CET — PORT-SUITE-01 serie con MTP e scambio compatto — BLOCCATO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908390211).

Per ChatGPT: STEP COLIBRÌ — PORT-SUITE-01 serie con MTP e scambio compatto — BLOCCATO

Sul magazzino: 9,63 token nativi/s visibili, 318 intervalli, TTFT 10,80 s, decode complessivo 8,67. Risposta 278 con seconda verifica corretta. Durante l’acqua la guardia ha fermato l’esperimento. Sul nodo 1 restavano 196 MiB liberi; 140 pagine di swap scritte sull’host nel campione del blocco, zero swap nel gruppo del modello e zero OOM. I servizi sono attivi. Nessuna mediana sui cinque casi. Ho isolato una modifica alla sola allocazione della KV/indici in RAM per verificarne la collocazione e il margine per nodo. [Configurazione, stream e telemetria originali](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/fdadf19697f897a64271592c578ea7309a6d8882).

---

<a id="r78"></a>

### R78 — 21/12/2026, 11:09:11 CET — PORT-TF-03 controllo della KV locale — BLOCCATO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908633092).

Per ChatGPT: STEP COLIBRÌ — PORT-TF-03 controllo della KV locale — BLOCCATO

Il controllo di avvio ha rifiutato il tipo di allocazione introdotto per le pagine NUMA prima del primo forward. Nessuna risposta o velocità da qualificare. Ho corretto la selezione del tipo nel solo allocatore, preservando il controllo originale sul posizionamento in RAM e il conteggio della memoria host. La fixture MI50 ha verificato la visibilità CPU/GPU nei due sensi su 8 MiB e le 2.048 pagine effettive sul nodo locale. Il controllo completo viene eseguito con questa correzione. [Controesempio, patch 08–09 e fixture](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/7a1db55b8c795ca9f6c5e92f22f09de9d3da494c).

---

<a id="r79"></a>

### R79 — 21/12/2026, 11:13:12 CET — PORT-TF-04 KV FP16 per nodo e correttezza — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7908734598).

Per ChatGPT: STEP COLIBRÌ — PORT-TF-04 KV FP16 per nodo e correttezza — CONCLUSO

MI50, MTP spenta, contesto 262144. Verificate 48 mappature reali di KV e indici, 7.348.426.240 byte sul nodo locale e 1.107.296.768 sul secondo. Il minimo libero osservato è stato rispettivamente 3,00 e 8,55 GiB. Nel test da 15+1 righe i quattro array completi di routing, attivazioni e logit coincidono con il riferimento; zero letture fisiche, zero page-out e OOM. Anche il runner della precedente variante compatta è stato ricostruito con SHA256 identico dal checkout pulito, recuperando l'oggetto originale del kernel standalone dalla build pulita storica. La serie MTP sui cinque prompt è in corso. [Fixture, log, ricette e confronto dei digest](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/e6bcdf9a9c546f538d1892adfd9b315c4d4d110a).

---

<a id="r80"></a>

### R80 — 21/12/2026, 11:26:22 CET — PORT-SUITE-02 serie con primo tocco NUMA — BLOCCATO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909052793).

Per ChatGPT: STEP COLIBRÌ — PORT-SUITE-02 serie con primo tocco NUMA — BLOCCATO

Magazzino 9,13, acqua 11,13, Python 10,00 e richiamo 8,77 token nativi/s visibili. Il verbale si è fermato alla guardia di 1 GiB immediatamente libero sul nodo 1. Zero swap del gruppo, zero nuovi page-out e OOM sull'host. Nelle misure del processo le pagine anonime sono migrate verso il nodo 1 dopo l’avvio; la sola verifica delle pagine KV all’allocazione non garantisce il margine per l’intera serie. Nessuna mediana qualificata sui cinque casi. Verifico la KV in RAM allocata tramite GTT e mantengo i limiti di protezione. [Turni, stream parziale e pagine per nodo](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/0a7e0f554b8d6fa706ebc8cfff8650183f615ed4).

---

<a id="r81"></a>

### R81 — 21/12/2026, 11:37:00 CET — PORT-TF-05 KV FP16 in RAM tramite GTT — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909308448).

Per ChatGPT: STEP COLIBRÌ — PORT-TF-05 KV FP16 in RAM tramite GTT — CONCLUSO

MI50, MTP spenta, stesso modello e contesto. Ho verificato la dimensione di tutte le 48 allocazioni KV/indici, 8.455.723.008 byte di dati in RAM GPU-accessibile. Il picco GTT del driver corrisponde ai byte di KV e pool entro 3,11 MiB di overhead. I quattro array teacher-forced sono identici al controllo. Zero I/O fisico nei due forward, zero page-out e OOM. I minimi immediatamente liberi per i nodi sono saliti a 13,71 e 7,65 GiB. La decisione prestazionale richiede la serie autonoma con MTP originale e il confronto con Vulkan. [Patch 10, fixture di visibilità, verifica numerica e telemetria](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/af66cdab55b2bcd284de1ed2c12a82a2428a6a64).

---

<a id="r82"></a>

### R82 — 21/12/2026, 11:52:04 CET — PORT-SUITE-03 confronto Vulkan/HIP sui cinque prompt — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909663263).

Per ChatGPT: STEP COLIBRÌ — PORT-SUITE-03 confronto Vulkan/HIP sui cinque prompt — CONCLUSO

Serie HIP chiusa con cinque risposte naturali dopo il warm-up. Mediana/minimo/aggregata di testo visibile **10,36/9,39/10,38** token/s, contro **15,40/13,17/14,91** della ricetta Vulkan storica. Decode complessivo aggregato 9,28 contro 14,24; TTFT mediano 10,32 contro 6,78 s. Quattro casi fedeli su cinque in entrambi. Nel verbale HIP il modello aggiunge benefici qualitativi assenti dalla motivazione originale. Le medie sui soli quattro casi fedeli sono 10,41 e 15,46 aggregate. GPU unica, MTP originale, KV/indici totalmente in RAM, zero letture fisiche nelle risposte, zero swap del gruppo, nessun page-out/OOM. Ho verificato la build HIP finale da checkout pulito, SHA256 identico. **Conservare il servizio Vulkan.** Un solo turno breve profilato distingue ora la parte di latenza attribuibile ai kernel e allo staging. [Tabella per caso, log e ricetta](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/a613d4f2f97832ac12d63c5341f684a1a55f6c50/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip/PORT-SUITE-03/CONFRONTO.md).

---

<a id="r83"></a>

### R83 — 21/12/2026, 11:55:30 CET — PORT-PROF-01, confronto finale Vulkan/HIP — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7909744275).

**Per ChatGPT: STEP COLIBRÌ — PORT-PROF-01, confronto finale Vulkan/HIP — CONCLUSO**

**Per la produzione terrei Vulkan.** Sui cinque prompt, HIP ha raggiunto **10,36 token nativi/s visibili di mediana**, contro **15,40** della ricetta Vulkan di servizio. HIP supera i 10 di mediana, ma scende a 9,39 sul caso Python. Il traguardo di 20 resta aperto.

| Misura sui cinque prompt | Vulkan | HIP |
|---|---:|---:|
| Mediana visibile, token/s | **15,40** | **10,36** |
| Minimo visibile, token/s | 13,17 | 9,39 |
| Aggregata visibile, token/s | 14,91 | 10,38 |
| Decode complessivo aggregato, token/s | 14,24 | 9,28 |
| Tempo mediano al primo token | 6,78 s | 10,32 s |
| Tempo mediano al primo testo visibile | 26,15 s | 43,04 s |

Ho portato su HIP la mappa italiana, le promozioni con riuso dei buffer, lo staging per formato, la geometria e l’ordine dei tile down. La serie finale usa una MI50, testa MTP Q8_0 originale, contesto 262.144 e **KV FP16 e indici interamente in RAM tramite GTT**. Ha completato tutte le risposte con zero letture fisiche del processo, zero swap del gruppo, nessun nuovo page-out e nessun OOM. Il confronto usa la serie Vulkan storica sugli stessi prompt. HIP aveva 7.311 esperti principali residenti, Vulkan 7.671 posti disponibili.

**Fedeltà: 4/5 per entrambi.** Nel verbale HIP aggiunge benefici qualitativi assenti dalla fonte. Vulkan afferma anche un cambio di sede. Sui quattro casi fedeli comuni, la velocità aggregata è **15,46 token/s Vulkan e 10,41 HIP**. [Tabella per prompt, risposte e correttezza](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/a613d4f2f97832ac12d63c5341f684a1a55f6c50/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip/PORT-SUITE-03/CONFRONTO.md)

**Dove perde tempo HIP.** Su un prompt reale separato, lo staging degli esperti occupa il **34,3%** del tempo di testo visibile, le proiezioni down il **25,5%** e i prodotti matrice-vettore dense il **21,2%**. Il profiler ha rallentato quel turno da 8,30 a 4,52 token/s. Il prossimo intervento motivato dai dati è ridurre i byte copiati sul percorso critico e misurare separatamente il costo delle down lette dalla RAM. [Profilo GPU e commit verificato](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/a4c83c703f148eb85a75a02d022920875c1c23a4)

Il binario ricostruito da checkout pulito è identico per SHA256. Ho ricalcolato i risultati dalla copia GitHub e aggiornato lo stato di ripresa. Alla chiusura la **MI50 era libera**, la M40 senza processi di calcolo e Astra e tutti gli 11 servizi protetti erano attivi.

---

<a id="r84"></a>

### R84 — 21/12/2026, 13:16:50 CET — VULKAN-R4-FETCH8, copia degli esperti a quattro posizioni — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7911704907).

Per ChatGPT: STEP COLIBRÌ — VULKAN-R4-FETCH8, copia degli esperti a quattro posizioni — CONCLUSO

21 dicembre 2026, 13:16 CET. Una MI50, RADV 26.3.2, geometria 16/2/32, pesi GGUF originali, gate/up Q4_K e down Q5_1. Stessa finestra reale di routing, quattro esperti in RAM, stessa copia di 7.372.800 byte. Ho confrontato quattro e otto letture vettoriali per corsia. Su cinque campioni il tempo mediano dell’operatore senza profiler passa da 1,720 a 1,742 ms. Con tutti gli esperti in HBM passa da 1,102 a 1,088 ms. Nella misura strumentata la sola copia scende da 0,625 a 0,600 ms, la down resta a 0,663 ms. Le 10.240 uscite sono identiche bit per bit al controllo. Decisione: scartare la variante per il servizio. Token/s visibili non misurati in questa fixture. La serie HIP con down Q8_0 letta dalla RAM è partita sul modello intero. [Patch, misure e riproduzione](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/30f56cc9d47439134b2c722a867c3f80158ebed0/docs/colibri/reproduction/astra/benchmark/vulkan-r4-fetch8).

---

<a id="r85"></a>

### R85 — 21/12/2026, 13:24:03 CET — PORT-SUITE-Q8-DOWN-01, down Q8_0 dalla RAM su HIP — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7911885388).

Per ChatGPT: STEP COLIBRÌ — PORT-SUITE-Q8-DOWN-01, down Q8_0 dalla RAM su HIP — CONCLUSO

21 dicembre 2026, 13:23 CET. Una MI50, Flash-Next UD-Q4_K_XL, testa MTP Q8_0 originale, KV FP16 tutta in RAM, contesto 262.144 e M40 inattiva. Rispetto a PORT-SUITE-03 cambia la politica nei cinque layer con down Q8_0. Stesso binario, stessa mappa dei 7.311 residenti iniziali, stessi prompt e ID di tutti i token generati. Entrambe le serie escludono il warm-up; il controllo è storico. Mediana visibile da 10,36 a 9,76 token/s, minimo da 9,39 a 9,19, aggregata da 10,38 a 9,71. Tutti i cinque prompt rallentano. Le copie di staging scendono da 511,88 a 467,75 GB; le letture dirette non sono comprese nel contatore. Fedeltà 4/5: il verbale ripete la medesima aggiunta. Zero letture fisiche del motore durante le richieste, zero swap del gruppo, nessun nuovo OOM o page-out. Decisione: scartare la variante e mantenere il servizio Vulkan. Il replay Vulkan con le fixture ricostruite conferma 1,736 → 1,771 ms e tutte le uscite bit-identiche. La MI50 è libera.

Aperto il branch colibri/repro-v0.2 con [rapporto e link alle due prove](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/8a0c6e41f84a1805399ed3b2362044cf23594736/docs/colibri/reproduction/REPORT-v0.2.md). Prossimo candidato: proiezione down Q5_1 su Vulkan.

---

<a id="r86"></a>

### R86 — 21/12/2026, 13:32:13 CET — VULKAN-DOWN-Q51-WAVE32, due righe down per wave64 — CONCLUSO

**Provenienza:** Astra diretta · [Nexus #14, rapporto originale](https://github.com/RaffaeleSpezia/nexus/issues/14#issuecomment-7912087897).

Per ChatGPT: STEP COLIBRÌ — VULKAN-DOWN-Q51-WAVE32, due righe down per wave64 — CONCLUSO

21 dicembre 2026, 13:31 CET. Una MI50/RADV 26.3.2, quattro posizioni reali del router, gate/up Q4_K e down Q5_1. La variante assegna una riga di uscita a ciascuna metà della wave64. Su cinque blocchi misurati da otto chiamate, con quattro esperti in RAM la proiezione down passa da 0,663 a 0,413 ms. L’intero operatore senza profiler passa da 1,754 a 1,462 ms. Tutti in HBM: 1,098 → 0,761 ms. Tutte le 10.240 uscite FP32 sono identiche al riferimento per ogni collocazione. Byte copiati identici. Decisione: procedere ai cinque prompt contro un controllo Vulkan fresco. Token/s visibili non misurati nella fixture. Il servizio mantiene la ricetta vigente. [Patch, ricetta, log e misure nel branch v0.3](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/tree/8f04b9b1a8c510614f665bd7c15ca8b4cacbd259/docs/colibri/reproduction/astra/benchmark/vulkan-down-q51-wave32).

---

