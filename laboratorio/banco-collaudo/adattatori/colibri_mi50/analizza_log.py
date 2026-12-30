"""Adattatore Colibrì MI50 · lettura di una sessione (motore.log + cartelle dei turni).
I contatori del motore sono cumulativi nel processo: qui diventano differenze per turno."""
import json, re
from pathlib import Path

def _num(rx, txt, cast=float):
    m = re.search(rx, txt); return cast(m.group(1)) if m else None

CUM = dict(attesa_device_ms=(r'([\d.]+) ms waiting for the device', float), frame=(r'forwards, (\d+) frames', int),
           copie_ram_vram=(r'\| uploads (\d+) \(', int), copie_ram_vram_GiB=(r'\| uploads \d+ \(([\d.]+) GiB', float),
           sfratti=(r'evictions (\d+)', int), promozioni_saltate=(r'skipped (\d+) queue', int), promozioni=(r'(\d+) moved up to the device', int),
           riusi_chiesti=(r'allocation reuse requested (\d+)', int), riusi_copiati=(r'allocation reuse requested \d+, copied (\d+)', int),
           riusi_falliti=(r'copied \d+, failed (\d+)', int), split_chiamate=(r'chiamate_split=(\d+)', int), staging_chiamate=(r'chiamate_staging=(\d+)', int),
           split_fuori_verifica=(r'idonee_fuori_verify=(\d+)', int))

def leggi(d):
    d = Path(d); run = json.loads((d / 'run.json').read_text()) if (d / 'run.json').exists() else {}
    blocchi, cur = [], []
    for l in (d / 'motore.log').read_text(errors='replace').splitlines():
        if l.startswith('turn_closed'): blocchi.append('\n'.join(cur)); cur = []
        else: cur.append(l)
    prev = {k: 0 for k in CUM}; turni = []
    for i, c in enumerate(sorted(x for x in d.iterdir() if x.is_dir() and x.name[0].isdigit())):
        if not (c / 'result.json').exists() or i >= len(blocchi): break
        r = json.loads((c / 'result.json').read_text()); txt = blocchi[i]
        if (c / 'tokens.tsv').exists(): tok = [l.split('\t') for l in (c / 'tokens.tsv').read_text().splitlines()]; ts = [float(x[0]) for x in tok]
        else:                              # senza registro dei token: conteggio da usage, tempi dagli eventi del flusso, ID non disponibili
            tok = [(0, i, -1) for i in range(r['usage']['completion_tokens'])]; ts = [r['first_output_delta_s'], r['last_output_delta_s']]
        e = dict(caso=c.name, token=len(tok), ids=[int(x[2]) for x in tok], parete_s=r['elapsed_s'], primo_evento_s=r['first_output_delta_s'], primo_testo_s=r.get('first_text_s'),
                 replay_s=ts[-1] - ts[0], cpu_s=r.get('cpu_s'), letture_processo_B=r.get('read_bytes'),
                 forward_decode=_num(r'request decode: (\d+) forwards', txt, int), forward_prefill=_num(r'request prefill: (\d+) forwards', txt, int),
                 decode_s=_num(r'request decode: \d+ forwards\n(?:.*\n)*?.*?resident-mm\s+([\d.]+) s', txt),
                 prefill_s=_num(r'request prefill: \d+ forwards\n(?:.*\n)*?.*?resident-mm\s+([\d.]+) s', txt),
                 bozze=_num(r'acceptance [\d.]+% \((\d+/\d+) drafts\) \| wiring', txt, str),
                 esperti_instradati=_num(r'this turn \d+ of (\d+)\)', txt, int), esperti_su_device=_num(r'this turn (\d+) of \d+\)', txt, int),
                 hit_ram_cpu=_num(r'CPU RAM hits (\d+)', txt, int), caricamenti_disco=_num(r'disk loads (\d+)', txt, int),
                 in_hbm_pct_cumulato=_num(r"of the chain's routed experts ([\d.]+)% in the device", txt))
        for k, (rx, cast) in CUM.items():
            v = _num(rx, txt, cast); e[k] = None if v is None else round(v - prev[k], 3); prev[k] = v if v is not None else prev[k]
        nf = d / 'forzati' / f'turno-{i:03d}.num'
        e['logit'] = [l.split('\t') for l in nf.read_text().splitlines()] if nf.exists() else None
        turni.append(e)
    return dict(run=run, turni=turni, avvio=json.loads((d / 'avvio.json').read_text()) if (d / 'avvio.json').exists() else {})

def numerica(t, c):
    """Logit registrati a ogni posizione imposta (ID, argmax, logit dell'ID, logit massimo) contro il controllo, stesso turno."""
    if not t.get('logit') or not c.get('logit'): return None
    n = min(len(t['logit']), len(c['logit'])); fx = float.fromhex
    dv = [abs(fx(t['logit'][i][j]) - fx(c['logit'][i][j])) for i in range(n) for j in (3, 4)]
    return dict(posizioni=n, posizioni_attese=len(c['logit']), argmax_diversi=sum(t['logit'][i][2] != c['logit'][i][2] for i in range(n)),
                delta_max=max(dv) if dv else None, valori_identici=sum(1 for x in dv if x == 0), valori=len(dv),
                nan=sum(1 for i in range(n) for j in (3, 4) if fx(t['logit'][i][j]) != fx(t['logit'][i][j])),
                id_uguali=t['ids'] == c['ids'], instradati_uguali=t['esperti_instradati'] == c['esperti_instradati'])
