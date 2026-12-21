"""Compare complete router top-k sets and vocabulary logits on the same forced tokens."""
import argparse, json, struct
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('reference',type=Path);p.add_argument('control',type=Path);p.add_argument('candidate',type=Path);p.add_argument('output',type=Path)
args=p.parse_args()
def read(folder):
    routes=[[] for _ in range(48)]
    with (folder/'rotte.bin').open('rb') as f:
        while head:=f.read(12):
            layer,rows,k=struct.unpack('<III',head)
            assert k==10 and layer<48
            buf=np.frombuffer(f.read(rows*k*4),'<i4').reshape(rows,k)
            for row in buf:
                assert len(set(row))==10 and min(row)>=0 and max(row)<512
            routes[layer].extend(buf.tolist())
    a=np.asarray(routes)
    assert a.shape==(48,16,10)
    logits=np.fromfile(folder/'logit.f32','<f4').astype('d').reshape(2,248320)
    assert np.isfinite(logits).all()
    return a,logits
ref,ref_logits=read(args.reference)
report={'reference':'HIP, existing forced-token trace','tested_positions':[14,15],'comparisons':{}}
for key,folder in [('control',args.control),('candidate',args.candidate)]:
    route,logits=read(folder)
    equal=np.all(np.sort(route)==np.sort(ref),axis=2)
    report['comparisons'][key]=dict(equal_sets=int(equal.sum()),sets_total=int(equal.size),prefill_equal=int(equal[:,:15].sum()),
        decode_equal=int(equal[:,15].sum()),decode_order_equal=int((route[:,15]==ref[:,15]).all(axis=1).sum()),
        decode_first_different_layer=next((int(i) for i in np.flatnonzero(~equal[:,15])),None),
        decode_layer14={'overlap':len(set(ref[14,15]) & set(route[14,15])),'hip':ref[14,15].tolist(),'vulkan':route[14,15].tolist()},
        top1_gpu=logits.argmax(1).tolist(),top1_reference=ref_logits.argmax(1).tolist(),
        relative_logit_l2=[float(np.linalg.norm(x-y)/np.linalg.norm(y)) for x,y in zip(logits,ref_logits,strict=True)])
args.output.write_text(json.dumps(report,indent=2)+'\n')
print({k:(v['equal_sets'],v['decode_equal'],v['decode_first_different_layer'],v['relative_logit_l2']) for k,v in report['comparisons'].items()})
