"""Continue the exclusive live comparison from its verified OFF arm, preserving every run."""
import fcntl
import json
from pathlib import Path
import subprocess as sp
import sys

root=Path(__file__).resolve().parents[2]
base='mtp-pool-diretto-q8-q51-intero-gu-probabilita-ordine-down-stabile-gate-'
order=['off','cpu-gate','shadow','prefetch','m40-gate']
here=Path(__file__).parent
controls=('binario','mappa','kernel_gu','kernel_down','contesto')
with (root/'VULKAN-M40-GATE-BUILD/serie.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    baseline=None
    for mode in order:
        folder=root.parent/'A'/(base+mode)
        if mode!='off' and not folder.exists():
            sp.run([sys.executable,here/'braccio.py',mode],check=True)
        if not (folder/'serie.json').is_file():
            raise SystemExit('Braccio già presente e senza stato finale: verificare '+mode)
        resultfile=root/'catalogo'/('m40-gate-misura-'+mode+'.json')
        if not resultfile.exists():
            sp.run([str(Path.home()/'venv-rocm311/bin/python'),here/'misure.py',mode],check=True)
        result=json.loads(resultfile.read_bytes())
        assert result['modo']==mode and result['cinque']['minimo']>=10
        if mode=='off':
            baseline=result
        else:
            assert all(result[k]==baseline[k] for k in controls)
            assert all(r['richiesta_sha256']==baseline['casi'][case]['richiesta_sha256'] for case,r in result['casi'].items())
        print(json.dumps(dict(braccio=mode,ora=result['ora'],cinque=result['cinque'],inediti=result['inediti'])),flush=True)
