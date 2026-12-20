"""Audit rank parity and the wire shortlist against archived calibration anchors on both devices."""
from pathlib import Path
import sys
import json
import numpy as np
import torch

from worker import CpuRank, M40Rank, Gate, root, rete, L,E
from tracce import records, SIZES, sha


def main(work, mode):
    folder=root.parent/'A/mtp-pool-diretto-q8-q51-intero-gu-probabilita-ordine-down-stabile-calibra-m40'
    fit=json.loads((root/'catalogo/m40-calibrazione-indipendente.json').read_bytes())
    neural=mode=='m40-gate'
    if neural:
        rete.load()
    key='rete' if neural else 'cpu'
    gate=Gate(fit,key)
    rank=M40Rank() if neural else CpuRank()
    n,rows,anchors=records(folder,2)
    oracle=np.load(work/f'{folder.name}-2.npy',mmap_mode='r')
    last=0;worst=0.;moves=0;transmitted=0
    for i,(pos,(_,hidden,mask)) in enumerate(sorted(anchors.items())):
        end=n+pos
        for start in range(last,end,128):
            rank.add(rows[start:min(start+128,end)],pos==0)
        last=end
        score=rank.scores(hidden.tobytes() if neural else b'',pos)
        expected=oracle[i,int(neural)]
        worst=max(worst,float(np.abs(score.cpu().numpy()-expected).max()))
        pairs=gate.shortlist(score,np.packbits(~mask,bitorder='little').tobytes(),pos)
        if pairs is None:
            continue
        transmitted+=1
        costs=json.loads((root/'catalogo/replay-costo-miss.json').read_bytes())['misure']
        for c,v,gain in pairs:
            assert not mask[c] and mask[v] and SIZES[c]==SIZES[v]
            b, vb=np.searchsorted(fit['bins'],expected[[c,v]])
            unit=next(x for x in costs.values() if x['byte']==SIZES[c])
            gain_reference=(fit['bande'][key]['lower'][b]-fit['bande'][key]['upper'][vb])*unit['min_us_per_miss']-unit['byte']*1e6/(6.57*2**30)
            assert abs(gain_reference-gain)<.02 and gain>gate.fee
        assert len({c for c,_,_ in pairs})==len({v for _,v,_ in pairs})==len(pairs)
        moves+=len(pairs)
    assert worst<1e-5 and transmitted>0
    out=dict(modo=mode,ancore=len(anchors),piani_non_ridondanti=transmitted,coppie_idonee=moves,errore_massimo_tutti_gli_score=worst,
             input_sha256=sha(folder/'turn-002.bin'),score_sha256=sha(work/f'{folder.name}-2.npy'))
    (root/'catalogo'/('m40-gate-fixture-'+mode+'.json')).write_text(json.dumps(out,indent=2)+'\n')
    print(out)


if __name__=='__main__':
    torch.set_num_threads(1)
    with torch.inference_mode():
        main(Path(sys.argv[1]),sys.argv[2])
