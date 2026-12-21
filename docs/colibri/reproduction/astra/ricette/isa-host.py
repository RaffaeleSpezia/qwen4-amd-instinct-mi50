"""Record ELF requirements of the executable and libraries actually mapped during the smoke test."""
from pathlib import Path
import hashlib
import json
import re
import subprocess as sp
cpu=Path('/proc/cpuinfo').read_text()
flags=set(next(l for l in cpu.splitlines() if l.startswith('flags')).split(':',1)[1].split())
assert 'avx' in flags and not {'avx2','fma','fma4'}&flags
files={Path('/out/sonda')}
engine=Path('/src/c/qwen38')
if engine.exists():files.add(engine)
for line in Path('/out/mappe-sonda.txt').read_text().splitlines():
    f=line.split(maxsplit=5)
    if len(f)==6 and 'x' in f[1] and f[5].startswith('/'):
        files.add(Path(f[5]))
entries={}
for p in sorted(files):
    if not p.is_file():continue
    with p.open('rb') as f:
        if f.read(4)!=b'\x7fELF':continue
        f.seek(0)
        h=hashlib.sha256()
        while chunk:=f.read(1024*1024):h.update(chunk)
    s=sp.check_output(['readelf','-n',p],text=True)
    needed=[l.strip() for l in s.splitlines() if 'ISA needed:' in l]
    entries[str(p)]=dict(sha256=h.hexdigest(),isa_richiesta=needed)
bad=[k for k,v in entries.items() if any(re.search(r'x86-64-v[34]',l) for l in v['isa_richiesta'])]
report=dict(avx=True,avx2=False,fma=False,librerie=entries,richieste_incompatibili=bad,
    limite='La nota GNU può mancare. Il successo reale in questa CPU copre i percorsi eseguiti dalla sonda. Non prova tutti i percorsi del runner né l’assenza di funzioni multiversionate opzionali.')
Path('/out/isa-host.json').write_text(json.dumps(report,indent=2)+'\n')
if bad: raise SystemExit(2)
