"""Ricalcola REV03 senza inferenza. Python 3, sola libreria standard."""
import json
from pathlib import Path
from statistics import mean, median
from math import isclose

root = Path(__file__).resolve().parents[2] / "laboratorio/banco-collaudo/rapporti"
def read(path):
    return json.loads((root / path).read_text(encoding="utf-8"))

def rate(turns):
    return sum(t["token"] for t in turns) / sum(t["parete_s"] for t in turns)

def check(value, message):
    if not value:
        raise ValueError(message)

a = read("upstream/A-r1.json")["turni"][1]
print("A Magazzino", round(rate([a]), 3))
tot = 0
baseline = None
for name in ("B","D","DC","F"):
    runs = [read(f"suite-dossier/esiti/{name}-r{i}.json") for i in range(1,4)]
    cases = [r["turni"][1:] for r in runs]
    for r, turns in zip(runs, cases):
        check(r["stato"] == "ok" and len(turns)==5, name)
        check(turns[0]["token"]==422 and "magazzino" in turns[0]["caso"], name)
        check(all(t["letture_processo_B"]==0 for t in turns), "letture in generazione")
        tot += r["tempi"]["caricamento_letture_B"]
    print("Magazzino, dal primo testo al DONE, 147 token visibili per turno", 
          round(3*146/sum(row[0]["parete_s"]-row[0]["primo_testo_s"] for row in cases), 2))
    rates = [rate(row) for row in cases]
    reported = read("suite-dossier/suite-per-token.json")[name]["Cinque richieste a caldo"]["token_al_s"]
    check(len(reported)==3 and all(isclose(x,y) for x,y in zip([rate(row[1:]) for row in cases],reported)), name)
    print("Promozioni e salti medi sui cinque", *[mean(sum(t[k] for t in row) for row in cases) for k in ("promozioni","promozioni_saltate")])
    if baseline is None:
        baseline = rates
    gains = [100*(1-b/v) for b,v in zip(baseline,rates)]
    print(name, "medie per caso", *[round(mean(rate([t]) for t in group),2) for group in zip(*cases)])
    print("suite media, mediana, minimo, aggregata e risparmio medio %", *[
        round(v,3) for v in (mean(rates),median(rates),min(rates),rate(sum(cases,[])),mean(gains))])
print("Letture di avvio GiB", round(tot/2**30,2))
