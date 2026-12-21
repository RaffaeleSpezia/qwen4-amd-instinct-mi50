"""Recompute the native output mixer, all vocabulary logits and routed top-k on real inputs."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'sorgente/c/tools'))
from gguf_reader import GGUFReader

def load(path): return json.loads(path.read_bytes())
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
old = root.parent.parent/'laboratorio-colibri-2026-12-19'
model = Path((old/'stato/flash-gguf-dir').read_text().strip())
cfg = load(old/'modelli/flash.colibri/config.json')
fixture = load(root/'qualita/tf-fixture.json')
positions = list(range(len(fixture['prompt_ids'])-1,len(fixture['full_ids'])-1))
inventory = {t['nome']:t for t in load(root/'catalogo/pesi.json')['tensori'] if t['gruppo']=='trunk'}
labels = ('residuo','ingresso_attenzione','uscita_attenzione_o_delta','ingresso_router')
L,H,W,V = 48,2560,10240,248320

def matrix(name, x):
    """Read each original tensor in bounded blocks; dot products accumulate in float64."""
    entry = inventory[name]
    with GGUFReader(model/entry['file']) as gf:
        weight = gf.tensor(name)
        if len(weight['dims'])==1:
            assert x is None and weight['ggml_type']==0
            return np.frombuffer(gf.read_tensor(weight),'<f4').astype('d')
        cols,rows = weight['dims']
        assert x.shape[1]==cols
        stride = weight['nbytes']//rows
        out = np.empty((len(x),rows),dtype='d')
        gf.f.seek(weight['abs_offset'])
        for start in range(0,rows,256):
            num = min(rows-start,256)
            raw = gf.f.read(num*stride)
            if weight['ggml_type']==8:
                assert cols%32==0 and stride==cols//32*34
                blocks = np.frombuffer(raw,np.dtype([('scale','<f2'),('q','i1',(32,))]))
                chunk = (blocks['scale'].astype('d')[:,None]*blocks['q']).reshape(num,cols)
            else:
                assert weight['ggml_type']==0 and stride==cols*4
                chunk = np.frombuffer(raw,'<f4').reshape(num,cols).astype('d')
            out[:,start:start+num] = x@chunk.T
    assert np.isfinite(out).all()
    return out

def l2(ref, val):
    return float(np.linalg.norm(val-ref)/max(np.linalg.norm(ref),1e-30))

def read_case(case):
    meta=load(case/'esperimento.json')
    assert meta['qualificato'] and all(meta['riscontro_proiezione'].values())
    assert meta['ultima_sha256']==sha(case/'ultima.bin')
    fields = {}
    with (case/'ultima.bin').open('rb') as f:
        for p in positions:
            assert struct.unpack('<4I',f.read(16))==(p,L,W,H)
            for layer in range(L+1):
                for stage,width in enumerate((W,H) if layer==L else (W,H,H,H)):
                    vals=np.frombuffer(f.read(width*4),'<f4').astype('d')
                    assert len(vals)==width and np.isfinite(vals).all()
                    fields[p,layer,stage]=vals
        assert not f.read(1)
    routes={l:[] for l in range(L)}
    with (case/'rotte.bin').open('rb') as f:
        while header:=f.read(12):
            layer,rows,k=struct.unpack('<3I',header)
            assert k==10
            routes[layer].extend(np.frombuffer(f.read(rows*k*4),'<i4').reshape(rows,k).tolist())
    assert all(len(rr)==positions[-1]+1 for rr in routes.values())
    logits=np.fromfile(case/'logit.f32',dtype='<f4').astype('d').reshape(len(positions),V)
    return fields,routes,logits,meta

def sigmoid(x):
    return 1/(1+np.exp(-x))

cases=[root/'VULKAN-TF-PROIEZIONE',root/'HIP-TF-PROIEZIONE']
data=[read_case(c) for c in cases]
keys=[(j,p) for j in range(len(cases)) for p in positions]
def field(layer,stage):
    return np.stack([data[j][0][p,layer,stage] for j,p in keys])
# Recover the output mixer independently before evaluating the vocabulary projection.
res=field(L,0).reshape(-1,4,H)
gain=matrix('output_hc_norm.weight',None)
eps=cfg['rms_norm_eps']
norm=(res/np.sqrt((res*res).mean(axis=-1,keepdims=True)+eps)).reshape(-1,W)*gain
low=matrix('output_hc_down.weight',norm)/4
mix=sigmoid(matrix('output_hc_up.weight',low*sigmoid(low)))
mixed=(mix*norm).reshape(-1,4,H).mean(axis=1)
observed=field(L,1)
projected=matrix('output.weight',observed)
report=dict(posizioni=positions,epsilon=eps,logit_per_forward=V,backend={},differenze={},
            interpretazione='Same-input FP64 oracle per operator. Cross-backend layer deltas also include propagated errors from earlier rows. Two forced output rows per backend; no throughput measurement.')
for j,case in enumerate(cases):
    f,r,logits,meta=data[j]
    report['backend'][case.name]=dict(sonda_sha256=meta['ultima_sha256'],logit_sha256=meta['logit_sha'],
        rotte_sha256=meta['rotte_sha256'],binario_sha256=meta['binario'],patch_sha256=meta['patch_sonda_proiezione'],
        servizi_finali=meta['servizi_finali'],letture_rilevate=meta.get('letture_forward'),riscontro=meta['riscontro_proiezione'],posizioni={})
    for k,p in enumerate(positions):
        i=keys.index((j,p))
        report['backend'][case.name]['posizioni'][p]=dict(mixer_l2=l2(mixed[i],observed[i]),
            lm_head_l2=l2(projected[i],logits[k]),lm_head_max_abs=float(np.max(np.abs(projected[i]-logits[k]))),
            top1_ricalcolato=int(projected[i].argmax()),top1_osservato=int(logits[k].argmax()),router=[])
for layer in range(L):
    scores=matrix(f'blk.{layer}.ffn_gate_inp.weight',field(layer,3))
    ranks=np.argsort(-scores,axis=1,kind='stable')[:,:11]
    for i,(j,p) in enumerate(keys):
        recorded=data[j][1][layer][p]
        top=ranks[i,:10].tolist()
        s=scores[i,ranks[i]]
        report['backend'][cases[j].name]['posizioni'][p]['router'].append(dict(layer=layer,
            stesso_insieme=set(recorded)==set(top),stesso_ordine=recorded==top,decimo=int(top[-1]),
            undicesimo=int(ranks[i,-1]),margine_10_11=float(s[9]-s[10])))
for k,p in enumerate(positions):
    x,y=[d[0] for d in data]
    i0,i1=[keys.index((j,p)) for j in (0,1)]
    delta=data[1][2][k]-data[0][2][k]
    upstream=projected[i1]-projected[i0]
    report['differenze'][p]=dict(logit_l2=l2(data[0][2][k],data[1][2][k]),
        residuo_finale_l2=l2(x[p,L,0],y[p,L,0]),ingresso_lm_head_l2=l2(observed[i0],observed[i1]),
        scarto_logit_non_spiegato_su_norma_delta=l2(delta,upstream),
        strati=[dict(layer=l,**{name:l2(x[p,l,s],y[p,l,s]) for s,name in enumerate(labels)}) for l in range(L)])
(root/'catalogo/proiezione-reale.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
for name,v in report['backend'].items():
    print(name,[(p,round(z['lm_head_l2'],8),sum(r['stesso_insieme'] for r in z['router'])) for p,z in v['posizioni'].items()])
