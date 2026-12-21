"""Launch a single isolated port verification; all filesystem mounts originate in the archived recipe."""
import argparse,datetime,hashlib,json,os,shutil,subprocess as sp,threading,time
from pathlib import Path
w=Path(__file__).resolve().parent
arc=w.parents[1]
bundle=arc.parent/'lavoro/repro-manuale-01/docs/colibri/reproduction/astra'
p=argparse.ArgumentParser()
p.add_argument('mode',choices=('tf','suite'))
p.add_argument('id')
args=p.parse_args()
assert args.id.startswith('PORT-') and all(x.isalnum() or x=='-' for x in args.id)
is_tf=args.mode=='tf'
def read(p): return json.loads(p.read_bytes())
def save(p,obj): p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
prior=w.parent/'hip20'/('HIP20-TIER' if is_tf else 'HIP20-VERBALE')
cmd=read(prior/'command-private.json')
render=Path(cmd[cmd.index('--device')+1]); gpu=Path('/sys/class/drm')/render.name/'device'
def snap():
    vm=dict(line.split() for line in Path('/proc/vmstat').read_text().splitlines())
    mem=dict((l.split(':')[0],int(l.split()[1])) for l in Path('/proc/meminfo').read_text().splitlines())
    psi=float(Path('/proc/pressure/memory').read_text().split('full avg10=')[1].split()[0])
    return dict(t=time.monotonic(),avail=mem['MemAvailable']*1024,out=int(vm['pswpout']),swap_in=int(vm['pswpin']),oom=int(vm['oom_kill']),psi=psi,temp_mC=int(next(gpu.glob('hwmon/*/temp1_input')).read_text()),**{n:int((gpu/n).read_text()) for n in ('mem_info_vram_used','mem_info_gtt_used','gpu_busy_percent')},clocks={q:next((s.split()[1] for s in (gpu/('pp_dpm_'+q)).read_text().splitlines() if '*' in s),None) for q in ('sclk','mclk')})
def healthy():
    for flags,u in (([],['ssh','docker','apache2','mongod','postgresql@15-main']),(['--user'],['mi50-cooling','ai-provider-gateway','ai-provider-m40','ai-provider-sentinella','voce','voce-codex'])):
        if sp.run(['systemctl',*flags,'is-active',*u],capture_output=True,text=True).stdout.splitlines()!=['active']*len(u):return False
    return sp.run(['tmux','has-session','-t','=astra-0'],capture_output=True).returncode==0
tele=[json.loads(l) for l in (prior/'risorse.jsonl').read_text().splitlines()]
need=tele[0]['avail']-min(x['avail'] for x in tele)+2*2**30+14*2**30
base=snap()
if not healthy() or base['avail']<need or base['psi']>=1 or sp.run(['fuser',render],capture_output=True).returncode!=1: raise SystemExit('Admission: services, GPU or RAM')
if int((gpu/'mem_info_gtt_total').read_text())-base['mem_info_gtt_used']<65*2**30: raise SystemExit('Admission: GTT capacity')
assert 'Three weight layouts' in (w/'fixture/experiment.log').read_text()
assert b'[flash-visible]' in (w/'clean/c/qwen38').read_bytes()
assert len((w/'fixture/exchange.log').read_text().splitlines())==3
assert 'full span and final word: 33554944 bytes' in (w/'fixture/gtt-kv-fixture.log').read_text()
if not is_tf:
    assert read(w/'PORT-TF-05/verify.json')['passes'] and read(w/'PORT-TF-05/kv-gtt.json')['verified']
assert b'[flash-kv-gtt]' in (w/'clean/c/qwen38').read_bytes()
assert (Path('/sys/class/drm')/render.name/'device/numa_node').read_text().strip()=='0'
tmp=Path('/dev/shm')/('colibri-'+args.id.lower()); out=w/args.id
tmp.mkdir();out.mkdir()
def env(k,v):
    for i,x in enumerate(cmd):
        if i and cmd[i-1]=='--env' and x.partition('=')[0]==k: cmd[i]=k+'='+v;return
    idx=cmd.index('--entrypoint');cmd[idx:idx]=['--env',k+'='+v]
assert args.mode=='suite' and args.id=='PORT-PROF-01'
assert read(w/'pub/clean-gtt-result.json')['identical']
assert sha(w/'clean/c/qwen38')==read(w/'pub/clean-gtt-result.json')['expected_binary']
name='colibri-'+args.id.lower()
cmd[cmd.index('--name')+1]=name
binds={}
for i,x in enumerate(cmd):
    if not x.startswith('type=bind,'): continue
    part=x.split(','); dest=part[2][4:]; path=Path(part[1][4:])
    if dest in ('/runner','/runner-native/qwen38'):path=w/'clean/c/qwen38'
    if dest=='/turno.py':path=w/'pub/turno-profilato.py'
    if dest=='/ram':path=tmp
    binds[dest]=path;part[1]='src='+str(path);cmd[i]=','.join(part)
instrument=w.parent/'hip20/server-profilato-finale.py'
k=cmd.index('--entrypoint')
cmd[k:k]=['--mount',f'type=bind,src={instrument},dst=/cli/openai_server.py,readonly']
weights=read(arc/'HIP-TF-INVENTARIO-HBM/esperimento.json')['modello']; spec=read(bundle/'pesi.json')
for n,d in weights.items():
    f=binds['/lab/modelli/flash-next']/n; st=f.stat()
    assert st.st_mtime_ns==d['mtime_ns'] and st.st_size==d['size'] and d['sha256']==spec['files'][n]['sha256']
assert sha(binds['/snap']/'tokenizer.json')==spec['tokenizer_sha256']
for k,v in dict(COLI_HIP_FLASH_KV_GTT='1',CUDA_EXPERT_GB='30.5' if not is_tf else '28',COLI_CUDA_CHAIN_PROMPT_STAGE_MB='128',COLI_CUDA_CHAIN_POOL_GB='63',COLI_HIP_FLASH_STAGE='service',COLI_HIP_FLASH_GEOMETRY='1',COLI_HIP_FLASH_DOWN_ORDER='1',COLI_HIP_FLASH_TIER='exchange',COLI_HIP_FLASH_COUNTERS='1',Q38_SAMPLE_TOP_K='20',COLI_CUDA_CHAIN_PROMOTE_FILE='0',COLI_CUDA_CHAIN_PROMOTE_PARTIAL='0',COLI_LAB_QSA_GFX906='1').items():env(k,v)
shutil.copyfile(bundle/'baseline/scelti.usage',tmp/'esperti.usage')
if not is_tf:
    for label in ('it-mele',):
        (tmp/label).mkdir();shutil.copyfile(bundle/'baseline'/label/'request.json',tmp/label/'request.json')
save(out/'command-private.json',cmd)
start=datetime.datetime.now().astimezone().isoformat()
with (out/'motore.log').open('wb') as log,(out/'risorse.jsonl').open('w') as f:
    proc=sp.Popen(cmd,stdout=log,stderr=sp.STDOUT); ok=True; last=0;reason=None
    while proc.poll() is None:
        s=snap()
        if s['t']-last>=4:ok=healthy();last=s['t']
        if not hasattr(snap,'cg'):
            info=sp.run(['docker','inspect','--format','{{.State.Pid}}',name],capture_output=True,text=True)
            if info.returncode==0 and info.stdout.strip().isdigit():
                pid=Path('/proc')/info.stdout.strip()/'cgroup'
                if pid.exists():
                    for entry in pid.read_text().splitlines():
                        if entry.startswith('0::'):snap.cg=Path('/sys/fs/cgroup')/entry[3:].lstrip('/')
        cgroup=getattr(snap,'cg',None)
        if cgroup:
            try: s['process_group_swap_bytes']=int((cgroup/'memory.swap.current').read_text())
            except FileNotFoundError: pass
        s['node_free_kb']={n.parent.name:int(next(l.split()[-2] for l in n.read_text().splitlines() if 'MemFree:' in l)) for n in Path('/sys/devices/system/node').glob('node*/meminfo')}
        s['node_file_kb']={n.parent.name:int(next(l.split()[-2] for l in n.read_text().splitlines() if 'Inactive(file):' in l)) for n in Path('/sys/devices/system/node').glob('node*/meminfo')}
        print(json.dumps(dict(**s,healthy=ok)),file=f,flush=True)
        alarms = []
        if min(s['node_free_kb'].values())<1048576: alarms.append('NUMA node below 1 GiB immediately free')
        if s.get('process_group_swap_bytes',0): alarms.append('experiment cgroup swap')
        if not ok: alarms.append('protected service')
        if s['avail']<8*2**30: alarms.append('host available memory')
        if s['oom']>base['oom']: alarms.append('host OOM')
        if s['out']>base['out']: alarms.append('host page-out')
        if s['psi']>=5: alarms.append('host memory stalls')
        if alarms:
            reason=', '.join(alarms)
            sp.run(['docker','stop','-t','2',name],capture_output=True)
            break
        time.sleep(0.65)
    rc=proc.wait()
shutil.copytree(tmp,out,dirs_exist_ok=True)
save(out/'run.json',dict(started=start,finished=datetime.datetime.now().astimezone().isoformat(),parameters=vars(args),rc=rc,guard=reason,healthy=healthy(),start=base,end=snap(),runner=sha(w/'clean/c/qwen38'),weights_revision=spec['revision'],weights={n:v['sha256'] for n,v in weights.items()},tokenizer_sha256=spec['tokenizer_sha256'],weights_check='verified archived SHA256 and live sizes/mtime_ns, rehashed tokenizer'))
raise SystemExit(rc or int(reason is not None))
