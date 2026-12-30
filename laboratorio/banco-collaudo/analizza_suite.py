#!/usr/bin/env python3
"""Rapporto della suite in generazione libera: i bracci producono risposte di lunghezza diversa, quindi il confronto è per token.
Uso: BANCO_REV03=... python3 -I analizza_suite.py manifesti/campagna-suite.json > rapporti/suite-dossier/RAPPORTO-dati.md"""
import json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import banco
c = banco.Campagna(sys.argv[1]); es = [e for e in c.esiti() if e['stato'] == 'ok']; ctrl = c.m['bracci']['controllo']
bracci = [b for b in c.m['bracci']['ordine'] if any(e['braccio'] == b for e in es)]
def sess(b): return {e['ripetizione']: e for e in es if e['braccio'] == b}
def tot(e, caldo=True):
    base = e['turni']
    attesi = ['it-mele', 'it-magazzino', 'val-acqua', 'val-python', 'val-richiamo', 'val-verbale']
    if [x['caso'].split('-', 1)[-1] for x in base] != attesi:
        raise ValueError("Suite incompleta o ordine inatteso")
    t = base[1:] if caldo else base[1:2]
    return dict(token=sum(x['token'] for x in t), parete=sum(x['parete_s'] for x in t), decode=sum(x['decode_s'] or 0 for x in t), fw=sum(x['forward_decode'] or 0 for x in t),
                primo=st.mean(x['primo_evento_s'] for x in t), testo=st.mean(x['primo_testo_s'] for x in t if x.get('primo_testo_s') is not None),
                promo=sum(x['promozioni'] or 0 for x in t), salt=sum(x['promozioni_saltate'] or 0 for x in t))
def f(x, p=2): return '—' if x is None else f'{x:.{p}f}'.replace('.', ',')
out = {}
for nome, caldo in (('Magazzino (primo turno dopo mele)', False), ('Cinque richieste a caldo', True)):
    print(f'\n## {nome}\n\n| Braccio | n | token | token/s complessivi (media) | min…max | risparmio di tempo per token % (coppie) | resident-mm in decode ms/token | passi | primo evento s | primo testo s | promozioni | saltate |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
    C = {r: tot(e, caldo) for r, e in sess(ctrl).items()}
    for b in bracci:
        T = {r: tot(e, caldo) for r, e in sess(b).items()}
        if not T: continue
        tps = [t['token'] / t['parete'] for t in T.values()]
        cop = [100 * (C[r]['parete'] / C[r]['token'] - T[r]['parete'] / T[r]['token']) / (C[r]['parete'] / C[r]['token']) for r in T if r in C]
        m = lambda k: st.mean(t[k] for t in T.values())
        out.setdefault(b, {})[nome] = dict(n=len(T), token_al_s=tps, risparmio_per_token_pct=cop)
        print(f"| {b} | {len(T)} | {'/'.join(str(t['token']) for t in T.values())} | {f(st.mean(tps))} | {f(min(tps))}…{f(max(tps))} | {f(st.mean(cop), 1) if cop else '—'} ({' / '.join(f(x, 1) for x in cop)}) | {f(1000 * m('decode') / m('token'), 1)} | {f(m('fw'), 0)} | {f(m('primo'))} | {f(m('testo'))} | {f(m('promo'), 0)} | {f(m('salt'), 0)} |")
print('\n## Per richiesta (media delle ripetizioni): token/s complessivi\n\n| Richiesta | ' + ' | '.join(bracci) + ' |\n|---|' + '---|' * len(bracci))
for i in range(1, 6 + 0):
    riga = []
    for b in bracci:
        v = [e['turni'][i]['token'] / e['turni'][i]['parete_s'] for e in sess(b).values() if len(e['turni']) > i]
        riga.append(f(st.mean(v)) if v else '—')
    nome = next(iter(sess(bracci[0]).values()))['turni'][i]['caso']
    print(f'| {nome} | ' + ' | '.join(riga) + ' |')
Path(c.dir / 'rapporto').mkdir(exist_ok=True); (c.dir / 'rapporto' / 'suite-per-token.json').write_text(json.dumps(out, indent=1))
