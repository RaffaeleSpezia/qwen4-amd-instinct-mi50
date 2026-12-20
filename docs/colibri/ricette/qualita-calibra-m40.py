"""Reproduce the numeric example in the calibration answer using its exact CSV."""
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import pandas as pd

root = Path(__file__).resolve().parents[1]
folder = root.parent/'A/mtp-pool-diretto-q8-q51-intero-gu-probabilita-ordine-down-stabile-calibra-m40'
fit = json.loads((root/'catalogo/m40-calibrazione-indipendente.json').read_bytes())
texts = {}
for name, record in fit['casi'].items():
    raw = (folder/name/'answer.txt').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == record['risposta_sha256']
    texts[name] = raw.decode()

csv_answer = texts['corpus-dati']
source = re.search(r'```csv\n([^`]+?)\n```', csv_answer)[1]+'\n'
assert source == 'misura\n8\n\n0\n10\n' and '4.5' in csv_answer
assert 'pd.read_csv("misure.csv")' in csv_answer and 'df["misura"].fillna(0).mean()' in csv_answer
column = pd.read_csv(StringIO(source))['misura']
assert column.tolist() == [8, 0, 10] and column.mean() == column.fillna(0).mean() == 6.
assert 'Il nome della rosa' in texts['corpus-biblioteca']
assert 'sul marciapiede antistante' in texts['corpus-fermata'] and 'cartello' in texts['corpus-fermata']
out = dict(pandas=pd.__version__, dati_csv=source, valori_letti=column.tolist(), media=float(column.mean()),
           media_dopo_fillna=float(column.fillna(0).mean()), media_dopo_fillna_dichiarata=4.5,
           esiti={'corpus-biblioteca':'Distingue prestito immediato e prenotazione, con esempio coerente.',
                  'corpus-dati':'Concetto e calcolo a mano corretti. Il CSV nel codice ha una riga bianca, saltata dal lettore predefinito. Il secondo output dichiarato è errato.',
                  'corpus-fermata':'Riporta deviazione in via Olmi e fermata presso il municipio. Specifica marciapiede di fronte all’ingresso e cartello con le linee senza riscontro nella richiesta.'},
           risposte_sha256={k:v['risposta_sha256'] for k,v in fit['casi'].items()})
(root/'catalogo/m40-calibrazione-qualita.json').write_text(json.dumps(out, indent=2, ensure_ascii=False)+'\n')
