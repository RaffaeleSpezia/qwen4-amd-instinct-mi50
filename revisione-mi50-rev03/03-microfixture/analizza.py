"""O021 · differenze appaiate variante - controllo per giro e collocazione (µs per MoE a parete, incluso registrazione, submit e attesa)."""
import json, re, statistics as st, sys
from pathlib import Path
L = Path(sys.argv[1]); rec = {}
for l in (L / 'gpu.log').read_text().splitlines():
    m = re.match(r'round=(-?\d+) place=(\d) ram_slots=(\d+) arm=(\d) us=([\d.]+) L2=(\S+) identical=(\d) hid_identical=(\d)', l)
    if m: rec[(int(m[1]), int(m[2]), int(m[4]))] = dict(us=float(m[5]), L2=float(m[6]), ok=m[7] == '1' and m[8] == '1', ram_slots=int(m[3]))
giri = sorted({r for r, p, a in rec if r >= 0})
out = dict(giri=len(giri), tutte_identiche=all(v['ok'] for v in rec.values()), L2_max=max(v['L2'] for v in rec.values()), collocazioni={})
nomi = {0: 'tutto HBM (0/40 coppie dalla RAM)', 1: 'misto reale (6/40 coppie, 4 esperti dalla RAM)', 2: 'tutto RAM (40/40)'}
for p in (0, 1, 2):
    c = [rec[(r, p, 0)]['us'] for r in giri]; v = [rec[(r, p, 1)]['us'] for r in giri]; d = [b - a for a, b in zip(c, v)]
    q = lambda xs: [round(sorted(xs)[len(xs) // 4], 2), round(sorted(xs)[3 * len(xs) // 4], 2)]
    out['collocazioni'][nomi[p]] = dict(controllo_us=dict(mediana=round(st.median(c), 2), iqr=q(c), min=min(c), max=max(c)),
        variante_us=dict(mediana=round(st.median(v), 2), iqr=q(v), min=min(v), max=max(v)),
        differenza_us=dict(mediana=round(st.median(d), 2), iqr=q(d), min=round(min(d), 2), max=round(max(d), 2), negativi=sum(x < 0 for x in d), positivi=sum(x > 0 for x in d)),
        relativa=round(st.median(d) / st.median(c), 4))
out['tutti'] = {f'{r}-{p}-{a}': v for (r, p, a), v in sorted(rec.items())}
print(json.dumps(out, indent=1, ensure_ascii=False))
