"""Score every resident and missing expert from causal features, checking against archived M40 scores."""
import argparse
import importlib.util
import math
import sys
import time
import numpy as np
import torch
from tracce import ROOT,L,E,K,N,records,cases,sha,load,json,Path
old=ROOT.parent.parent/'laboratorio-colibri-2026-12-19'
sys.path.insert(0,str(old/'colibri/c/tools'))
from gguf_reader import GGUFReader

def network():
    # Keep the original forward implementation, with all tensors explicitly allocated on CPU.
    f=ROOT.parent/'esperimenti/m40-periodica/rete.py'
    spec=importlib.util.spec_from_file_location('rete_archiviata',f)
    net=importlib.util.module_from_spec(spec);spec.loader.exec_module(net)
    weights=old/'modelli/predittore-flash/flashnext-pred-v4.moepred'
    assert sha(weights)=='ea16f1dee94a835c4d6ebabd8e07040bedc36df4768a099373c7bb56d27b02e2'
    with GGUFReader(weights) as gg:
        net.meta={k[14:]:v for k,v in gg.metadata.items() if k.startswith('moe_predictor.')}
        net.W={}
        for t in gg.tensors:
            assert t['type_name']=='F32'
            net.W[t['name']]=torch.from_numpy(np.frombuffer(gg.read_tensor(t),'<f4').copy().reshape(tuple(reversed(t['dims']))))
    net.nl,net.ne,net.prior_i=L,E,8
    net.route=net.meta['route_maps'];net.routes=torch.tensor(net.route)
    pairs=net.meta['overlap_pairs'];net.pair_a=torch.tensor(pairs[::2]);net.pair_b=torch.tensor(pairs[1::2])
    net.bucket_matrix=torch.eye(len(net.meta['buckets']))
    return net,sha(f)

def counts_add(m,rows,prompt):
    # Same per-layer scatter and exponential ageing as Counts.add; IDs are committed history.
    ages=np.arange(len(rows)-1,-1,-1,dtype=np.float32)
    ids=(rows+np.arange(L)[None,:,None]*E).ravel()
    modes=[(0,64),(1,512),(2,0),(3,0)] if prompt else [(0,64),(1,512),(5,0),(6,32),(7,8)]
    for i,h in modes:
        w=np.exp2(-ages/h) if h else np.ones(len(rows),dtype=np.float32)
        if h:m[i]*=0.5**(len(rows)/h)
        np.add.at(m[i].ravel(),ids,np.repeat(w,L*K))

def mixtures(m):
    # Forecasts from the existing multiscale count maps, excluding the neural network.
    channels=m[[0,1,2,5,6,7]]
    den=channels.sum(-1,keepdims=True)
    return (channels+.01)/(den+.01*E)

def build(net,path,out):
    saved={(p['turn'],p['pos']):p for line in (path/'forecasts.jsonl').read_text().splitlines() if (p:=json.loads(line))}
    errors=[];cpu_times=[];all_top=[];durations=[]
    for turn,name in enumerate(cases(path),1):
        n,rows,anchors=records(path,turn)
        maps=np.zeros((9,L,E),np.float32)
        loss=np.zeros(6);prev=None;last=0;scores=[]
        for pos,(stamp,hid,mask) in sorted(anchors.items()):
            end=n+pos
            t0=time.perf_counter_ns()
            for start in range(last,end,128):
                counts_add(maps,rows[start:min(start+128,end)],pos==0)
            if prev is not None:
                obs=rows[last:end]
                recent=-np.log(prev[:,np.arange(L)[None,:,None],obs].clip(1e-12)).mean((1,2,3))
                loss=.75*loss+.25*recent
            parts=mixtures(maps)
            weights=np.exp(-(loss-loss.min())*2);weights/=weights.sum()
            cpu=np.einsum('c,cle->le',weights,parts).astype('f')
            prev=parts;last=end
            cpu_times.append((time.perf_counter_ns()-t0)/1e3)
            neural=net.forward(torch.from_numpy(maps),torch.from_numpy(hid),pos).mean(0).numpy()
            forecast=saved[turn,pos];assert forecast['ready_ns']>=stamp
            picks=forecast['picks'];idx=np.array([i for i,_ in picks])
            errors.append(float(np.max(np.abs(neural.ravel()[idx]-[v for _,v in picks]))))
            assert (~mask[idx]).all() and (np.isfinite(neural)).all()
            ranked=np.argpartition(np.where(mask,-np.inf,neural.ravel()),-192)[-192:]
            all_top.append(len(set(ranked)&set(idx)))
            durations.append(forecast['compute_us'])
            scores.append(np.stack([cpu.ravel(),neural.ravel()]))
        np.save(out/f'{path.name}-{turn}.npy',np.stack(scores))
    assert max(errors)<1e-4 and min(all_top)>=188, (max(errors),min(all_top))
    return dict(piani=len(errors),errore_massimo=max(errors),top192_minimo_comune=min(all_top),
                tempo_mappe_cpu_offline_us_p50=float(np.median(cpu_times)),worker_M40_storico_us_p50=float(np.median(durations)))

if __name__=='__main__':
    dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True)
    torch.set_num_threads(1)
    net,source=network()
    with torch.inference_mode():
        report={p:build(net,ROOT/'evidenze'/p,dest) for p in ('mtp-m40-shadow-r2','mtp-m40-shadow-residenza')}
    (dest/'verifica-punteggi.json').write_text(json.dumps(dict(sorgente=source,serie=report),indent=2)+'\n')
    print(report)
