"""Replay observed hidden states against original GGUF matrices, without loading a model runner."""
import argparse, hashlib, json, struct, sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--gguf',type=Path,required=True,help='Shard containing output.weight and layer 0')
p.add_argument('--tools',type=Path,required=True,help='Upstream c/tools directory')
p.add_argument('--vulkan',type=Path,required=True);p.add_argument('--hip',type=Path,required=True)
p.add_argument('--epsilon',type=float,required=True);p.add_argument('--output',type=Path,required=True)
args=p.parse_args()
sys.path.insert(0,str(args.tools));from gguf_reader import GGUFReader
def rel(ref,obs):
    return float(np.linalg.norm(ref-obs)/np.linalg.norm(obs))
def read_case(folder):
    states={}
    with (folder/'ultima.bin').open('rb') as f:
        for i in range(2):
            pos,layers,width,h=struct.unpack('<4I',f.read(16))
            assert (layers,width,h)==(48,10240,2560) and pos==14+i
            for l in range(layers+1):
                for stage,k in enumerate([width,h] if l==layers else [width,h,h,h]):
                    a=np.frombuffer(f.read(k*4),'<f4')
                    assert len(a)==k and np.isfinite(a).all()
                    states[i,l,stage]=a.copy()
        assert not f.read(1)
    return states,np.fromfile(folder/'logit.f32','<f4').reshape(2,248320)
def signed_activation(x,width):
    a=x.astype('f').reshape(len(x),-1,width)
    peak=np.max(np.abs(a),axis=-1,keepdims=True)
    inv=np.divide(np.float32(127),peak,out=np.zeros_like(peak),where=peak!=0)
    return (np.clip(np.rint(a*inv),-127,127)*(peak/np.float32(127))).astype('d').reshape(x.shape)
def sigmoid(x):return 1/(1+np.exp(-x))
def array_hash(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
v,vl=read_case(args.vulkan);h,hl=read_case(args.hip)
states=[(s,i) for s in (v,h) for i in range(2)]
def field(layer,stage):return np.stack([s[i,layer,stage] for s,i in states]).astype('d')
report={'labels':['Vulkan-prefill','Vulkan-decode','HIP-prefill','HIP-decode'],
        'fixture_hashes':{label:{f:array_hash(folder/f) for f in ('ultima.bin','logit.f32')} for label,folder in [('vulkan',args.vulkan),('hip',args.hip)]}}
with GGUFReader(args.gguf) as gg:
    def weight(name,x=None):
        t=gg.tensor(name)
        if x is None:
            assert t['ggml_type']==0
            return np.frombuffer(gg.read_tensor(t),'<f4').astype('d')
        cols,rows=t['dims'];assert cols==x.shape[1]
        stride=t['nbytes']//rows;out=np.empty((len(x),rows),dtype='d')
        gg.f.seek(t['abs_offset'])
        for lo in range(0,rows,256):
            nr=min(256,rows-lo);b=gg.f.read(nr*stride)
            if t['ggml_type']==8:
                blocks=np.frombuffer(b,dtype=[('d','<f2'),('q','i1',(32,))])
                mat=(blocks['q']*blocks['d'].astype('d')[:,None]).reshape(nr,cols)
            else:
                assert t['ggml_type']==0
                mat=np.frombuffer(b,'<f4').astype('d').reshape(nr,cols)
            out[:,lo:lo+nr]=x@mat.T
        return out
    def errs(y,obs):return [rel(a,b) for a,b in zip(y,obs,strict=True)]
    x=field(48,1);y=np.concatenate([vl,hl]).astype('d')
    pred=np.split(weight('output.weight',np.concatenate([x,signed_activation(x,32),signed_activation(x,2560)])),3)
    report['head_relative_l2']={label:errs(a,y) for label,a in zip(['float','int8_block32','int8_whole_row'],pred)}
    report['head_top1']={label:arr.argmax(1).tolist() for label,arr in zip(['observed','float','int8_block32','int8_whole_row'],[y,*pred])}
    x=field(0,0).reshape(4,4,2560)
    norm=(x/np.sqrt((x*x).mean(-1,keepdims=True)+args.epsilon)).reshape(4,-1)*weight('blk.0.hc_attn_norm.weight')
    report['layer0_mixer_relative_l2']={}
    for qdown in [False,True]:
        low=weight('blk.0.hc_attn_down.weight',signed_activation(norm,32) if qdown else norm)/4
        low=low*sigmoid(low)
        for qup in [False,True]:
            mix=sigmoid(weight('blk.0.hc_attn_up.weight',signed_activation(low,32) if qup else low))
            observed=field(0,1)
            pred=(norm*mix).reshape(4,4,2560).mean(axis=1)
            report['layer0_mixer_relative_l2'][f'down_{int(qdown)}_up_{int(qup)}']=errs(pred,observed)
args.output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if 'relative' in k}))
