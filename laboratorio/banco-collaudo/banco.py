#!/usr/bin/env python3
"""Banco di collaudo a bracci · coordinatore.

Non sa nulla di Colibrì né delle singole modifiche: legge un manifesto di campagna, chiede a un adattatore di eseguire
un braccio su un caso, conserva un checkpoint per esecuzione, riusa i checkpoint ancora validi, scarta quelli
incompatibili, verifica che il percorso della modifica sia stato davvero esercitato e produce selezione e rapporti.

  banco.py esegui   <campagna.json> [--solo ID,ID] [--ripetizioni N --motivo TIPO --nota TESTO] [--chiusura]
  banco.py rapporto <campagna.json>
  banco.py stato    <campagna.json>

Nessuna promozione automatica: l'uscita è un rapporto con una decisione proposta per braccio."""
import argparse, csv, hashlib, importlib, json, statistics, sys, time
from datetime import datetime
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))


def leggi(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def scrivi(p, d):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + '.tmp'); t.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding='utf-8'); t.replace(p)
def impronta(*parti): return hashlib.sha256(json.dumps(parti, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def ora(): return datetime.now().astimezone().isoformat(timespec='seconds')


class Campagna:
    def __init__(self, percorso, adattatore=None):
        self.percorso = Path(percorso).resolve(); self.m = leggi(self.percorso); base = self.percorso.parent
        for chiave in ('modello', 'casi', 'bracci', 'criteri'):          # ogni voce può essere un file a parte, versionato
            if isinstance(self.m[chiave], str): self.m[chiave] = leggi(base / self.m[chiave])
        self.bracci = {b['id']: b for b in self.m['bracci']['bracci']}
        self.casi = {c['id']: c for c in self.m['casi']['casi']}
        self.criteri = self.m['criteri']
        import os; ris = os.path.expandvars(self.m['risultati'])
        self.dir = Path(ris) if Path(ris).is_absolute() else (base / ris).resolve()
        self.ad = adattatore or importlib.import_module('adattatori.' + self.m['adattatore']['nome']).Adattatore(self.m['adattatore'], self.m['modello'])
        for b in self.bracci.values():
            for d in [b.get('controllo')] + b.get('dipende_da', []):
                if d and d not in self.bracci: raise SystemExit(f"braccio {b['id']}: riferimento sconosciuto {d}")

    # ---- identità di una esecuzione: cambia se cambia qualunque cosa che la renda non confrontabile
    def impronta(self, bid, cid):
        b = self.bracci[bid.split('#')[0]]
        return impronta(self.m['modello'], self.casi[cid], {k: b.get(k) for k in ('flag', 'artefatti', 'base', 'dipende_da')},
                        self.m['bracci'].get('prerequisiti'), self.m['criteri'].get('versione_metriche'), self.ad.impronta(b))

    def cartella(self, bid, cid, rip): return self.dir / cid / bid / f'r{rip}'

    def checkpoint(self, bid, cid, rip):
        """Restituisce l'esito valido già presente, oppure None. Un esito con impronta diversa viene messo da parte."""
        f = self.cartella(bid, cid, rip) / 'esito.json'
        if not f.exists(): return None
        e = leggi(f)
        if e.get('impronta') == self.impronta(bid, cid) and e.get('stato') in ('ok', 'non_esercitato'): return e
        if e.get('impronta') != self.impronta(bid, cid):
            dst = self.dir / '_invalidati' / f"{cid}-{bid}-r{rip}-{e.get('impronta', 'senza')[:12]}"
            dst.parent.mkdir(parents=True, exist_ok=True); f.parent.rename(dst)
            self.diario(f'invalidato {cid}/{bid}/r{rip}: impronta cambiata, spostato in {dst.name}')
        return None                                                     # 'errore' o 'interrotto': si riesegue

    def diario(self, riga):
        self.dir.mkdir(parents=True, exist_ok=True)
        with open(self.dir / 'diario.log', 'a', encoding='utf-8') as f: f.write(f'{ora()} {riga}\n')
        print(riga, flush=True)

    # ---- copertura: una modifica che il banco non ha eseguito non si boccia, si segna
    def copertura(self, b, contatori):
        mancanti = []
        for regola in b.get('copertura', []):
            v = contatori.get(regola['contatore'])
            if v is None or v < regola.get('min', 1) or ('max' in regola and v > regola['max']):
                mancanti.append(dict(regola, trovato=v))
        return mancanti

    def esegui_uno(self, bid, cid, rip):
        b = self.bracci[bid.split('#')[0]]; d = self.cartella(bid, cid, rip)
        gia = self.checkpoint(bid, cid, rip)
        if gia: self.diario(f'riuso {cid}/{bid}/r{rip} ({gia["stato"]})'); return gia
        d.mkdir(parents=True, exist_ok=True)
        scrivi(d / 'esito.json', dict(stato='interrotto', impronta=self.impronta(bid, cid), inizio=ora()))
        t0 = time.monotonic()
        try:
            r = self.ad.esegui(b, self.casi[cid], rip, d)            # -> dict(metriche, contatori, tempi, prove, numerica)
            manc = self.copertura(b, r.get('contatori', {}))
            stato = 'non_esercitato' if manc else 'ok'
            e = dict(stato=stato, copertura_mancante=manc, **r)
        except Exception as x:                                         # il braccio fallisce: si registra e si torna al controllo
            e = dict(stato='errore', errore=f'{type(x).__name__}: {x}')
            try: self.ad.ripristina_controllo()
            except Exception as y: e['ripristino'] = f'fallito: {y}'
        e.update(impronta=self.impronta(bid, cid), braccio=bid, caso=cid, ripetizione=rip, inizio=leggi(d / 'esito.json')['inizio'],
                 fine=ora(), durata_banco_s=round(time.monotonic() - t0, 3))
        scrivi(d / 'esito.json', e); self.diario(f'{e["stato"]} {cid}/{bid}/r{rip} in {e["durata_banco_s"]} s'); return e

    def piano(self, solo=None, ripetizioni=None, chiusura=False):
        """Un solo giro. N identifica il giro richiesto, senza riavviare quelli precedenti."""
        n = 1 if ripetizioni is None else ripetizioni
        if n < 1:
            raise ValueError("Il numero del giro deve essere positivo")
        passi = []
        ids = [i for i in self.m['bracci'].get('ordine', list(self.bracci)) if not solo or i in solo]
        ctrl = self.m['bracci']['controllo']
        giro = ids if n % 2 else [i for i in ids if i == ctrl] + [i for i in reversed(ids) if i != ctrl]
        for cid in self.m['casi'].get('ordine', list(self.casi)):
            passi += [(i, cid, n) for i in giro]
            if chiusura and ctrl in ids:
                passi.append((ctrl + '#chiusura', cid, n))
        return passi

    def esegui(self, solo=None, ripetizioni=None, motivo=None, nota='', chiusura=False):
        passi = self.piano(solo, ripetizioni, chiusura)
        n = 1 if ripetizioni is None else ripetizioni
        if n > 1 or chiusura:
            ammessi = ('anomalia', 'rumore') if n > 2 or (n == 2 and chiusura) else ('promettente', 'dubbio', 'anomalia', 'rumore')
            if motivo not in ammessi or not nota.strip():
                raise ValueError("Specificare --nota e --motivo tra " + ', '.join(ammessi))
            if n > 1 and not solo:
                raise ValueError("Indicare con --solo i bracci da confermare")
        da_fare = []
        for bid, cid, rip in passi:
            if self.checkpoint(bid, cid, rip):
                self.diario(f'riuso {cid}/{bid}/r{rip}')
                continue
            if rip == 2 and motivo not in ('anomalia', 'rumore') and self.checkpoint(bid + '#chiusura', cid, 1):
                raise ValueError(f'Controllo di chiusura già presente per {cid}/{bid}. Motivare anomalia o rumore.')
            if rip > 1 and not self.checkpoint(bid.split('#')[0], cid, rip - 1):
                raise ValueError(f'Manca il giro precedente per {cid}/{bid}')
            da_fare.append((bid, cid, rip))
        if not da_fare or (self.dir / 'FERMA').exists():
            return self.rapporto()
        if n > 1 or chiusura:
            self.diario(f'giro {n}, chiusura={chiusura}, {da_fare}: {motivo} — {nota.strip()}')
        self.diario(f'campagna {self.m["nome"]}: avvio'); t0 = time.monotonic(); self.ad.prepara(self)
        try:
            for bid, cid, rip in da_fare:
                if (self.dir / 'FERMA').exists(): self.diario('file FERMA: mi fermo al confine del braccio'); break
                self.esegui_uno(bid, cid, rip)
        finally:
            self.ad.chiudi()
        self.diario(f'campagna: fine, {time.monotonic() - t0:.0f} s reali'); return self.rapporto()

    # ---- selezione
    def esiti(self):
        out = []
        for f in sorted(self.dir.glob('*/*/r*/esito.json')):
            if '_invalidati' in f.parts: continue
            e = leggi(f)
            if e.get('braccio', '').split('#')[0] in self.bracci and e.get('impronta') == self.impronta(e['braccio'].split('#')[0], e['caso']): out.append(e)
        return out

    def rapporto(self):
        prim = self.criteri['metrica_primaria']; esiti = self.esiti(); righe = []; ctrl = self.m['bracci']['controllo']
        for cid in self.m['casi'].get('ordine', list(self.casi)):
            prim = self.casi[cid].get('metrica_primaria', self.criteri['metrica_primaria'])
            def valori(bid, stati=('ok',), prim=prim): return {e['ripetizione']: e['metriche'][prim] for e in esiti if e['caso'] == cid and e['braccio'] == bid and e['stato'] in stati}
            c = valori(ctrl); cc = valori(ctrl + '#chiusura')
            campioni = list(c.values()) + list(cc.values())
            rumore = 100 * (max(campioni) - min(campioni)) / statistics.mean(campioni) if len(campioni) > 1 else None
            deriva = [100 * (cc[r] - c[r]) / c[r] for r in c if r in cc]
            for bid, b in self.bracci.items():
                if '#' in bid: continue
                tutti = [e for e in esiti if e['caso'] == cid and e['braccio'] == bid]
                if not tutti: righe.append(dict(caso=cid, braccio=bid, decisione=b.get('stato', 'non eseguito'))); continue
                rif = b.get('controllo') or ctrl; cr = valori(rif); v = valori(bid, ('ok', 'non_esercitato'))
                coppie = [100 * (cr[r] - v[r]) / cr[r] for r in v if r in cr]
                risp = statistics.mean(coppie) if coppie else None
                num = [e.get('numerica') for e in tutti if e.get('numerica')]
                err_num = any(n.get('nan') or n.get('argmax_diversi') or (n.get('delta_max') or 0) > self.criteri.get('delta_logit_max', 0) for n in num)
                soglia = max(self.criteri.get('soglia_minima_pct', 1.0), rumore or 0)
                if any(e['stato'] == 'errore' for e in tutti): dec = 'errore di esecuzione'
                elif any(e['stato'] == 'non_esercitato' for e in tutti): dec = 'percorso non esercitato: non giudicabile'
                elif bid == ctrl: dec = 'controllo'
                elif err_num: dec = 'scartato: differenze numeriche'
                elif risp is None: dec = 'manca il controllo abbinato'
                elif risp > soglia: dec = 'promettente'
                elif risp < -soglia: dec = 'negativo'
                else: dec = 'inconcludente'
                limiti = [l for l in b.get('limiti_noti', [])]
                righe.append(dict(caso=cid, metrica=prim, braccio=bid, etichetta=b.get('etichetta'), controllo=rif, n=len(v), valore=statistics.mean(v.values()) if v else None,
                                  risparmio_pct=risp, min_pct=min(coppie) if coppie else None, max_pct=max(coppie) if coppie else None, rumore_controllo_pct=rumore,
                                  deriva_controllo_pct=statistics.mean(deriva) if deriva else None, decisione=dec, limiti=limiti,
                                  contatori=tutti[-1].get('contatori'), metriche=tutti[-1].get('metriche'), numerica=num[-1] if num else None))
        rap = dict(campagna=self.m['nome'], generato=ora(), metrica_primaria=prim, formula='100 × (controllo − variante) / controllo', righe=righe)
        d = self.dir / 'rapporto'; scrivi(d / 'rapporto.json', rap)
        campi = ['caso', 'braccio', 'controllo', 'n', 'valore', 'risparmio_pct', 'min_pct', 'max_pct', 'rumore_controllo_pct', 'deriva_controllo_pct', 'decisione']
        with open(d / 'rapporto.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, campi, extrasaction='ignore'); w.writeheader(); w.writerows(righe)
        def n(x, p=2): return '—' if x is None else f'{x:.{p}f}'
        md = [f"# {self.m['nome']}", '', f"Generato {rap['generato']}. Metrica primaria `{prim}`; risparmio = {rap['formula']}.", '',
              '| caso | braccio | controllo | n | valore | risparmio % | min…max % | rumore controllo % | decisione |', '|---|---|---|---|---|---|---|---|---|']
        md += [f"| {r['caso']} | {r['braccio']} | {r.get('controllo', '—')} | {r.get('n', 0)} | {n(r.get('valore'))} | {n(r.get('risparmio_pct'))} | {n(r.get('min_pct'))}…{n(r.get('max_pct'))} | {n(r.get('rumore_controllo_pct'))} | {r['decisione']}{' · limite: ' + '; '.join(r['limiti']) if r.get('limiti') else ''} |" for r in righe]
        (d / 'rapporto.md').write_text('\n'.join(md) + '\n', encoding='utf-8'); return rap


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('azione', choices=('esegui', 'rapporto', 'stato')); ap.add_argument('campagna')
    ap.add_argument('--solo'); ap.add_argument('--ripetizioni', type=int)
    ap.add_argument('--motivo', choices=('promettente', 'dubbio', 'anomalia', 'rumore'))
    ap.add_argument('--nota', default='')
    ap.add_argument('--chiusura', action='store_true')
    a = ap.parse_args(); c = Campagna(a.campagna)
    if a.azione == 'esegui':
        try:
            c.esegui(a.solo.split(',') if a.solo else None, a.ripetizioni, a.motivo, a.nota, a.chiusura)
        except ValueError as exc:
            ap.error(str(exc))
    elif a.azione == 'rapporto': c.rapporto(); print((c.dir / 'rapporto' / 'rapporto.md').read_text())
    else:
        for bid, cid, rip in c.piano(a.solo.split(',') if a.solo else None, a.ripetizioni, a.chiusura):
            f = c.cartella(bid, cid, rip) / 'esito.json'; print(cid, bid, f'r{rip}', leggi(f)['stato'] if f.exists() else 'da fare')
if __name__ == '__main__': main()
