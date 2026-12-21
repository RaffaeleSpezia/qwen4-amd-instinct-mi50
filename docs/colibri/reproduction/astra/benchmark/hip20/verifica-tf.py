"""Check placement independently from teacher-forced outputs on the immutable fixture."""
import argparse, hashlib, json, re, struct
from pathlib import Path
import math
p=argparse.ArgumentParser()
p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('types',type=Path)
a=p.parse_args()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw=(a.candidate/'motore.log').read_text(errors='replace')
report=json.loads((a.candidate/'run.json').read_bytes())
assert report['rc']==0 and report['healthy'] and not report['guard']
assert 'TF audit: ctx=262144' in raw and 'KV FP16' in raw and 'host-pinned device mapping' in raw and '0 of them hybrid' in raw
def metrics(folder):
    data=(folder/'residenza.bin').read_bytes()
    assert len(data)==48*512 and set(data)=={0,1}
    mask=[data[l*512:(l+1)*512] for l in range(48)]
    types=json.loads(a.types.read_bytes())['esperti']
    widths={'Q4_K/Q4_K/Q5_1':3072000,'Q5_K/Q5_K/Q8_0':3993600,'Q4_K/Q4_K/Q8_0':3584000}
    size=sum(sum(mask[l])*widths[k] for k,ls in types.items() for l in ls)
    hits=[0,0];routes=[0,0];pos=[0]*48
    with (folder/'rotte.bin').open('rb') as f:
        while h:=f.read(12):
            layer,rows,k=struct.unpack('<III',h); assert layer<48 and k==10
            ids=list(struct.iter_unpack('<'+'i'*k,f.read(4*k*rows)))
            assert len(ids)==rows and all(0<=i<512 for row in ids for i in row)
            for row in ids:
                stage=int(pos[layer]>=15); hits[stage]+=sum(mask[layer][i] for i in row);routes[stage]+=k;pos[layer]+=1
    assert pos==[16]*48
    return dict(slots=sum(data),payload_bytes=size,mask_sha256=sha(folder/'residenza.bin'),hits=hits,routes=routes)
out={'control':metrics(a.baseline),'candidate':metrics(a.candidate),'arrays':{},'reads':re.findall(r'\[tf-io\] pos=(\d+) rows=(\d+) seconds=([0-9.]+) physical_read_bytes=(\d+)',raw)}
for f in ('logit.f32','rotte.bin','ultima.bin','layer.bin'):
    ctrl=sha(a.baseline/f); test=sha(a.candidate/f)
    out['arrays'][f]=dict(control_sha256=ctrl,test_sha256=test,identical=ctrl==test)
logits=(a.candidate/'logit.f32').read_bytes()
assert len(logits)==2*248320*4
out['finite']=all(math.isfinite(x) for x, in struct.iter_unpack('<f',logits))
out['passes']=bool(out['finite'] and all(i['identical'] for i in out['arrays'].values()) and len(out['reads'])==2 and all(r[3]=='0' for r in out['reads']))
(a.candidate/'verify.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['passes'],out['candidate'])
raise SystemExit(0 if out['passes'] else 1)
