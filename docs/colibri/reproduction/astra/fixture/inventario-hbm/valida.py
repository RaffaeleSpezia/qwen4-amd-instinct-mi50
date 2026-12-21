"""Cross-check measured HBM membership against packed GGUF payload and forced routes."""
import argparse,hashlib,json,struct
from collections import Counter
from pathlib import Path
import numpy as np
parser=argparse.ArgumentParser()
parser.add_argument('hip',type=Path)
parser.add_argument('vulkan',type=Path)
parser.add_argument('qwen_types',type=Path)
parser.add_argument('output',type=Path)
a=parser.parse_args()
layers=json.loads(a.qwen_types.read_bytes())['esperti']
bytes_per_type={'Q4_K/Q4_K/Q5_1':3072000,'Q5_K/Q5_K/Q8_0':3993600,'Q4_K/Q4_K/Q8_0':3584000}
width={l:bytes_per_type[k] for k,ls in layers.items() for l in ls}
assert set(width)==set(range(48))
def read(p):
    data=(p/'residenza.bin').read_bytes()
    assert len(data)==48*512 and set(data)=={0,1}
    mask=np.frombuffer(data,'u1').reshape(48,512)
    d=json.loads((p/'esperimento.json').read_bytes())
    assert d['exit_code']==0 and 'arresto_protezione' not in d and d['servizi_finali'] and d['righe_complete'] and d['logit_finiti']
    hits=Counter()
    position=Counter()
    with (p/'rotte.bin').open('rb') as f:
        while header:=f.read(12):
            l,n,k=struct.unpack('<III',header)
            ids=np.frombuffer(f.read(n*k*4),'<i4').reshape(n,k)
            assert k==10 and np.all(ids>=0) and np.all(ids<512)
            for row in ids:
                z='prefill' if position[l]<15 else 'decode'
                hits[z]+=int(mask[l,row].sum())
                position[l]+=1
    assert len(position)==48 and set(position.values())=={16}
    return mask,dict(hbm_sha256=hashlib.sha256(data).hexdigest(),slots=int(mask.sum()),payload_bytes=sum(int(mask[l].sum())*width[l] for l in width),router_hits_if_static=hits,per_layer=mask.sum(1).tolist(),logits=d['logit_sha'])
x,hip=read(a.hip)
y,vulkan=read(a.vulkan)
r=dict(hip=hip,vulkan=vulkan,distinct_members=int((x!=y).sum()),different_layers=np.flatnonzero(np.any(x!=y,axis=1)).tolist(),exact_warm_residency=bool(np.all(x==y)),scope='Placements and packed weight bytes before first forward. Transfer and temporary allocation overhead excluded. No visible-throughput measurement.')
a.output.write_text(json.dumps(r,indent=2)+'\n')
print(r['distinct_members'],hip['slots'],vulkan['slots'],hip['payload_bytes'],vulkan['payload_bytes'])
