"""Verifica offline della ricostruzione B. Argomenti: radice upstream, archivio Astra, radice REV03."""
import hashlib, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
up, bundle, repo = map(lambda x: Path(x).resolve(), sys.argv[1:])
series = json.loads((bundle/'series.json').read_text())
manifest = json.loads((bundle/'ASTRA-MANIFEST.json').read_text())
sha = {e['path']: e['sha256'] for e in manifest['artifacts']}
patches = series['variants']['vulkan-ordine-tile']['apply_in_order']
if series['upstream'] != '3f367b9bd0b426db1856948c0df94219e1b1a0b7' or len(patches)!=20 or patches[:17]!=series['variants']['vulkan-stage-misto']['apply_in_order']:
    raise ValueError('serie inattesa')
def read(p):
    data=(bundle/p).read_bytes()
    if hashlib.sha256(data).hexdigest()!=sha[p]:
        raise ValueError(p)
    return data
with tempfile.TemporaryDirectory() as tmp:
    def git(*args,data=None):
        return subprocess.check_output(['git',*args],cwd=tmp,input=data).decode().strip()
    git('init','-q')
    originals={}
    for p in patches:
        for path,old in re.findall(r'^diff --git a/(\S+) .*?\n(?:new file mode \d+\n)?index ([a-f0-9]+)\.\.',read(p).decode(),re.M):
            originals.setdefault(path,old)
    for path,old in originals.items():
        if old=='0'*40:continue
        dst=Path(tmp)/path
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(up/path,dst)
        if git('hash-object',path)!=old:raise ValueError(path)
    shutil.copyfile(up/'c/openai_server.py',Path(tmp)/'c/openai_server.py')
    git('add','c')
    base=git('write-tree')
    for p in patches:
        git('apply','--index',data=read(p))
    for p,opts in [
        ('dossier-mi50/patch/03-split-misto-o024.patch',['--directory=c']),
        ('dossier-mi50/patch/03-stage-split.patch',['-p0','--directory=c/shaders']),
        ('revisione-mi50-rev03/05-motore-di-prova/no-reuse-interruttore.patch',['-p0','--directory=c']),
        ('revisione-mi50-rev03/05-motore-di-prova/token-imposti.patch',['-p0','--directory=c'])]:
        git('apply','--index',*opts,data=(repo/p).read_bytes())
    print(git('diff','--cached','--stat',base))
    git('apply','--index',data=read('manuale/drain.patch'))
    print('Albero dei soli file esaminati',git('write-tree'))
