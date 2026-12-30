#!/usr/bin/env python3
"""Qualità delle risposte in generazione libera, con gli strumenti del banco del laboratorio:
giudizio automatico dei testi (giudizio-testo.py, casi.json) e prova della funzione Python in container senza rete (verifica-python.py: sei casi).
Uso: qualita.py <cartella sessione> [...]  → una riga JSON per sessione; scrive qualita.json nella sessione."""
import json, os, runpy, subprocess, sys
from pathlib import Path
P = Path(os.environ['BANCO_LAB'], 'laboratorio-colibri-2026-12-20/lavoro/repro-r4-fetch8/docs/colibri/reproduction/astra/benchmark/port-vulkan-hip')
judge = runpy.run_path(str(P / 'giudizio-testo.py'))['judge']; casi = json.loads((P / 'casi.json').read_bytes())
for s in map(Path, sys.argv[1:]):
    out = {}
    for case in casi:
        f = next((d for d in sorted(s.iterdir()) if d.is_dir() and d.name.split('-', 1)[-1] == case['id']), None)
        if not f or not (f / 'result.json').exists(): continue
        prompt = json.loads((f / 'request.json').read_bytes())['messages'][-1]['content']; res = json.loads((f / 'result.json').read_bytes())
        out[case['id']] = dict(atteso=case['expect'], problemi=judge(case, prompt, dict(content=(f / 'answer.txt').read_text(), finish=res['finish'])))
        if case['id'] == 'val-python':
            subprocess.run([sys.executable, '-I', str(P / 'verifica-python.py'), str(f)], check=False, capture_output=True)
            v = f / 'verifica-python.json'; out[case['id']]['test_python'] = json.loads(v.read_bytes()) if v.exists() else None
    (s / 'qualita.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({s.name: {k: dict(problemi=v['problemi'], **({'python': (v['test_python'] or {}).get('passed')} if 'test_python' in v else {})) for k, v in out.items()}}, ensure_ascii=False))
