"""O021 · lotto O020 invariato, con la sola directory shader di laboratorio montata in sola lettura. Uso: esegui.py verifica | lotto"""
import fcntl, hashlib, json, os, re, stat, subprocess as sp, sys, threading, time
from pathlib import Path
here = Path(__file__).resolve().parent
A = Path('<LAB>/laboratorio-colibri-2026-12-20/archivio-vulkan-hip')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
render = os.path.realpath('/dev/dri/by-path/pci-0000:05:00.0-render'); dev = Path('/sys/class/drm') / Path(render).name / 'device'
def utenti():
    rd = os.stat(render).st_rdev; u = {}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            for f in (p / 'fd').iterdir():
                try:
                    s = os.stat(f)
                    if stat.S_ISCHR(s.st_mode) and s.st_rdev == rd: u[p.name] = (p / 'comm').read_text().strip()
                except OSError: pass
        except OSError: pass
    return u
def rd(f):
    try: return (dev / f).read_text().strip()
    except OSError: return None
def hw():
    hm = next((dev / 'hwmon').iterdir()); t = lambda n: int((hm / n).read_text()) / 1000 if (hm / n).exists() else None
    sclk = [l for l in (rd('pp_dpm_sclk') or '').splitlines() if '*' in l]; mclk = [l for l in (rd('pp_dpm_mclk') or '').splitlines() if '*' in l]
    return dict(t=time.time(), vram_MiB=int(rd('mem_info_vram_used')) / 2**20, busy=int(rd('gpu_busy_percent')), edge_C=t('temp1_input'),
                junction_C=t('temp2_input'), mem_C=t('temp3_input'), sclk=sclk[0] if sclk else None, mclk=mclk[0] if mclk else None,
                ram_disp_GiB=int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text())[1]) / 2**20)
def controlli(fase):
    prof = sp.run([str(Path.home() / '.local/bin/mi50-profili'), 'stato'], capture_output=True, text=True).stdout
    c = dict(fase=fase, render=render, utenti_render=utenti(), docker=sp.run(['docker', 'ps', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.split(),
             mi50_riservata=json.loads(prof).get('mi50_riservata'), richieste=json.loads(prof).get('qwen4', {}).get('requests'), **hw())
    return c
def comando(gpu, out):
    """Stesso layout dei mount per la verifica senza GPU (nessun --device, sha256sum) e per il lotto."""
    c = ['docker', 'run', '--rm', '--pull', 'never', '--name', 'str-c07-021-' + ('lotto' if gpu else 'verifica'), '--network', 'none', '--read-only', '--cap-drop', 'ALL',
           '--security-opt', 'no-new-privileges', '--cpuset-cpus', '9,10', '--memory', '3g', '--memory-swap', '3g', '--user', '1000:1000',
           '--tmpfs', '/tmp:rw,size=192m', '--entrypoint', '/prova' if gpu else '/bin/sh', '-w', '/src/c',
           '--env', 'HOME=/tmp', '--env', 'VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json', '--env', 'COLI_VK_STAGED=1',
           '--env', 'COLI_VK_SECOND_HBM_HEAP=1', '--env', 'COLI_VK_UP_IMPORT=0', '--env', 'COLI_VK_HOST_POOL_IMPORT=0',
           '--env', 'COLI_FLASH_MOE_GEOMETRY=16/2/32', '--env', 'COLI_FLASH_DECODE_STAGE=q8-q51', '--env', 'COLI_LAB_VERIFY_GATE_ONLY=1',
           '--mount', f'type=bind,src={inputs["misura"]},dst=/prova,readonly',
           '--mount', f'type=bind,src={A}/worktree-vulkan-stage-misto,dst=/src,readonly',
           '--mount', f'type=bind,src={A}/VULKAN-DOWN-RIPETUTI-FIXTURE/campioni,dst=/samples,readonly',
           '--mount', f'type=bind,src={out},dst=/out',
           '--mount', f'type=bind,src={here}/shaders,dst=/src/c/shaders,readonly',   # O021: directory completa, preparata prima, su directory esistente
           man['immagine']] + (['12', '7', 'q4-q51'] if gpu else ['-c', 'cd /src/c/shaders && sha256sum * && sha256sum /prova /samples/rotte.txt /samples/q4-q51/gate /samples/q4-q51/up /samples/q4-q51/down'])
    if gpu: c[c.index('--tmpfs'):c.index('--tmpfs')] = ['--group-add', str(os.stat(render).st_gid), '--device', render]
    return c
inputs = {'misura': here / 'o020/build/misura-split', 'shader_split': here / 'shaders/chain_flash_split_stage.spv', 'shader_moe_dir': here / 'shaders/chain_moe.spv', 'shader_stage_dir': here / 'shaders/chain_flash_mixed_stage.spv', 'shader_moe': A / 'VULKAN-DOWN-Q51-WAVE32/wave.spv', 'shader_stage': A / 'VULKAN-STAGE-GU-BUILD/gate-up.spv',
          'campioni': A / 'VULKAN-DOWN-RIPETUTI-FIXTURE/campioni/rotte.txt'}
man = json.loads((here / 'manifest-021.json').read_text())
for k, p in inputs.items(): assert sha(p) == man['input'][k], k
modo = sys.argv[1]; assert modo in ('verifica', 'lotto')
out = here / modo; out.mkdir()
if modo == 'verifica':
    cmd = comando(False, out); (out / 'comando.json').write_text(json.dumps(cmd, indent=1))
    r = sp.run(cmd, capture_output=True, text=True, timeout=120); (out / 'hash-nel-container.txt').write_text(r.stdout + r.stderr)
    print(json.dumps(dict(rc=r.returncode))); sys.exit(r.returncode)

libero = controlli('prima-del-lock'); (out / 'controlli-prima-del-lock.json').write_text(json.dumps(libero, indent=1))
assert libero['mi50_riservata'] is False and not libero['richieste'] and not libero['utenti_render'], libero
with (Path.home() / 'ai-provider/state/mi50.lock').open() as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    # sotto il nostro flock mi50-profili riporta la MI50 riservata (siamo noi): si controllano gli altri utenti
    (here / 'stato.json').write_text(json.dumps(dict(ordine='021', stato='in_corso', fase='LAVORO GPU: MI50 acquisita sotto flock, lotto in esecuzione', gpu='presa', aggiornato=time.strftime('%Y-%m-%dT%H:%M:%S%z'))) + '\n')
    pre = controlli('prima'); (out / 'controlli-prima.json').write_text(json.dumps(pre, indent=1))
    assert not pre['utenti_render'] and not pre['docker'] and not pre['richieste'], pre
    assert pre['vram_MiB'] < 200 and pre['busy'] == 0 and pre['junction_C'] < 70 and pre['ram_disp_GiB'] > 32, pre
    cmd = comando(True, out)
    (out / 'comando.json').write_text(json.dumps(cmd, indent=1))
    campioni = []; stop = threading.Event()
    def camp():
        while not stop.is_set(): campioni.append(hw()); stop.wait(0.25)
    th = threading.Thread(target=camp); th.start()
    try:
        with (out / 'gpu.log').open('w') as log: rc = sp.run(cmd, stdout=log, stderr=sp.STDOUT, timeout=600).returncode
    finally:
        stop.set(); th.join(); sp.run(['docker', 'rm', '-f', 'str-c07-020-split'], capture_output=True)
    (out / 'campioni-hw.jsonl').write_text(''.join(json.dumps(c) + '\n' for c in campioni))
    time.sleep(2); post = controlli('dopo'); (out / 'controlli-dopo.json').write_text(json.dumps(post, indent=1))
(here / 'stato.json').write_text(json.dumps(dict(ordine='021', stato='in_corso', fase='GPU rilasciata, analisi', gpu='rilasciata', rc=rc, aggiornato=time.strftime('%Y-%m-%dT%H:%M:%S%z'))) + '\n')
print(json.dumps(dict(rc=rc, utenti_dopo=post['utenti_render'], vram_dopo=post['vram_MiB'])), flush=True)
sys.exit(rc)
