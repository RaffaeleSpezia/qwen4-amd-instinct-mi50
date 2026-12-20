"""One complete arm. Capture all inputs and outputs, stop the worker and release the GPUs."""
from pathlib import Path
import importlib.util
import json
import os
import shutil
import subprocess as sp
import sys
import threading
import time

from cartelle import label_for

root=Path(__file__).resolve().parents[2]
lab=root.parent
legacy_path=lab/'esperimenti/m40-residenza/serie.py'
spec=importlib.util.spec_from_file_location('monitor_m40',legacy_path)
legacy=importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
mode=sys.argv[1]
assert mode in ('off','cpu-gate','shadow','prefetch','m40-gate')
label=label_for(mode)
saved=lab/'A'/label
assert not saved.exists() and legacy.gpu_free()
assert not sp.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader']).strip()
fixture=root/'catalogo'
assert json.loads((fixture/'m40-gate-fixture-cpu-gate.json').read_bytes())['errore_massimo_tutti_gli_score']<1e-5
assert json.loads((fixture/'m40-gate-fixture-m40-gate.json').read_bytes())['errore_massimo_tutti_gli_score']<1e-5
ram=Path('/dev/shm')/('colibri-gate-'+mode+'-'+str(time.monotonic_ns()))
ram.mkdir(mode=0o700)
stop=threading.Event()
worker=None;monitor=None
with (ram/'worker.log').open('x') as log:
    try:
        if mode!='off':
            cpu=mode=='cpu-gate'
            env=dict(os.environ,CUDA_VISIBLE_DEVICES='' if cpu else '0',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
            python=Path.home()/('venv-rocm311/bin/python' if cpu else '.venv-m40-gemma4/bin/python')
            args=[lab/'esperimenti/m40-periodica/worker.py',ram] if mode in ('shadow','prefetch') else [root/'ricette/gate_m40/worker.py',ram,mode,fixture/'m40-calibrazione-indipendente.json']
            worker=sp.Popen(['taskset','-c','7-11,19-23',python,'-u',*args],env=env,stdout=log,stderr=sp.STDOUT)
            while not (ram/'ready.json').is_file():
                if worker.poll() is not None:
                    raise RuntimeError('Worker uscito durante la verifica iniziale')
                time.sleep(.2)
        monitor=threading.Thread(target=legacy.monitor,args=(label,ram,worker,stop)); monitor.start()
        sp.run([sys.executable,root/'ricette/pool-esclusivo.py','--stage','q8-q51','--pool-intero','--solo-gu',
                '--profondita-probabilita','--scarta-sotto-dieci','--ordine-down','--prefill-stabile','--gate-m40',mode,'--traccia-gate',ram,*(['--ripresa-gate'] if label.endswith('-r1') else [])],check=True)
    finally:
        stop.set()
        if monitor:monitor.join()
        if worker:
            (ram/'stop').touch()
            rc=worker.wait()
        if saved.is_dir():
            for f in ram.iterdir():
                if f.is_file():
                    shutil.copyfile(f,saved/f.name)
assert not worker or rc==0
pilot=root/('VULKAN-MODELLO-'+label.removeprefix('mtp-pool-diretto-').upper())
run=json.loads((pilot/'esperimento.json').read_bytes())
cases=run['casi_gate']
(saved/'serie.json').write_text(json.dumps(dict(mode=mode,cases=cases),indent=2)+'\n')
assert run['servizi_finali'] and 'arresto_protezione' not in run and run['config_viva_verificata']
assert run['client_exit']==0 and all((saved/c/'answer.txt').is_file() for c in cases), run['esito']
if mode in ('cpu-gate','m40-gate'):
    assert (saved/'pairs.jsonl').stat().st_size>0
    assert bool((saved/'events.tsv').read_text().strip()),'Nessun messaggio di controllo ricevuto dal motore'
