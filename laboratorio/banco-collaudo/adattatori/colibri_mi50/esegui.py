"""One bench at a time; the process owns the standard file lock until cleanup ends."""
import datetime,fcntl,json,os,signal,subprocess as sp,sys,time
from pathlib import Path
w=Path(__file__).resolve().parent;lavoro=Path(os.environ['BANCO_LAVORO'])
os.environ.setdefault('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}'); os.environ.setdefault('DBUS_SESSION_BUS_ADDRESS', f"unix:path={os.environ['XDG_RUNTIME_DIR']}/bus")
rid=sys.argv[1]  # identificativo della sessione = cartella dei risultati sotto BANCO_LAVORO
name='fable-rev03-'+rid.replace('#','-');helper='colibri-ram-a-20261220'
def output(*args):return sp.check_output(args,text=True).strip()
def logged(s):print(datetime.datetime.now().astimezone().isoformat(),s,flush=True)
def gpu_used():return int((Path('/sys/class/drm')/gpu.name/'device/mem_info_vram_used').read_text())
def running(n):return sp.run(['docker','inspect','--format','{{.State.Running}}',n],text=True,capture_output=True).stdout.strip()=='true'
def flags():return Path('/proc/pressure/memory').read_text().split('full avg10=')[1].split()[0]
def health():
 for user,units in (([],['ssh','docker','apache2','mongod','postgresql@15-main']),(['--user'],['mi50-cooling','ai-provider-gateway','ai-provider-m40','ai-provider-sentinella','voce','voce-codex'])):
    assert output('systemctl',*user,'is-active',*units).splitlines()==['active']*len(units)
def snap():
 groups={}
 for user,u in [(False,v) for v in ('ssh','docker','apache2','mongod','postgresql@15-main')]+[(True,v) for v in ('mi50-cooling','ai-provider-gateway','ai-provider-m40','ai-provider-sentinella','voce','voce-codex')]:
    cg=output('systemctl',*(['--user'] if user else []),'show','-p','ControlGroup','--value',u)
    groups[u]=Path('/sys/fs/cgroup')/cg.lstrip('/')
 return groups
def service_state(groups):
 return {u:(int((p/'memory.swap.current').read_text()),int(dict(l.split() for l in (p/'memory.events').read_text().splitlines())['oom_kill'])) for u,p in groups.items()}
def guard():
 now=service_state(groups)
 if any(now[k][0]-v[0]>=256*2**20 or now[k][1]>v[1] for k,v in initial.items()):raise RuntimeError('pressione su un servizio protetto')
 if float(flags())>=5:raise RuntimeError('pressione RAM')
 if int(dict((l.split(':')[0],l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines())['MemAvailable'])<8*2**20:raise RuntimeError('margine RAM')
def sig(signum,frame):raise KeyboardInterrupt
for sigtype in (signal.SIGTERM,signal.SIGINT):signal.signal(sigtype,sig)
gpu=Path('/dev/dri/by-path/pci-0000:05:00.0-render').resolve(strict=True)
assert (Path('/sys/class/drm')/gpu.name/'device/vendor').read_text().strip()=='0x1002'
lock=(Path.home()/'ai-provider/state/mi50.lock').open('rb')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
me_started=False;child=None
try:
 st=json.loads(output(str(Path.home()/'.local/bin/mi50-profili'),'stato'));q=st['qwen4']
 assert st['mi50_riservata'] and not st['flash_container'] and not any(q[k] for k in ('pid','requests','waiting','switching'))
 assert gpu_used()<32*2**20 and sp.run(['fuser',gpu],capture_output=True).returncode==1 and 'No KFD PIDs' in output('rocm-smi','--showpids')
 assert not running(name) and not (lavoro/rid).exists()
 health();groups=snap();initial=service_state(groups);guard()
 if not running(helper):
    sp.run(['docker','start',helper],stdout=sp.DEVNULL,check=True);me_started=True
 since=output('docker','inspect','--format','{{.State.StartedAt}}',helper)
 while 'READY 39362309466' not in output('docker','logs','--since',since,helper).splitlines():
    guard();assert running(helper);time.sleep(2)
 logged('helper pronto, MI50 sotto lock')
 child=sp.Popen([sys.executable,'-I','suite.py',rid],cwd=w,env=dict(os.environ,ASTRA_LOCK_OWNER=str(os.getpid())))
 while child.poll() is None:guard();time.sleep(1)
 if child.returncode:raise RuntimeError(f'suite exit {child.returncode}')
finally:
 if child and child.poll() is None:
    if running(name):sp.run(['docker','stop',name],stdout=sp.DEVNULL)
    child.terminate();child.wait()
 if running(name):sp.run(['docker','stop',name],check=True,stdout=sp.DEVNULL)
 if me_started:sp.run(['docker','stop',helper],check=True,stdout=sp.DEVNULL)
 logged(dict(helper_attivo=running(helper),MI50_MiB=gpu_used()/2**20,banco_attivo=running(name),render_aperto=sp.run(['fuser',gpu],capture_output=True).returncode==0))
 lock.close()

