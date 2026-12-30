# Addendum al rapporto 024 · rettifica della qualità · 24/12/2026 10:46 CET

Questo addendum non modifica il rapporto originale. Gli originali sono conservati con i loro hash in `esecuzioni/O025-fedelta-seed-prompt/originali/`:
- `024-split-misto-turno-reale.md`: sha256 f95ad27afd97cea46b18b0e799bef2f4a7f6d03ea6b0ed44cebc98ace10f392a
- `stato-O024.json`: sha256 c7e103c4ed58048dfae0171b5e8d2dffa58920552f84e823c9f33523f4982a11

## Rettifica
- **Verbale: NON qualificato.** La frase «a partire dalla prossima riunione» introduce una decorrenza che la fonte non contiene. Viola il criterio sulle date dichiarato nel manifest congelato (`manifest-024.json`, campo `qualita`: «verbale contro i fatti della fonte (controesempi noti: … date)»). Il controllo automatico «venerdì/verde» non verifica questo punto. Nel rapporto 024 avevo scritto «accettabile con riserva»: quella qualifica è ritirata.
- **Attribuzione: aperta.** La variabilità fra R1 e R2 non dimostra che l'errore non sia attribuibile alla patch; ritiro anche la frase «non è attribuibile alla patch» del rapporto 024.
- **«dalla prossima riunione» è anche il primo controesempio di O024.**

## Esiti distinti
- **Prestazioni: 5/5** casi a caldo sopra 15 tok/s visibili (minimo 15,14; mediana 15,83; aggregata 15,64 su 870 intervalli). Invariato.
- **Qualità: 4/5** casi a caldo qualificati. Il denominatore è 5; il verbale è escluso.

## Verifica diretta degli altri casi su prompt e risposta (O025)
- **Mele** (controllo, fuori dai cinque): 40 − 5 − 12 + 9 = 32. Corretto.
- **Magazzino:** 17 × 23 = 391; 391 − 148 = 243; 243 + 35 = 278. La verifica 391 + 35 − 148 = 278 è corretta.
- **Acqua:** 126 + 84 = 210; 210 : 7 = 30; 7 × 30 = 210. La spiegazione dell'uguaglianza è coerente con «bidoni uguali». Corretto.
- **Python:** `primo_unico` con `Counter` e scansione in ordine. L'esecuzione in un contenitore senza rete supera 6/6 casi (pepeo→o, radar→d, aabb→None, ''→None, aabccdez→b, èèò→ò). L'esempio 'pepeo' → 'o' è corretto.
- **Richiamo:** reparto restauro, responsabile Mara, contrassegno Ginestra, come nella fonte. La spiegazione cita la frase della fonte. Corretto.
- **Nessun altro errore riscontrato.**
