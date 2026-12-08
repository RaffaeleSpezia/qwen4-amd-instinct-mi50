#!/home/lele/ai-provider/runtimes/api/bin/python
"""Isolated, uncapped MI50 probes with complete request/response artifacts."""
import argparse
import asyncio
import datetime
import fcntl
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import httpx

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[1]
sys.path.insert(0, str(BASE))
import provider

async def restore_slots(cache):
    async with httpx.AsyncClient(timeout=None, trust_env=False) as client:
        return await cache.restore(client)

async def save_slots(cache):
    async with httpx.AsyncClient(timeout=None, trust_env=False) as client:
        await cache.save(client)

p = argparse.ArgumentParser()
p.add_argument('--baseline', choices=['pippo38', 'qwen3.8-27b'])
p.add_argument('--pippo-vulkan', choices=['local', 'mapped'],
               help='Test Pippo38 with the installed Vulkan build and the selected KV placement')
p.add_argument('--quant', choices=['UD-Q4_K_M', 'UD-Q5_K_XL', 'UD-Q8_K_XL'])
p.add_argument('--profile', choices=['cpu-experts', 'gpu-cache', 'gpu-cache-numa0', 'host-kv', 'split', 'gpu'], default='cpu-experts')
p.add_argument('--cache-mib', type=int, default=1024)
p.add_argument('--cpu-share', type=float, default=0.0)
p.add_argument('--mtp', action='store_true')
p.add_argument('--pippo-draft-width', type=int, help='Number of simultaneous embedded MTP proposals, independent of output length')
p.add_argument('--ubatch', type=int)
p.add_argument('--gpu-layers', type=int, default=24)
p.add_argument('--host-expert-layers', type=int)
p.add_argument('--screen', action='store_true')
p.add_argument('--xhigh', action='store_true', help='Request the xhigh reasoning mode of Qwen4')
p.add_argument('--runtime', choices=['mi50-rocm72', 'mi50-rocm633', 'mi50-vulkan'], default='mi50-rocm72')
p.add_argument('--managed-memory', action='store_true')
p.add_argument('--vk-system-memory', action='store_true')
p.add_argument('--vk-mapped-kv', action='store_true', help='Allocate the full Vulkan KV cache in GPU-addressable system RAM')
p.add_argument('--host-mmproj', action='store_true')
p.add_argument('--slot-check', choices=['save', 'restore', 'cold'])
p.add_argument('--slot-dir', type=Path)
p.add_argument('--load-only', action='store_true')
a = p.parse_args()
if a.pippo_draft_width is not None and (a.baseline != 'pippo38' or not a.mtp or a.pippo_draft_width < 1):
    p.error('--pippo-draft-width requires --baseline pippo38 --mtp and a positive integer')
if a.xhigh and not a.quant:
    p.error('--xhigh requires a Qwen4 model')
if a.pippo_vulkan and (a.baseline != 'pippo38' or a.slot_check or a.quant or a.runtime != 'mi50-rocm72'):
    p.error('--pippo-vulkan requires an isolated Pippo38 baseline')
if a.baseline and a.mtp and a.baseline != 'pippo38':
    p.error('The embedded MTP comparison is configured for Pippo38')
if not a.baseline and not a.quant:
    p.error('Choose an existing baseline or an approved quantization')
if a.slot_check and (not a.baseline or not a.slot_dir):
    p.error('--slot-check requires a baseline and an isolated slot directory')
name = a.baseline or ('qwen4-' + a.quant + '-' + a.profile)
label = name + ('-vulkan-' + a.pippo_vulkan if a.pippo_vulkan else '')
if a.baseline and a.mtp:
    label += '-mtp'
    if a.pippo_draft_width is not None:
        label += f'-d{a.pippo_draft_width}'
if a.xhigh:
    label += '-xhigh'
run = ROOT / 'runs' / (datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + label)
run.mkdir(parents=True, mode=0o700)
(run / 'probe-used.py').write_bytes(Path(__file__).read_bytes())
result = {'name': name, 'status': 'preflight', 'tests': [], 'generation_cap': None, 'inference_timeout': None}
def save(name, value):
    provider.save_json(run / name, value)
def checkpoint():
    save('result.json', result)
    print(json.dumps({k:v for k,v in result.items() if k != 'command'}, ensure_ascii=False), flush=True)
checkpoint()
PORT = 18084
runtime = BASE / 'runtimes' / a.runtime
build = ROOT / 'build-74e7f44'
backend = {'mi50-rocm72': 'hip', 'mi50-rocm633': 'hip633', 'mi50-vulkan': 'vulkan'}[a.runtime]
if a.vk_mapped_kv:
    if a.baseline or a.runtime != 'mi50-vulkan' or a.profile != 'gpu':
        p.error('--vk-mapped-kv requires a Vulkan Qwen4 GPU test')
    backend = 'vulkan-mapped-kv'
if a.runtime == 'mi50-rocm633':
    runtime = build / backend / 'runtime'
binary_dir = runtime if a.baseline else build / backend / 'bin'
if a.baseline:
    model = provider.entry(a.baseline)
    cfg = model['serving']
    spec = 'draft-mtp' if a.mtp else cfg.get('speculative', 'none')
    cmd = provider.build_command(a.baseline, cfg['kv_profile'], cfg['kv_device'], cfg['runtime'], spec)
    cmd[cmd.index('--port') + 1] = str(PORT)
    # Never restore or overwrite production slots.
    i = cmd.index('--slot-save-path')
    del cmd[i:i+2]
    if a.pippo_vulkan:
        runtime = BASE / 'runtimes' / 'mi50-vulkan-mapped-kv'
        cmd[0] = str(runtime / 'llama-server')
        cmd += ['--device', 'Vulkan0', '--log-verbosity', '4']
    if a.baseline == 'pippo38' and a.mtp:
        if a.pippo_draft_width is not None:
            cmd += ['--spec-draft-n-max', str(a.pippo_draft_width)]
        # Size the compute buffers independently of context and KV precision.
        if a.ubatch:
            cmd += ['--ubatch-size', str(a.ubatch), '--spec-draft-n-ubatch', str(a.ubatch)]
    if a.slot_check:
        a.slot_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        cmd += ['--slot-save-path', str(a.slot_dir)]
    arch = model['gguf']['metadata']['general.architecture']
    expected_ctx = model.get('ctx_size') or model['gguf']['metadata'][arch + '.context_length']
else:
    manifest = json.loads((ROOT / ('download-' + a.quant + '.json')).read_text())
    if not manifest.get('complete') or len(manifest['files']) != 3:
        raise RuntimeError('The complete package has not been downloaded and verified')
    for item in manifest['files']:
        if not item.get('verified') or Path(item['path']).stat().st_size != item['bytes']:
            raise RuntimeError('Model file does not match the verified manifest')
    path = next(x['path'] for x in manifest['files'] if '00001-of' in x['path'])
    mmproj = next(x['path'] for x in manifest['files'] if 'mmproj' in x['path'])
    expected_ctx = 1048576
    cmd = [str(binary_dir / 'llama-server'), '--model', path, '--mmproj', mmproj, '--alias', name,
           '--host', '127.0.0.1', '--port', str(PORT), '--n-gpu-layers', 'all',
           '--ctx-size', '0', '--fit', 'off', '--parallel', '-1', '--kv-unified',
           '--cont-batching', '--cache-prompt', '--cache-ram', '-1',
           '--cache-type-k', 'f16', '--cache-type-v', 'f16', '--flash-attn', 'on',
           '--jinja', '--predict', '-1', '--timeout', '-1', '--no-context-shift',
           '--reasoning', 'auto', '--reasoning-effort', 'high', '--reasoning-budget', '-1',
           '--reasoning-preserve', '--metrics', '--slots', '--log-verbosity', '4', '--temp', '1.0', '--top-p', '0.95',
           '--top-k', '20', '--min-p', '0.0', '--load-mode', 'none', '--lazy-mode', 'off',
           '-ot', 'per_layer_token_embd=CPU']
    if a.profile == 'host-kv':
        cmd.append('--no-kv-offload')
        if a.host_expert_layers is not None:
            cmd += ['--n-cpu-moe', str(a.host_expert_layers)]
    elif a.profile == 'split':
        cmd[cmd.index('--n-gpu-layers') + 1] = str(a.gpu_layers)
        cmd += ['--n-cpu-moe', str(30 if a.host_expert_layers is None else a.host_expert_layers)]
    elif a.profile != 'gpu':
        cmd.append('--cpu-moe')
    if a.host_mmproj:
        cmd.append('--no-mmproj-offload')
    if a.ubatch:
        cmd += ['--ubatch-size', str(a.ubatch)]
    if a.profile.startswith('gpu-cache'):
        cmd += ['--moe-cache-mib', str(a.cache_mib), '--moe-cache-cpu-share', str(a.cpu_share)]
    if a.mtp:
        cmd += ['--spec-type', 'draft-mtp', '--cache-type-k-draft', 'f16', '--cache-type-v-draft', 'f16']
    if a.profile.endswith('numa0'):
        cmd += ['--numa', 'numactl', '--threads', '12', '--threads-batch', '12']
        cmd = ['/usr/bin/numactl', '--cpunodebind=0', '--membind=0'] + cmd
    if a.runtime == 'mi50-vulkan':
        cmd += ['--device', 'Vulkan0']

env = {k:v for k,v in os.environ.items() if not k.startswith('LLAMA_ARG_')}
env.update(HSA_OVERRIDE_GFX_VERSION='9.0.6', HIP_VISIBLE_DEVICES='0', HSA_ENABLE_SDMA='0',
           LD_LIBRARY_PATH=str(runtime), ROCBLAS_TENSILE_LIBPATH=str(runtime / 'rocblas/library'))
if a.runtime == 'mi50-vulkan':
    env['VK_ICD_FILENAMES'] = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'
if not a.baseline:
    env['LD_LIBRARY_PATH'] = str(binary_dir) + ':' + str(runtime)
if a.managed_memory:
    if a.runtime == 'mi50-vulkan' or a.baseline:
        raise ValueError('Managed HIP memory is an experimental ROCm placement')
    env['GGML_CUDA_ENABLE_UNIFIED_MEMORY'] = '1'
if a.vk_system_memory:
    if a.runtime != 'mi50-vulkan' or a.baseline:
        raise ValueError('System memory fallback requires the experimental Vulkan runtime')
    env['GGML_VK_ALLOW_SYSMEM_FALLBACK'] = '1'
if a.vk_mapped_kv:
    env['GGML_VK_MAPPED_KV'] = '1'
if a.pippo_vulkan:
    env['VK_ICD_FILENAMES'] = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'
    env['GGML_VK_ALLOW_SYSMEM_FALLBACK'] = '1'
    env.pop('GGML_VK_MAPPED_KV', None)
    if a.pippo_vulkan == 'mapped':
        env['GGML_VK_MAPPED_KV'] = '1'
result['command'] = cmd
result['expected_context'] = expected_ctx
save('invocation.json', {'command':cmd, 'environment':{k:env[k] for k in ['HSA_OVERRIDE_GFX_VERSION','HIP_VISIBLE_DEVICES','HSA_ENABLE_SDMA','LD_LIBRARY_PATH','ROCBLAS_TENSILE_LIBPATH','GGML_CUDA_ENABLE_UNIFIED_MEMORY','GGML_VK_ALLOW_SYSMEM_FALLBACK','GGML_VK_MAPPED_KV','GGML_VK_DISABLE_INTEGER_DOT_PRODUCT','GGML_VK_PERF_LOGGER','GGML_VK_PERF_LOGGER_FREQUENCY','GGML_VK_MEMORY_LOGGER','VK_ICD_FILENAMES'] if k in env},
                         'precision_policy':'existing production baseline, or selected Qwen4 weights plus FP16 KV',
                         'context_policy':'full native context; no fitting or shifting', 'generation_cap':None, 'timeout':None})
key = (BASE / 'config/api-key').read_text().strip()
with httpx.Client(timeout=None, trust_env=False) as c:
    state = c.get('http://127.0.0.1:18080/internal/mi50', headers={'Authorization':'Bearer '+key}).raise_for_status().json()
    save('gateway-before.json', state)
    if any(state.get(k) for k in ['requests','waiting','switching','pid']):
        result['status'] = 'production_busy'
        checkpoint()
        raise RuntimeError('Production MI50 is occupied; leave it untouched')
provider.cooling_ready()
lock = (BASE / 'state/mi50.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
if list(Path('/sys/class/kfd/kfd/proc').iterdir()):
    raise RuntimeError('MI50 already in use')
with socket.socket() as s:
    if s.connect_ex(('127.0.0.1', PORT)) == 0:
        raise RuntimeError('Probe port already in use')
marker = Path('/dev/shm/mi50_occupata')
marker.write_text(str(os.getpid()) + '\n')
process = None
t0 = time.monotonic()
try:
    with (run / 'server.log').open('wb') as log:
        process = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, pass_fds=(lock.fileno(),))
    with httpx.Client(base_url=f'http://127.0.0.1:{PORT}', timeout=None, trust_env=False) as c:
        while True:
            if process.poll() is not None:
                raise RuntimeError(f'Server exited with code {process.returncode}')
            try:
                if c.get('/health').status_code == 200:
                    break
            except httpx.ConnectError:
                pass
            time.sleep(0.25)
        result['startup_s'] = time.monotonic() - t0
        props = c.get('/props').raise_for_status().json()
        save('props.json', props)
        effective = props['default_generation_settings']
        assert effective['n_ctx'] == expected_ctx, effective['n_ctx']
        assert effective['params']['n_predict'] == -1, effective['params'].get('n_predict')
        ids = {x['id'] for x in c.get('/v1/models').raise_for_status().json()['data']}
        assert name in ids, ids
        save('libraries.json', sorted({x.split()[-1] for x in Path(f'/proc/{process.pid}/maps').read_text().splitlines() if '.so' in x}))
        for dev in Path('/sys/class/drm').glob('card*/device'):
            if (dev / 'vendor').exists() and (dev / 'vendor').read_text().strip() == '0x1002':
                result['vram_after_load'] = int((dev / 'mem_info_vram_used').read_text())
        result['effective_context'] = effective['n_ctx']
        result['status'] = 'ready'
        checkpoint()
        history = {'messages':[{'role':'user','content':'Verifica di conservazione della cronologia.'},
                               {'role':'assistant','content':'Ricevuto.','reasoning_content':'QWEN4_HISTORY_PRESERVED_20261206'},
                               {'role':'user','content':'Continua.'}]}
        save('history-request.json', history)
        tr = c.post('/apply-template', json=history)
        (run / 'history-response.json').write_bytes(tr.content)
        tr.raise_for_status()
        assert 'QWEN4_HISTORY_PRESERVED_20261206' in tr.json()['prompt'], 'Reasoning history was discarded'
        if not a.load_only:
            # Fixed public technical input, identical across models; not a context window reduction.
            corpus = Path('/mnt/lab/ai-provider-build/bench-confronto/testo-ppl.txt').read_text()
            corpus = corpus[:64000]
            pivot = corpus.rfind('\n',0,len(corpus)//2) + 1
            corpus = corpus[:pivot] + '\nNota interna di magazzino: il codice del deposito è VERDE-4721.\n' + corpus[pivot:]
            tasks = [
                ('coding', [{'role':'user','content':'Implementa in Python una cache LRU con capacità configurabile, operazioni get e put in O(1), gestione delle chiavi mancanti e aggiornamento di una chiave esistente. Includi test per i casi limite e spiega perché la complessità è O(1).'}]),
                ('long-context', [{'role':'user','content':corpus + '\n\nQual è il codice del deposito citato nella nota interna? Spiega come lo hai individuato e riporta il contenuto della nota.'}]),
            ]
            if a.screen:
                tasks = [('screen', [{'role': 'user', 'content':
                    'Un magazzino riceve 17 casse da 23 pezzi. Vende 148 pezzi e ne riacquista 35. Calcola la giacenza finale, mostra i passaggi e verifica con un secondo calcolo.'}])]
            if a.slot_check:
                import slot_cache
                slot_cache.URL = str(c.base_url).rstrip('/')
                cache = slot_cache.SlotCache(name, model)
                cache.directory = a.slot_dir
                cache.manifest = a.slot_dir / 'automatic-slots.json'
                tasks = [tasks[1]]
                if a.slot_check != 'save':
                    tasks = [('followup', json.loads((a.slot_dir / 'followup.json').read_text()))]
                if a.slot_check == 'restore':
                    before = time.monotonic()
                    result['restored'] = asyncio.run(restore_slots(cache))
                    result['restore_s'] = time.monotonic() - before
                    if not result['restored']:
                        raise RuntimeError('No saved slot was restored')
            for task_name, messages in tasks:
                payload = {'model':name, 'messages':messages, 'stream':True, 'stream_options':{'include_usage':True}, 'seed':42}
                if a.xhigh:
                    payload['reasoning_effort'] = 'xhigh'
                save(task_name + '-request.json', payload)
                if a.xhigh:
                    rendered = c.post('/apply-template', json=payload)
                    (run / (task_name + '-template.json')).write_bytes(rendered.content)
                    rendered.raise_for_status()
                    assert 'Reasoning effort is set to xhigh.' in rendered.json()['prompt']
                start = time.monotonic()
                first_token = None
                first_content = None
                timings = None
                usage = None
                reasons = []
                message = {'role':'assistant', 'content':'', 'reasoning_content':''}
                with c.stream('POST','/v1/chat/completions',json=payload) as r:
                    save(task_name + '-headers.json', {'status':r.status_code, 'headers':dict(r.headers)})
                    with (run / (task_name + '-response.sse')).open('wb') as f:
                        for line in r.iter_lines():
                            f.write((line+'\n').encode()); f.flush()
                            if not line.startswith('data: ') or line[6:] == '[DONE]':
                                continue
                            event = json.loads(line[6:])
                            if event.get('timings'): timings = event['timings']
                            if event.get('usage'): usage = event['usage']
                            if event.get('error'): raise RuntimeError(event['error'])
                            for choice in event.get('choices',[]):
                                delta = choice.get('delta',{})
                                for field in ['content','reasoning_content']:
                                    if delta.get(field):
                                        if first_token is None: first_token = time.monotonic()-start
                                        if field == 'content' and first_content is None: first_content = time.monotonic()-start
                                        message[field] += delta[field]
                                if choice.get('finish_reason'): reasons.append(choice['finish_reason'])
                    r.raise_for_status()
                save(task_name + '-message.json', message)
                record = {'task':task_name, 'elapsed_s':time.monotonic()-start, 'first_token_s':first_token, 'first_content_s':first_content,
                          'timings':timings, 'usage':usage, 'finish_reasons':reasons}
                if task_name == 'long-context': record['needle_found'] = 'VERDE-4721' in message['content']
                result['tests'].append(record)
                checkpoint()
                if 'length' in reasons:
                    raise RuntimeError('Generation stopped at a capacity/length boundary; this test is not a complete response')
            if a.slot_check == 'save':
                provider.save_json(a.slot_dir / 'followup.json', messages + [message, {'role':'user','content':'Ricontrolla il codice sulla nota originale e riportalo con il colore e le quattro cifre.'}])
                before = time.monotonic()
                asyncio.run(save_slots(cache))
                result['save_s'] = time.monotonic() - before
                if not json.loads(cache.manifest.read_text())['slots']:
                    raise RuntimeError('No nonempty slot saved')
        for endpoint in ['slots','metrics']:
            (run / (endpoint + '.txt')).write_bytes(c.get('/'+endpoint).content)
        result['status'] = 'load_checked' if a.load_only else 'completed_pending_quality_review'
except BaseException as e:
    result.update(status='failed', error=repr(e))
    raise
finally:
    if process is not None and process.poll() is None:
        process.terminate()
        process.wait()
    if marker.exists() and marker.read_text().strip() == str(os.getpid()):
        marker.unlink()
    result['total_s'] = time.monotonic()-t0
    checkpoint()
