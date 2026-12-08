#!/usr/bin/env python3
"""Copertina del progetto: la scheda MI50 in primo piano, i dati dietro.

Lo sfondo non e' decorazione: e' la serie reale del numero medio di esperti
condivisi (su 8 selezionati fra 256) per ciascuno dei 40 strati, mediata sulle
48 posizioni del messaggio utente italiano. Fonte: evidence/routing/comparison.json,
campo pairs[*].layers[*].common diviso 48. La scheda e' un disegno originale.
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "evidence/routing/comparison.json").read_text())
srs = lambda p: [r["common"] / 48.0 for r in DATA["pairs"][p]["layers"]]
AGREE, DIVERGE = srs("cpu-rocm/it"), srs("rocm-vulkan/it")
N = len(AGREE)

W, H = 1280, 640
GX, GY, GW, GH = -40, 150, 1360, 330          # grafico a tutta pagina, dietro
BG, HAIR = "#06090E", "#1A2432"
MUTED, TEXT, DIM = "#76838F", "#E8EEF4", "#3B4A5B"
TEAL, AMBER = "#5FD4C4", "#F0862E"
MONO  = "ui-monospace,'SF Mono','DejaVu Sans Mono',Menlo,Consolas,monospace"
SERIF = "'Iowan Old Style','Palatino Linotype','DejaVu Serif',Georgia,serif"

gx = lambda i: GX + i * GW / (N - 1)
gy = lambda v: GY + GH - (v / 8.0) * GH
pth = lambda vs: "M " + " L ".join(f"{gx(i):.1f} {gy(v):.1f}" for i, v in enumerate(vs))


def card(ox, oy, L=540, Hh=200, DX=58, DY=-31):
    """AMD Instinct MI50 in assonometria obliqua. Disegno originale, non una foto.

    Tre facce: fianco (carenatura), dorso (feritoie e connettori di alimentazione),
    testa posteriore (il pacco di alette del dissipatore passivo).
    """
    o = []; a = o.append
    P = lambda x, y, z=0: f"{ox + x + z*DX:.1f} {oy + y + z*DY:.1f}"
    poly = lambda pts, **k: ('<path d="M ' + " L ".join(P(*q) for q in pts) + ' Z" '
                             + " ".join(f'{n.replace("_","-")}="{v}"' for n, v in k.items()) + '/>')
    BKT = 13

    a('<defs>'
      '<linearGradient id="fside" x1="0" y1="0" x2="0" y2="1">'
      '<stop offset="0" stop-color="#1A242F"/><stop offset="0.46" stop-color="#121A24"/>'
      '<stop offset="0.48" stop-color="#0C131A"/><stop offset="1" stop-color="#080D13"/>'
      '</linearGradient>'
      '<linearGradient id="ftop" x1="0" y1="0" x2="1" y2="0">'
      '<stop offset="0" stop-color="#303D4B"/><stop offset="0.55" stop-color="#26313D"/>'
      '<stop offset="1" stop-color="#1D2630"/></linearGradient>'
      '<linearGradient id="fend" x1="0" y1="0" x2="1" y2="1">'
      '<stop offset="0" stop-color="#0E151E"/><stop offset="1" stop-color="#070B11"/>'
      '</linearGradient></defs>')

    # ombra a terra, seguendo la proiezione
    a(poly([(-6, Hh+40), (L+10, Hh+40), (L+DX+16, Hh+40+DY), (DX+2, Hh+40+DY)],
           fill="#000", fill_opacity="0.5"))

    # PCB e contatti PCIe x16 lungo il bordo inferiore del fianco
    a(poly([(BKT, Hh), (L, Hh), (L, Hh+15), (BKT, Hh+15)], fill="#080C11"))
    a(poly([(BKT, Hh), (L, Hh), (L, Hh+1.2), (BKT, Hh+1.2)], fill="#1C2733"))
    for x0, wd in ((BKT+52, 34), (BKT+96, 238)):
        a(poly([(x0, Hh+15), (x0+wd, Hh+15), (x0+wd, Hh+28), (x0, Hh+28)], fill="#8C7020"))
        k = 0
        while k*6.5 < wd-3:
            a(poly([(x0+2.2+k*6.5, Hh+15), (x0+5.3+k*6.5, Hh+15),
                    (x0+5.3+k*6.5, Hh+28), (x0+2.2+k*6.5, Hh+28)], fill="#D6B24E"))
            k += 1

    # faccia superiore (dorso della scheda)
    a(poly([(0, 0), (L, 0), (L, 0, 1), (0, 0, 1)], fill="url(#ftop)",
           stroke="#2C3845", stroke_width="1"))
    # feritoie sul dorso
    for i in range(11):
        x0 = 140 + i*17
        a(poly([(x0, 0, 0.22), (x0+8, 0, 0.22), (x0+8, 0, 0.72), (x0, 0, 0.72)],
               fill="#070B10"))
        a(poly([(x0, 0, 0.22), (x0+8, 0, 0.22), (x0+8, 0, 0.26), (x0, 0, 0.26)],
               fill="#445361", fill_opacity="0.55"))

    # testa posteriore: pacco di alette
    a(poly([(L, 0), (L, 0, 1), (L, Hh, 1), (L, Hh)], fill="url(#fend)",
           stroke="#2A3643", stroke_width="1"))
    nf = 24
    for i in range(1, nf):
        z = i / nf
        a(f'<line x1="{P(L, 8, z).split()[0]}" y1="{P(L, 8, z).split()[1]}" '
          f'x2="{P(L, Hh-8, z).split()[0]}" y2="{P(L, Hh-8, z).split()[1]}" '
          f'stroke="#36434F" stroke-width="1.5"/>')
        a(f'<line x1="{P(L, 8, z+0.018).split()[0]}" y1="{P(L, 8, z+0.018).split()[1]}" '
          f'x2="{P(L, Hh-8, z+0.018).split()[0]}" y2="{P(L, Hh-8, z+0.018).split()[1]}" '
          f'stroke="#070B10" stroke-width="1.3"/>')

    # fianco (carenatura)
    a(poly([(0, 0), (L, 0), (L, Hh), (0, Hh)], fill="url(#fside)",
           stroke="#33404E", stroke_width="1.2"))
    a(poly([(0, 0), (L, 0), (L, 2.2), (0, 2.2)], fill="#64768A", fill_opacity="0.95"))
    gy_ = Hh*0.43
    a(poly([(BKT+6, gy_), (L-6, gy_), (L-6, gy_+3.2), (BKT+6, gy_+3.2)], fill="#03060A"))
    a(poly([(BKT+6, gy_+3.2), (L-6, gy_+3.2), (L-6, gy_+4.2), (BKT+6, gy_+4.2)],
           fill="#313D4A"))

    # connettori a 8 pin, appoggiati sul dorso
    for j in range(2):
        x0 = L - 196 + j*74
        a(poly([(x0, 0, 0.18), (x0+62, 0, 0.18), (x0+62, 0, 0.74), (x0, 0, 0.74)],
               fill="#0A0F15", stroke="#303C49", stroke_width="1"))
        a(poly([(x0, 0, 0.18), (x0+62, 0, 0.18), (x0+62, -17, 0.18), (x0, -17, 0.18)],
               fill="#0D131A", stroke="#303C49", stroke_width="1"))
        for k in range(4):
            a(poly([(x0+6+k*13.6, -3, 0.18), (x0+14+k*13.6, -3, 0.18),
                    (x0+14+k*13.6, -13, 0.18), (x0+6+k*13.6, -13, 0.18)], fill="#1F2A36"))

    # staffa PCI
    a(poly([(0, -22), (BKT, -22), (BKT, Hh+32), (0, Hh+32)], fill="#1A232D"))
    a(poly([(0, -22), (3, -22), (2.4, Hh+32), (0, Hh+32)], fill="#3E4A57"))
    for i in range(11):
        a(poly([(4, 6+i*17), (BKT-3, 6+i*17), (BKT-3, 14+i*17), (4, 14+i*17)], fill="#070B0F"))

    # incisione sul fianco
    a(f'<text x="{ox+BKT+26:.0f}" y="{oy+Hh*0.69:.0f}" font-family="{MONO}" font-size="16" '
      f'font-weight="700" letter-spacing="4.2" fill="#55646F">INSTINCT MI50</text>')
    a(f'<text x="{ox+BKT+26:.0f}" y="{oy+Hh*0.69+20:.0f}" font-family="{MONO}" font-size="10" '
      f'letter-spacing="2" fill="#39434E">32 GB HBM2 · VEGA 20 · gfx906</text>')
    return "\n".join(o)


S = {
 "it": dict(sub="Vega 20 · gfx906 · RADV 24.2 · llama.cpp 74e7f44 · contesto 1 048 576 token",
   eyebrow="la stessa domanda, due risposte",
   sent=("« … Vende 148 pezzi e ", "ne", " riacquista 35 »"),
   gloss="«ne» è il partitivo italiano — ed è anche la particella di negazione friulana",
   g1="letto come partitivo", g2="letto come negazione",
   cause="gate e up in IQ4_XS sbagliavano del 67,72% e del 71,67%",
   ghost="esperti in comune nei 40 strati · CPU ∩ ROCm contro ROCm ∩ VULKAN",
   foot="un errore aritmetico diventa un errore di significato"),
 "en": dict(sub="Vega 20 · gfx906 · RADV 24.2 · llama.cpp 74e7f44 · 1 048 576-token context",
   eyebrow="the same question, two answers",
   sent=("« … Vende 148 pezzi e ", "ne", " riacquista 35 »"),
   gloss="italian · “and buys back 35 of them” — «ne» is also the Friulian negation particle",
   g1="read as a partitive", g2="read as a negation",
   cause="the IQ4_XS gate and up projections were wrong by 67.72% and 71.67%",
   ghost="experts in common across the 40 layers · CPU ∩ ROCm against ROCm ∩ VULKAN",
   foot="an arithmetic error becomes an error of meaning"),
}


def build(lang):
    s, o = S[lang], []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-label="AMD Instinct MI50 over the expert-divergence measurement">')
    a(f'<rect width="{W}" height="{H}" fill="{BG}"/>')

    # ---------- sfondo: la misura
    a('<g opacity="0.52">')
    band = pth(AGREE) + " L " + " L ".join(
        f"{gx(i):.1f} {gy(v):.1f}" for i, v in reversed(list(enumerate(DIVERGE)))) + " Z"
    a(f'<path d="{band}" fill="{AMBER}" fill-opacity="0.10"/>')
    for v in (2, 4, 6, 8):
        a(f'<line x1="0" y1="{gy(v):.1f}" x2="{W}" y2="{gy(v):.1f}" stroke="{HAIR}" '
          f'stroke-dasharray="1 6"/>')
    a(f'<path d="{pth(AGREE)}" fill="none" stroke="{TEAL}" stroke-width="2" '
      f'stroke-opacity="0.75" stroke-linejoin="round"/>')
    a(f'<path d="{pth(DIVERGE)}" fill="none" stroke="{AMBER}" stroke-width="3" '
      f'stroke-linejoin="round"/>')
    a('</g>')
    a(f'<radialGradient id="veil" cx="0.62" cy="0.52" r="0.62">'
      f'<stop offset="0" stop-color="{BG}" stop-opacity="0.80"/>'
      f'<stop offset="0.55" stop-color="{BG}" stop-opacity="0.52"/>'
      f'<stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>')
    a(f'<rect width="{W}" height="{H}" fill="url(#veil)"/>')
    a(f'<text x="{W-48}" y="{GY-16:.0f}" font-family="{MONO}" font-size="10.5" '
      f'letter-spacing="0.9" fill="{DIM}" text-anchor="end">{s["ghost"].upper()}</text>')

    # ---------- la scheda, in primo piano
    a(card(630, 248))

    # ---------- testata
    a(f'<rect width="{W}" height="112" fill="{BG}" fill-opacity="0.78"/>')
    a(f'<text x="48" y="62" font-family="{MONO}" font-size="27" font-weight="700" '
      f'letter-spacing="1.4" fill="{TEXT}">QWEN4-35B-A3B'
      f'<tspan fill="{DIM}" dx="14">·</tspan><tspan dx="14">AMD INSTINCT MI50</tspan></text>')
    a(f'<text x="48" y="88" font-family="{MONO}" font-size="12.5" letter-spacing="0.3" '
      f'fill="{MUTED}">{s["sub"]}</text>')
    a(f'<line x1="48" y1="110" x2="{W-48}" y2="110" stroke="{HAIR}"/>')

    # ---------- colonna sinistra
    a(f'<text x="48" y="202" font-family="{MONO}" font-size="11.5" letter-spacing="1.5" '
      f'fill="{AMBER}">{s["eyebrow"].upper()}</text>')
    pre, mid, post = s["sent"]
    a(f'<text x="48" y="246" font-family="{SERIF}" font-size="23" fill="{TEXT}">{pre}'
      f'<tspan fill="{AMBER}" font-weight="700" font-style="italic">{mid}</tspan>{post}</text>')
    a(f'<text x="48" y="274" font-family="{MONO}" font-size="11.5" fill="{MUTED}">{s["gloss"]}</text>')

    for i, (lab, val, col) in enumerate(((s["g1"], "278", TEAL), (s["g2"], "243", AMBER))):
        bx = 48 + i * 268
        a(f'<text x="{bx}" y="328" font-family="{MONO}" font-size="11.5" letter-spacing="0.7" '
          f'fill="{MUTED}">{lab.upper()}</text>')
        a(f'<text x="{bx}" y="380" font-family="{MONO}" font-size="46" font-weight="700" '
          f'fill="{col}">{val}</text>')
    a(f'<line x1="286" y1="308" x2="286" y2="386" stroke="{HAIR}"/>')
    a(f'<line x1="48" y1="416" x2="556" y2="416" stroke="{HAIR}"/>')
    a(f'<text x="48" y="442" font-family="{MONO}" font-size="12" fill="{MUTED}">{s["cause"]}</text>')

    # ---------- piede
    a(f'<line x1="48" y1="{H-74}" x2="{W-48}" y2="{H-74}" stroke="{HAIR}"/>')
    a(f'<text x="48" y="{H-44}" font-family="{SERIF}" font-size="17" font-style="italic" '
      f'fill="{MUTED}">{s["foot"]}</text>')
    a(f'<text x="{W-48}" y="{H-44}" font-family="{MONO}" font-size="12" fill="{DIM}" '
      f'text-anchor="end">github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50</text>')

    a(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" fill="none" stroke="{HAIR}"/>')
    a('</svg>')
    return "\n".join(o)


for lang, name in (("en", "cover.svg"), ("it", "cover-it.svg")):
    (ROOT / "art" / name).write_text(build(lang), encoding="utf-8")
    print(name, "ok")
