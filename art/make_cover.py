#!/usr/bin/env python3
"""Genera la copertina del progetto da dati reali dell'esperimento.

Serie tracciata: numero medio di esperti condivisi (su 8 selezionati fra 256)
per ciascuno dei 40 strati, mediato sulle 48 posizioni del messaggio utente
italiano. Fonte: evidence/routing/comparison.json, campo pairs[*].layers[*].common
diviso per 48.
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "evidence/routing/comparison.json").read_text())
series = lambda pair: [r["common"] / 48.0 for r in DATA["pairs"][pair]["layers"]]
AGREE, DIVERGE = series("cpu-rocm/it"), series("rocm-vulkan/it")
N = len(AGREE)

W, H = 1280, 640
PX, PY, PW, PH = 150, 158, 850, 252                  # area del grafico
BG, HAIR, GRID = "#0A0E14", "#1A2432", "#16202C"
MUTED, TEXT, DIM = "#6E7D8C", "#E6EDF3", "#3C4C5E"
TEAL, AMBER = "#5FD4C4", "#F0862E"
MONO  = "ui-monospace,'SF Mono','DejaVu Sans Mono',Menlo,Consolas,monospace"
SERIF = "'Iowan Old Style','Palatino Linotype','DejaVu Serif',Georgia,serif"

x = lambda i: PX + i * PW / (N - 1)
y = lambda v: PY + PH - (v / 8.0) * PH
pth = lambda vals: "M " + " L ".join(f"{x(i):.1f} {y(v):.1f}" for i, v in enumerate(vals))

S = {
 "it": dict(
   sub="Vega 20 · gfx906 · RADV 24.2 · llama.cpp 74e7f44 · contesto 1 048 576 token",
   ylab="esperti in comune, su 8 scelti fra 256", xlab="strato",
   start="allo strato 0 scelgono gli stessi 8 esperti",
   la="CPU ∩ ROCm", lb="ROCm ∩ VULKAN",
   ann=["dal secondo strato in poi ne condividono meno di cinque.",
        "a monte, le proiezioni gate e up in IQ4_XS sbagliano",
        "del 67,72% e del 71,67%, perdendo metà della loro grandezza."],
   sent=("« … Vende 148 pezzi e ", "ne", " riacquista 35 »"),
   gloss="«ne» è il partitivo italiano  —  ed è anche la particella di negazione friulana",
   g1="letto come partitivo", g2="letto come negazione",
   foot1="un errore aritmetico diventa un errore di significato",
   foot2="la correzione è una variabile d'ambiente"),
 "en": dict(
   sub="Vega 20 · gfx906 · RADV 24.2 · llama.cpp 74e7f44 · 1 048 576-token context",
   ylab="experts in common, of 8 chosen from 256", xlab="layer",
   start="at layer 0 they choose the same 8 experts",
   la="CPU ∩ ROCm", lb="ROCm ∩ VULKAN",
   ann=["from the second layer on, they share fewer than five.",
        "upstream, the IQ4_XS gate and up projections are wrong",
        "by 67.72% and 71.67%, losing half their magnitude."],
   sent=("« … Vende 148 pezzi e ", "ne", " riacquista 35 »"),
   gloss="italian  ·  “and buys back 35 of them”  —  «ne» is also the Friulian negation particle",
   g1="read as a partitive", g2="read as a negation",
   foot1="an arithmetic error becomes an error of meaning",
   foot2="the fix is one environment variable"),
}

def build(lang):
    s, o = S[lang], []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-label="Qwen4-35B-A3B on AMD Instinct MI50 — expert agreement across 40 layers">')
    a(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
    a(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" fill="none" stroke="{HAIR}"/>')

    # testata
    a(f'<text x="48" y="62" font-family="{MONO}" font-size="27" font-weight="700" '
      f'letter-spacing="1.4" fill="{TEXT}">QWEN4-35B-A3B'
      f'<tspan fill="{DIM}" dx="14">·</tspan><tspan dx="14">AMD INSTINCT MI50</tspan></text>')
    a(f'<text x="48" y="88" font-family="{MONO}" font-size="12.5" letter-spacing="0.3" '
      f'fill="{MUTED}">{s["sub"]}</text>')
    a(f'<line x1="48" y1="108" x2="{W-48}" y2="108" stroke="{HAIR}"/>')
    a(f'<text transform="translate(104 {PY+PH/2:.1f}) rotate(-90)" text-anchor="middle" '
      f'font-family="{MONO}" font-size="11" letter-spacing="0.7" fill="{DIM}">'
      f'{s["ylab"].upper()}</text>')

    # griglia
    for v in (0, 2, 4, 6, 8):
        yy = y(v)
        a(f'<line x1="{PX}" y1="{yy:.1f}" x2="{PX+PW}" y2="{yy:.1f}" stroke="{GRID}" '
          f'stroke-dasharray="1 5"/>')
        a(f'<text x="{PX-13}" y="{yy+4:.1f}" font-family="{MONO}" font-size="12" '
          f'fill="{MUTED}" text-anchor="end">{v}</text>')
    for i in (0, 10, 20, 30, 39):
        a(f'<line x1="{x(i):.1f}" y1="{PY+PH}" x2="{x(i):.1f}" y2="{PY+PH+6}" stroke="{DIM}"/>')
        a(f'<text x="{x(i):.1f}" y="{PY+PH+23}" font-family="{MONO}" font-size="12" '
          f'fill="{MUTED}" text-anchor="middle">{i}</text>')
    a(f'<text x="{PX+PW+26:.1f}" y="{PY+PH+23}" font-family="{MONO}" font-size="12" '
      f'fill="{DIM}">{s["xlab"]}</text>')

    # banda fra le curve: quello che si perde
    band = pth(AGREE) + " L " + " L ".join(
        f"{x(i):.1f} {y(v):.1f}" for i, v in reversed(list(enumerate(DIVERGE)))) + " Z"
    a(f'<path d="{band}" fill="{AMBER}" fill-opacity="0.09"/>')

    # serie
    a(f'<path d="{pth(AGREE)}" fill="none" stroke="{TEAL}" stroke-width="2.3" '
      f'stroke-linejoin="round" stroke-linecap="round"/>')
    a(f'<path d="{pth(DIVERGE)}" fill="none" stroke="{AMBER}" stroke-width="3.3" '
      f'stroke-linejoin="round" stroke-linecap="round"/>')
    for i, v in enumerate(DIVERGE):
        a(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="1.9" fill="{AMBER}" fill-opacity="0.8"/>')

    # etichette delle serie, in coda
    a(f'<text x="{x(39)+16:.1f}" y="{y(AGREE[-1])+4:.1f}" font-family="{MONO}" font-size="13" '
      f'font-weight="600" fill="{TEAL}">{s["la"]}</text>')
    a(f'<text x="{x(39)+16:.1f}" y="{y(DIVERGE[-1])+4:.1f}" font-family="{MONO}" font-size="13" '
      f'font-weight="700" fill="{AMBER}">{s["lb"]}</text>')

    # il punto di partenza condiviso
    a(f'<circle cx="{x(0):.1f}" cy="{y(8):.1f}" r="6" fill="{BG}" stroke="{TEXT}" stroke-width="1.7"/>')
    a(f'<line x1="{x(0):.1f}" y1="{y(8)-10:.1f}" x2="{x(0):.1f}" y2="{y(8)-18:.1f}" stroke="{DIM}"/>')
    a(f'<text x="{x(0):.1f}" y="{y(8)-26:.1f}" font-family="{MONO}" font-size="12" '
      f'fill="{MUTED}">{s["start"]}</text>')

    # annotazione nello spazio sotto le curve
    kx, ky = x(2), y(DIVERGE[2])
    tx, ty = kx + 66, PY + PH - 62
    a(f'<circle cx="{kx:.1f}" cy="{ky:.1f}" r="3.2" fill="{AMBER}"/>')
    a(f'<path d="M {kx:.1f} {ky+9:.1f} L {kx:.1f} {ty-4:.1f} L {tx-14:.1f} {ty-4:.1f}" '
      f'fill="none" stroke="{DIM}" stroke-width="1.1"/>')
    for k, line in enumerate(s["ann"]):
        a(f'<text x="{tx:.1f}" y="{ty+k*20:.1f}" font-family="{MONO}" font-size="12.5" '
          f'font-weight="{"700" if k else "400"}" '
          f'fill="{AMBER if k else MUTED}">{line}</text>')

    # fascia bassa
    a(f'<line x1="48" y1="458" x2="{W-48}" y2="458" stroke="{HAIR}"/>')
    pre, mid, post = s["sent"]
    a(f'<text x="48" y="500" font-family="{SERIF}" font-size="25" fill="{TEXT}">{pre}'
      f'<tspan fill="{AMBER}" font-weight="700" font-style="italic">{mid}</tspan>{post}</text>')

    a(f'<text x="48" y="526" font-family="{MONO}" font-size="12" fill="{MUTED}">{s["gloss"]}</text>')
    for i, (lab, val, col) in enumerate(((s["g1"], "278", TEAL), (s["g2"], "243", AMBER))):
        bx = 48 + i * 300
        a(f'<text x="{bx}" y="556" font-family="{MONO}" font-size="11.5" letter-spacing="0.6" '
          f'fill="{MUTED}">{lab.upper()}</text>')
        a(f'<text x="{bx}" y="598" font-family="{MONO}" font-size="40" font-weight="700" '
          f'fill="{col}">{val}</text>')
    a(f'<line x1="318" y1="538" x2="318" y2="604" stroke="{HAIR}"/>')

    a(f'<text x="{W-48}" y="566" font-family="{MONO}" font-size="12.5" fill="{MUTED}" '
      f'text-anchor="end">{s["foot1"]}</text>')
    a(f'<text x="{W-48}" y="590" font-family="{MONO}" font-size="12.5" fill="{MUTED}" '
      f'text-anchor="end">{s["foot2"]}</text>')
    a('</svg>')
    return "\n".join(o)

for lang, name in (("en", "cover.svg"), ("it", "cover-it.svg")):
    (ROOT / "art" / name).write_text(build(lang), encoding="utf-8")
    print(name, "ok")
