"""Replay a recorded Docker argv with caller-supplied lab mounts and an idle MI50."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp

p=argparse.ArgumentParser()
p.add_argument('arm', choices=('base','wave'))
p.add_argument('recipe', type=Path, help='recipe.json from the original arm')
p.add_argument('mounts', type=Path, help='JSON map: in-container destination -> local source')
p.add_argument('flash_env', type=Path)
p.add_argument('auth_env', type=Path)
p.add_argument('--gpu-render', type=Path, required=True)
p.add_argument('--gpu-card', type=Path, required=True)
a=p.parse_args()
here=Path(__file__).resolve().parent
bundle=here.parents[1]
spec=json.loads(a.recipe.read_bytes())
sources={k:Path(v).resolve(strict=True) for k,v in json.loads(a.mounts.read_bytes()).items()}
ram=sources['/ram']
if any(ram.iterdir()):p.error('Use a new empty RAM directory for each arm')
if sp.check_output(['findmnt','-n','-o','FSTYPE','-T',ram],text=True).strip()!='tmpfs':p.error('Use tmpfs for /ram')
def sha(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
expected={'base':'4871569522ee579b00fa38b194c5379860c84679f4fea0da731c5cd157466a4f','wave':'8935e15aef39d21ca377d172e5c0d4e49aaf966e0e6cd50018fe626f8aab8c62'}
assert sha(sources['/lab/colibri/c/shaders/chain_moe.spv'])==expected[a.arm]
assert sha(sources['/lab/colibri/c/qwen38'])=='a06b8b7a9340dcf5d68ac271c0717cd9fc9b49e0d1bf51e4933428bff23aa932'
assert sha(sources['/lab/colibri/c/shaders/chain_flash_mixed_stage.spv'])=='e92213c3df2c9b77390be7c6f805fe795a5963a507a945771711ac0049227008'
assert sha(here/'serie.py')==sha(sources['/turno.py'])
shutil.copyfile(bundle/'baseline/scelti.usage',ram/'scelti.usage')
for label in ('it-mele','it-magazzino','val-acqua','val-python','val-richiamo','val-verbale'):
    (ram/label).mkdir()
    shutil.copyfile(bundle/'baseline'/label/'request.json',ram/label/'request.json')
cmd=list(spec['argv']); devices=iter([a.gpu_render.resolve(strict=True),a.gpu_card.resolve(strict=True)])
groups=iter([a.gpu_render.stat().st_gid,a.gpu_card.stat().st_gid])
for i,x in enumerate(cmd):
    if x=='${FLASH_ENV}':cmd[i]=str(a.flash_env.resolve(strict=True))
    elif x=='${LOCAL_AUTH_ENV}':cmd[i]=str(a.auth_env.resolve(strict=True))
    elif x.startswith('type=bind,'):
        parts=x.split(','); dest=parts[2].removeprefix('dst=')
        parts[1]='src='+str(sources[dest]);cmd[i]=','.join(parts)
    elif i and cmd[i-1]=='--device':cmd[i]=str(next(devices))
    elif i and cmd[i-1]=='--group-add':cmd[i]=str(next(groups))
    elif i and cmd[i-1]=='--user':cmd[i]=f'{os.getuid()}:{os.getgid()}'
if sp.run(['fuser',a.gpu_render],capture_output=True).returncode!=1:p.error('MI50 already in use')
sp.run(cmd,check=True)
