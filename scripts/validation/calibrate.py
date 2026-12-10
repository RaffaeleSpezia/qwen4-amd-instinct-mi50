#!/usr/bin/env python3
"""Calibrate the level-2 detectors of validate.py on REAL archived answers.

A test that cannot fail is not a test. Before trusting validate.py on a new
model or driver, check that its detectors (expected number, dialect, loop,
echo) flag the answers that were really broken and pass the ones that were
really correct:

- step 8: the original Friulian answer (Mesa 24.2.8, integer dot on) -> must FAIL
- step 18: 24 answers from evidence/driver-2026-12-10/ -> broken ones FAIL,
  all the others PASS.

Exit code 0 only if every verdict matches. No server or GPU needed.
"""
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVID = HERE.parents[1] / "evidence" / "driver-2026-12-10"
spec = importlib.util.spec_from_file_location("validate", HERE / "validate.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

PROMPT = {"it": "Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35. Calcola la giacenza finale, "
                "mostra i passaggi e verifica con un secondo calcolo.",
          "en": "A store has 300 items. They sell 22 in the morning and 35 in the afternoon. How many are left?"}
CASE = {"it": {"lang": "it", "expect": r"\b278\b", "reject": [r"\b243\b(?![\s\S]*\b278\b)"]},
        "en": {"lang": "en", "expect": r"\b243\b", "reject": []}}

# file -> answers that MUST be flagged (mode, lang); every other answer must pass
MUST_FAIL = {
    "prova-controllo.out": {("accesa", "it")},                       # dialect: corrispònduni, usciuti...
    "prova-controllo-unsloth.out": {("accesa", "it"), ("accesa", "en")},  # loop / echo
    "prova-ubuntu2404-mio.out": set(), "prova-ubuntu2404-unsloth.out": set(),
    "prova-stabile-mio.out": set(), "prova-stabile-unsloth.out": set(),
    "prova-mesa2632-mio.out": set(), "prova-mesa2632-unsloth.out": set(),
    "prova-host-mesa26-mio.out": set(),
}

# Correct answer from production (10/12/2026) that discusses the wrong reading in a
# closing note: it must PASS (it was a false alarm of an earlier version of the suite).
PRODUCTION_NOTE = """**Giacenza finale: 278 pezzi**

Equivalentemente: 278 : 23 = 12 casse piene con resto 2 → **12 casse piene + 2 pezzi sciolti**.

> ⚠️ *Nota interpretativa:* ho considerato "riacquista 35" come un **rientro di merce** (reso dei clienti / riacquisto dal mercato), quindi un'entrata. Se invece l'intenzione fosse che il magazzino *cede* altri 35 pezzi, il risultato sarebbe 243 − 35 = **208 pezzi**."""

STEP8_FRIULIAN = """**Giacenza finale: 243 pezzi**
Passaçs:
1. **Magnazîn al ricev**: 17 casse × 23 pezzi = **391** pezzi
2. **Al ven**: **148** pezzi → 391 − 148 = **243**
3. "Ne riacquista 35" → **0 stâts dentri** → giacenza e reste **243**
Verifiche (**secont ordin**): 243 + 148 = **391** ✓ — al è il stoc dal magnazîn."""


def answers(path):
    text = path.read_text()
    for mode in ("spenta", "accesa"):
        m = re.search(r"int-dot " + mode + r"\n(.*?)(?=\n##########|\n=== FINE|\Z)", text, re.S)
        if not m:
            continue
        for block in re.split(r"\n--- ", "\n" + m.group(1)):
            if block.startswith(("magazzino", "negozio")):
                lang = "it" if block.startswith("magazzino") else "en"
                body = block.split("\n", 1)[1] if "\n" in block else ""
                yield mode, lang, re.sub(r"\[velocità.*", "", body)


def main():
    wrong = 0
    issues = v.judge(CASE["it"], PROMPT["it"], {"content": STEP8_FRIULIAN, "finish": "stop"})
    ok = bool(issues)
    wrong += not ok
    print(f"{'ok ' if ok else 'BAD'} step-8 Friulian answer        expected FAIL -> {'; '.join(issues)[:100]}")
    issues = v.judge(CASE["it"], PROMPT["it"], {"content": PRODUCTION_NOTE, "finish": "stop"})
    ok = not issues
    wrong += not ok
    print(f"{'ok ' if ok else 'BAD'} production answer with a note  expected PASS -> {'; '.join(issues)[:100] or 'PASS'}")
    for name, must in MUST_FAIL.items():
        p = EVID / name
        if not p.exists():
            print(f"BAD missing evidence file {name}")
            wrong += 1
            continue
        for mode, lang, body in answers(p):
            issues = v.judge(CASE[lang], PROMPT[lang], {"content": body, "finish": "stop"})
            expected_fail = (mode, lang) in must
            ok = bool(issues) == expected_fail
            wrong += not ok
            print(f"{'ok ' if ok else 'BAD'} {name:30} int-dot {mode:7} {lang}  "
                  f"expected {'FAIL' if expected_fail else 'PASS'} -> {'; '.join(issues)[:80] or 'PASS'}")
    print(f"\n{'CALIBRATED' if not wrong else f'NOT CALIBRATED: {wrong} wrong verdicts'}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
