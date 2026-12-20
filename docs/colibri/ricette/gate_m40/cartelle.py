"""Resolve a fresh run directory while preserving the CPU arm stopped before inference."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[2]
base = 'mtp-pool-diretto-q8-q51-intero-gu-probabilita-ordine-down-stabile-gate-'


def label_for(mode):
    label = base+mode
    if mode != 'cpu-gate':
        return label
    first = root.parent/'A'/label
    pilot = root/('VULKAN-MODELLO-'+label.removeprefix('mtp-pool-diretto-').upper())
    if not (pilot/'esperimento.json').exists():
        return label
    data = json.loads((pilot/'esperimento.json').read_bytes())
    if 'arresto_protezione' not in data:
        return label
    # The control sampled a system service during the scheduled logrotate reload.
    assert data.get('servizi_finali') and data['arresto_protezione']['servizi'] is False
    assert data['arresto_protezione']['oom_kill']==data['iniziale']['oom_kill']
    assert data['arresto_protezione']['swap_banco']==0 and not list(first.glob('*/request.json'))
    assert (first/'pairs.jsonl').stat().st_size==0
    return label+'-r1'
