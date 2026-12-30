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

import csv
import hashlib
path = Path(__file__).with_name("velocita-visibile.csv")
check(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n",b"\r\n")).hexdigest()
      == "8eb7e0c872de43a13e139e4acd6a77663b518ab3348cc8dbd27ac896a160a614", "SHA CSV")
rows = list(csv.DictReader(path.read_text().splitlines()))
check(len(rows)==60, "60 risposte")
for name in ("B","D","DC","F"):
    replicas = []
    for i in range(1,4):
        turns = read(f"suite-dossier/esiti/{name}-r{i}.json")["turni"][1:]
        data = [x for x in rows if x["braccio"]==name and x["rip"]==f"r{i}"]
        check(len(data)==5, name)
        for t,x in zip(turns,data):
            check(t["caso"][2:]==x["caso"] and x["byte_verificati"]=="True" and x["letture_fisiche_B"]=="0", x)
            for field,key in (("durata_s","parete_s"),("primo_visibile_s","primo_testo_s"),("ttft_s","primo_evento_s")):
                check(abs(float(x[field])-t[key])<=0.00501, x)
            n,dt,v = int(x["intervalli"]),float(x["visibile_s"]),float(x["tok_s_visibili"])
            check(n==int(x["token_visibili"])-1 and abs(n-dt*v)<=0.000501*(dt+v), x)
        replicas.append([float(x["tok_s_visibili"]) for x in data]+[
            sum(int(x["intervalli"]) for x in data)/sum(float(x["visibile_s"]) for x in data)])
    print(name, "visibili, mediana/minimo", *[f"{median(g):.3f}/{min(g):.3f}" for g in zip(*replicas)])
