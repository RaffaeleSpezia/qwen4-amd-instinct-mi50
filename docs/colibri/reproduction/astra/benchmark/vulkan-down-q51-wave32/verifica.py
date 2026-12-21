"""Recompute native-visible rates, verify the token bytes and repeat the six Python assertions."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess as sp
import sys

p=argparse.ArgumentParser()
p.add_argument('arm', choices=('base','wave'))
p.add_argument('run', type=Path, help='extracted arm archive with review.json')
p.add_argument('tokenizer', type=Path, help='tokenizer.json matching pesi.json')
p.add_argument('--new-run',action='store_true',help='use a fresh review.json and print the measurements without matching old times')
a=p.parse_args()
here=Path(__file__).resolve().parent
bundle=here.parents[1]
def read(path):return json.loads(path.read_bytes())
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(a.tokenizer)==read(bundle/'pesi.json')['tokenizer_sha256']
expected=read(here/'suite.json')['control' if a.arm=='base' else 'trial']
port=here.parent/'port-vulkan-hip'
sp.run([sys.executable,port/'verifica-turni.py',a.run,a.tokenizer,bundle/'baseline',a.run/'review.json','--timing',here.parent/'mtp-on-verbale/velocita.py'],check=True)
rows=[]
for n in ('it-magazzino','val-acqua','val-python','val-richiamo','val-verbale'):
    m=read(a.run/n/'velocita.json');q=read(a.run/n/'quality.json')
    if not a.new_run:
        rr=expected['rows'][n]
        assert sha(a.run/n/'answer.txt')==rr['answer_sha256'] and q['passed']==rr['fidelity']
        assert m['intervals']==rr['intervals'] and abs(m['visible_native_tok_s']-rr['visible_tps'])<1e-8
    rows.append(m)
rates=[r['visible_native_tok_s'] for r in rows]
print(json.dumps(dict(median=statistics.median(rates),minimum=min(rates),pooled=sum(r['intervals'] for r in rows)/sum(r['visible_s'] for r in rows)),indent=2))
