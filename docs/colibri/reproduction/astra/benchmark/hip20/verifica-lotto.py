"""Recompute the archived checks on a clean bundle, writing only into a temporary directory."""
import argparse, gzip, hashlib, json, os, subprocess as sp, sys, tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('astra',type=Path);p.add_argument('tokenizer',type=Path)
args=p.parse_args()
a=args.astra.resolve();t=args.tokenizer.resolve();d=a/'benchmark/hip20';fx=a/'fixture/inventario-hbm'
def read(p):return json.loads(p.read_bytes())
def run(*cmd):sp.run([sys.executable,*map(str,cmd)],check=True,stdout=sp.DEVNULL)
with tempfile.TemporaryDirectory() as work:
    for folder in sorted(x for x in d.iterdir() if x.is_dir()):
        tmp=Path(work)/folder.name;tmp.mkdir()
        for f in folder.iterdir():
            if f.name not in ('verify.json','profile.json','velocita.json','profile-turn.json'):os.symlink(f,tmp/f.name)
        for k,it in read(folder/'provenienza.json')['reused_arrays'].items():os.symlink(a/it['original'],tmp/k)
        for index in folder.glob('*.parts.json'):
            spec=read(index);digest=hashlib.sha256()
            for n,part in enumerate(spec['parts']):
                with gzip.open(folder/part,'rb') as f:
                    if n:f.readline()
                    while block:=f.read(262144):digest.update(block)
            assert digest.hexdigest()==spec['source_sha256']
        if (folder/'verify.json').exists():
            run(d/'verifica-tf.py',fx/'hip',tmp,fx/'tipi.json')
            assert read(tmp/'verify.json')==read(folder/'verify.json')
        if (folder/'profile.json').exists():
            run(d/'profilo.py',tmp);assert read(tmp/'profile.json')==read(folder/'profile.json')
        if (folder/'velocita.json').exists():
            run(a/'benchmark/mtp-on-verbale/velocita.py',tmp,t,tmp/'velocita.json')
            assert read(tmp/'velocita.json')==read(folder/'velocita.json')
        if (folder/'profile-turn.json').exists():
            run(d/'profilo-turno.py',tmp);assert read(tmp/'profile-turn.json')==read(folder/'profile-turn.json')
        print(folder.name,'OK')
