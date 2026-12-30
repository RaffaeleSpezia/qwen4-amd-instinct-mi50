"""Adattatore Colibrì MI50 · una sessione del motore (un braccio, una sequenza di turni) in un container isolato.
Derivato dal banco STR-C07-024 del laboratorio; parametri da BANCO_LAVORO, BANCO_REV03, BANCO_BRACCIO, BANCO_CASO."""
import datetime, hashlib, json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
here=Path(os.environ['BANCO_LAVORO'])              # cartella di lavoro, fuori dal repository
qui=Path(__file__).resolve().parent
arc=Path(os.environ['BANCO_LAB'])/'laboratorio-colibri-2026-12-20/archivio-vulkan-hip'   # BANCO_LAB = radice del laboratorio sul server
rev=Path(os.environ['BANCO_REV03'])                # area con motore di prova, shader e clone del dossier
w=arc/'VULKAN-DOWN-Q51-WAVE32'
lab=arc.parent
old=lab.parent/'laboratorio-colibri-2026-12-19'
op=arc/'OPERATIVO-MANUALE'
bundle=lab/'lavoro/repro-r4-fetch8/docs/colibri/reproduction/astra'
rid=sys.argv[1]
ARM=json.loads(os.environ['BANCO_BRACCIO'])        # {'id','shader','env':{...},'binario'} dal manifesto dei bracci
braccio=ARM['id'];moe=ARM['shader'];flagenv=ARM.get('env',{})
CASO=json.loads(os.environ['BANCO_CASO'])           # {'turni':[etichette],'imposti':bool}
assert os.environ.get('ASTRA_LOCK_OWNER')
UP=moe=='upstream'   # braccio A: Colibrì upstream pulito, con il suo server e i suoi shader
arm='base' if UP else moe
labels=('it-mele','it-magazzino','val-acqua','val-python','val-richiamo','val-verbale')
def read(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def stamp():return datetime.datetime.now().astimezone().isoformat()
def output(*args):return sp.check_output(args,text=True).strip()
def health():
    return all(sp.run(['systemctl',*flags,'is-active',*u],capture_output=True,text=True).stdout.splitlines()==['active']*len(u) for flags,u in (([],['ssh','docker','apache2','mongod','postgresql@15-main']),(['--user'],['mi50-cooling','ai-provider-gateway','ai-provider-m40','ai-provider-sentinella','voce','voce-codex'])))
gpu=Path('/dev/dri/by-path/pci-0000:05:00.0-render').resolve(strict=True)
card=Path('/dev/dri/by-path/pci-0000:05:00.0-card').resolve(strict=True)
drm=Path('/sys/class/drm')/gpu.name/'device'
def snap():
    mem={l.partition(':')[0]:int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines()}
    vm=dict(l.split() for l in Path('/proc/vmstat').read_text().splitlines())
    return dict(t=time.monotonic(),avail=mem['MemAvailable'],oom=int(vm['oom_kill']),out=int(vm['pswpout']),swap_in=int(vm['pswpin']),psi=float(Path('/proc/pressure/memory').read_text().split('full avg10=')[1].split()[0]),temp_mC=int(next(drm.glob('hwmon/*/temp1_input')).read_text()),**{n:int((drm/n).read_text()) for n in ('mem_info_vram_used','mem_info_gtt_used','gpu_busy_percent')},clocks={q:next((s.split()[1] for s in (drm/('pp_dpm_'+q)).read_text().splitlines() if '*' in s),None) for q in ('sclk','mclk')})
base=snap()
assert health() and sp.run(['fuser',gpu],capture_output=True).returncode==1
assert base['avail']>23*2**30 and base['psi']<1 and int((drm/'mem_info_gtt_total').read_text())-base['mem_info_gtt_used']>77*2**30
helper='colibri-ram-a-20261220'
started=output('docker','inspect','--format','{{.State.StartedAt}}',helper)
assert 'READY 39362309466' in output('docker','logs','--since',started,helper).splitlines()
fixture={k:read(w/k/'result.json') for k in ('wave','base')}
assert fixture['wave']['4']['median_us']<fixture['base']['4']['median_us']
record=read(arc/'VULKAN-MODELLO-Q8-Q51-INTERO-GU-PROBABILITA-ORDINE-DOWN/esperimento.json')
weights=Path((old/'stato/flash-gguf-dir').read_text().strip())
inventory=read(arc/'HIP-TF-INVENTARIO-HBM/esperimento.json')['modello']; provenance=read(bundle/'pesi.json')
for n,d in inventory.items():
    st=(weights/n).stat()
    assert st.st_mtime_ns==d['mtime_ns'] and st.st_size==d['size'] and d['sha256']==provenance['files'][n]['sha256']
assert sha(old/'modelli/flash.colibri/tokenizer.json')==provenance['tokenizer_sha256']
name='fable-rev03-'+rid.replace('#','-')
TURNI=tuple(CASO['turni']);IMPOSTI=bool(CASO.get('imposti'))
tmp=Path('/dev/shm')/name
out=here/rid
tmp.mkdir();out.mkdir(parents=True)
patched=out/'server-locale.py'
sp.run(['patch','--batch','--fuzz=0','-s','-o',patched,old/'colibri/c/openai_server.py',op/'drain.patch'],check=True)
inputs={'binario':arc/'VULKAN-STAGE-MISTO-LINK/qwen38','shader_gu':arc/'VULKAN-STAGE-GU-BUILD/gate-up.spv','shader':w/(arm+'.spv'),'mappa':bundle/'baseline/scelti.usage'}
for k,p in inputs.items():assert sha(p)==(record[k] if k!='shader' or arm=='base' else '8935e15aef39d21ca377d172e5c0d4e49aaf966e0e6cd50018fe626f8aab8c62')
# 024: base ricostruita a06b8b7a (O017/base); binario = base + sola patch split-misto-o024 (flag spento per default); shader in directory di laboratorio RO (O021)
inputs['binario']=rev/ARM['binario']
assert sha(inputs['binario'])==ARM['binario_sha256']
shdir=rev/'up-main/c/shaders' if UP else rev/'fixture'/('shaders-'+moe)
# requisiti del committente: pesi, tokenizer e richieste identici al dossier
dos=rev/'dossier-repo/dossier-mi50/prove'
build=read(dos/'build.json');richieste=read(dos/'richieste.json')
assert provenance['tokenizer_sha256']==build['base']['tokenizer_sha256'] and all(provenance['files'][n]['sha256']==h for n,h in build['base']['weights'].items())
for l in labels:assert read(bundle/'baseline'/l/'request.json')==richieste[l],l
assert UP or sha(shdir/'chain_flash_split_stage.spv')=='69764cd6f9102616aee1524404385d5fe9a55c52e3331c95bc11c16f7703e7a5' and sha(shdir/'chain_moe.spv')==sha(inputs['shader']) and sha(shdir/'chain_flash_mixed_stage.spv')==sha(inputs['shader_gu'])
rif=arc/'CLAUDE-WAVE32-REPLICA-01'/'suite-r2'/'it-mele'/'tokens.tsv'
(tmp/'forzati').mkdir()
RIF={'it-mele':arc/'CLAUDE-WAVE32-REPLICA-01/suite-r2/it-mele/tokens.tsv','it-magazzino':arc/'VULKAN-DOWN-Q51-WAVE32/suite-base/it-magazzino/tokens.tsv'}
assert len(RIF['it-magazzino'].read_text().splitlines())==422 and [l.split()[2] for l in RIF['it-magazzino'].read_text().splitlines()]==[l.split()[2] for l in (arc/'VULKAN-DOWN-Q51-WAVE32/suite-wave/it-magazzino/tokens.tsv').read_text().splitlines()]
for i,l in enumerate(TURNI):
    d=tmp/f'{i}-{l}';d.mkdir();shutil.copyfile(bundle/'baseline'/l/'request.json',d/'request.json')
    if IMPOSTI:(tmp/'forzati'/f'turno-{i:03d}.ids').write_text('\n'.join(x.split()[2] for x in RIF[l].read_text().splitlines())+'\n')
shutil.copyfile(inputs['mappa'],tmp/'scelti.usage')
(tmp/'rif-mele-ids.txt').write_text('\n'.join(l.split()[2] for l in rif.read_text().splitlines())+'\n')
mem=int(re.search(r'^MemTotal:\s*(\d+)',Path('/proc/meminfo').read_text(),re.M)[1])*1024
cmd=['docker','run','--rm','--init','--pull','never','--name',name,'--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,mode=1777','--memory',str(mem),'--memory-swap',str(mem),'--user',f'{os.getuid()}:{os.getgid()}','--ulimit','memlock=-1:-1','--cpuset-cpus','1-5,7-11,13-17,19-23','--cpu-shares','256','--oom-score-adj','700','--device',str(gpu),'--device',str(card),'--group-add',str(gpu.stat().st_gid),'--group-add',str(card.stat().st_gid),'--workdir','/lab/colibri','--env-file',str(op/'flash.env'),'--env-file',str(old/'lavoro/gateway.env'),'-e','HOME=/tmp','-e','PYTHONPATH=/lab/lavoro/python','-e','COLI_USAGE=/ram/scelti.usage','-e','Q38_TOKEN_LOG=/ram/tokens.tsv']
for p,dst in [(old,'/lab'),(weights,'/lab/modelli/flash-next')]+([(rev/'up-main/c','/lab/colibri/c')] if UP else [(shdir,'/lab/colibri/c/shaders'),(patched,'/lab/colibri/c/openai_server.py'),(inputs['binario'],'/lab/colibri/c/qwen38')])+[(Path.home()/'ai-provider/state/mi50.lock','/run/mi50.lock'),(qui/'serie.py','/turno.py'),(tmp,'/ram')]:
    cmd+=['--mount',f'type=bind,src={p},dst={dst}'+('' if dst=='/ram' else ',readonly')]
for k,v in sorted({**flagenv,**({'COLI_LAB_FORCE_DIR':'/ram/forzati','Q38_MTP_FORCE':'accept','COLI_LOOKUP':'0'} if IMPOSTI else {})}.items()):cmd+=['-e',f'{k}={v}']
cmd+=['-e','COLI_LAB_SPLIT_LOG=/ram/split.tsv','--entrypoint','python3',record['immagine'],'/turno.py']
save(out/'command-private.json',cmd)
def disco():
    return {l.split()[2]:int(l.split()[5]) for l in Path('/proc/diskstats').read_text().splitlines() if l.split()[2].startswith(('sd','md','nvme'))}
disco0=disco()
start=stamp();guard=None; cg=None;last_health=0;ok=True
with (out/'motore.log').open('wb') as log,(out/'risorse.jsonl').open('w') as f:
    proc=sp.Popen(cmd,stdout=log,stderr=sp.STDOUT)
    while proc.poll() is None:
        s=snap()
        if s['t']-last_health>4:ok=health();last_health=s['t']
        if cg is None:
            resp=sp.run(['docker','inspect','--format','{{.State.Pid}}',name],capture_output=True,text=True)
            cp=Path('/proc')/resp.stdout.strip()/'cgroup'
            if resp.returncode==0 and resp.stdout.strip().isdigit() and resp.stdout.strip()!='0' and cp.is_file():
                cg=Path('/sys/fs/cgroup')/next(l[3:].lstrip('/') for l in cp.read_text().splitlines() if l.startswith('0::'))
        if cg is not None and (cg/'memory.swap.current').exists():s['group_swap']=int((cg/'memory.swap.current').read_text())
        print(json.dumps(dict(**s,healthy=ok)),file=f,flush=True)
        if not ok or s.get('group_swap',0) or s['avail']<8*2**30 or s['oom']>base['oom'] or s['out']-base['out']>262144 or s['psi']>=5:
            guard='host or service guard';sp.run(['docker','stop','-t','2',name],capture_output=True);break
        time.sleep(0.8)
    rc=proc.wait()
shutil.copytree(tmp,out,dirs_exist_ok=True)
save(out/'run.json',dict(settori_letti={k:v-disco0.get(k,0) for k,v in disco().items() if v-disco0.get(k,0)},braccio=braccio,shader_down=moe,flag=flagenv,imposti=IMPOSTI,turni=TURNI,started=start,finished=stamp(),rc=rc,guard=guard,healthy=health(),start=base,end=snap(),shaders={k:sha(p) for k,p in inputs.items()},weights_revision=provenance['revision'],tokenizer_sha256=provenance['tokenizer_sha256'],weights={n:v['sha256'] for n,v in inventory.items()},image=record['immagine']))
if (out/f'0-{TURNI[0]}'/'result.json').exists(): shutil.rmtree(tmp)
raise SystemExit(rc or int(guard is not None))
