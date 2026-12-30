
## Magazzino (primo turno dopo mele)

| Braccio | n | token | token/s complessivi (media) | min…max | risparmio di tempo per token % (coppie) | decode ms/token | passi | primo evento s | primo testo s | promozioni | saltate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 3 | 422/422/422 | 11,07 | 11,01…11,13 | 0,0 (0,0 / 0,0 / 0,0) | 57,4 | 173 | 6,71 | 27,65 | 2417 | 16244 |
| D | 3 | 422/422/422 | 11,32 | 11,26…11,36 | 2,2 (2,0 / 1,7 / 2,9) | 54,6 | 174 | 6,76 | 27,68 | 4117 | 0 |
| DC | 3 | 422/422/422 | 11,64 | 11,56…11,72 | 4,9 (3,7 / 5,5 / 5,6) | 52,6 | 173 | 6,68 | 27,03 | 4117 | 0 |
| F | 3 | 422/422/422 | 11,81 | 11,78…11,85 | 6,3 (5,5 / 6,5 / 6,7) | 51,4 | 171 | 6,61 | 26,81 | 4142 | 0 |

## Cinque richieste a caldo

| Braccio | n | token | token/s complessivi (media) | min…max | risparmio di tempo per token % (coppie) | decode ms/token | passi | primo evento s | primo testo s | promozioni | saltate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 3 | 1749/1629/1830 | 9,97 | 9,85…10,10 | 0,0 (0,0 / 0,0 / 0,0) | 67,1 | 708 | 7,33 | 26,18 | 32 | 300812 |
| D | 3 | 1727/1653/1923 | 11,59 | 11,51…11,67 | 14,0 (15,6 / 12,2 / 14,1) | 51,8 | 681 | 7,39 | 23,49 | 14528 | 0 |
| DC | 3 | 1448/1554/1715 | 11,67 | 11,55…11,78 | 14,6 (15,6 / 12,5 / 15,6) | 49,5 | 601 | 7,45 | 20,75 | 12983 | 0 |
| F | 3 | 1610/2037/1451 | 11,88 | 11,69…12,09 | 16,1 (16,9 / 16,4 / 15,0) | 48,5 | 657 | 7,44 | 22,05 | 13758 | 0 |

## Per richiesta (media delle ripetizioni): token/s complessivi

| Richiesta | B | D | DC | F |
|---|---|---|---|---|
| 1-it-magazzino | 11,07 | 11,32 | 11,64 | 11,81 |
| 2-val-acqua | 10,91 | 12,05 | 12,68 | 12,82 |
| 3-val-python | 10,14 | 12,47 | 12,37 | 12,60 |
| 4-val-richiamo | 9,37 | 9,50 | 9,67 | 9,90 |
| 5-val-verbale | 9,16 | 11,40 | 11,29 | 11,58 |
