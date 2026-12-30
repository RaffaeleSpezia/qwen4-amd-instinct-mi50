"""Controllo offline dei caricamenti. Uso: python3 controlla_residenza.py [eventi.json]
Senza parametri usa le 12 sessioni storiche. Il codice 2 indica verifica non superata.
"""
import json
import sys
from pathlib import Path

def controlla(events):
    if len(events) < 3 or len({e['braccio'] for e in events}) < 2:
        raise ValueError('serve almeno una sequenza controllo-variante-controllo')
    first = events[0]
    if first['braccio'] != 'B' or events[-1]['braccio'] != 'B':
        raise ValueError('richiesto B iniziale e finale')
    keys = ('boot_id', 'pid', 'start_ticks', 'pesi_sha256', 'mappa_sha256')
    for key in keys:
        if not first[key] or any(e[key] != first[key] for e in events):
            raise ValueError('identità cambiata o mancante: ' + key)
    changes = 0
    for i, e in enumerate(events):
        if i and events[i-1]['braccio'] != e['braccio']:
            changes += 1
        for key in ('reset_ok','numerica_ok','code_vuote','copertura_ok'):
            if e[key] is not True:
                raise ValueError(f"{i}: {key}")
        for key in ('letture_pesi_B','swap_out_B','page_out'):
            if type(e[key]) is not int or e[key] != 0:
                raise ValueError(f"{i}: {key}")
        if i and e['inizio_ns'] != events[i-1]['fine_ns']:
            raise ValueError('intervallo non coperto')
        if e['fine_ns'] <= e['inizio_ns']:
            raise ValueError('durata non valida')
    if changes < 2:
        raise ValueError('cambi insufficienti')
    return changes

def storico():
    root = Path(__file__).resolve().parent / 'rapporti/suite-dossier/esiti'
    runs = [json.loads((root / f'{arm}-r{i}.json').read_text(encoding='utf8'))
            for arm in ('B','D','DC','F') for i in (1,2,3)]
    data = [r['tempi']['caricamento_letture_B'] for r in runs]
    print('Letture di avvio in GiB:', round(sum(data)/2**30, 2))
    print('Letture nei 60 turni in byte:', sum(t['letture_processo_B']
          for r in runs for t in r['turni'][1:]))
    print('Cambi registrati:', sorted(set(r['tempi']['cambio_braccio'] for r in runs)))
    print('Riferimento storico, persistenza non certificata.')

if __name__ == '__main__':
    if len(sys.argv) == 1:
        storico()
    else:
        try:
            n = controlla(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
        except (ValueError, KeyError, TypeError, OSError) as exc:
            print('Verifica fallita:', exc)
            sys.exit(2)
        print('Traccia coerente, cambi verificati:', n)
