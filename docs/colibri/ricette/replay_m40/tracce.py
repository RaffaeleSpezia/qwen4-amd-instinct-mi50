"""Decode the stored observations; keep scheduled forecasts distinct from GPU demand."""
import hashlib
import json
from pathlib import Path
import struct
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
L,E,K=48,512,10
N=L*E
OFF=np.arange(L,dtype=np.int32)[:,None]*E
SIZES=np.repeat([3993600 if l==2 else 3584000 if l in (4,30,46,47) else 3072000 for l in range(L)],E)

def load(path):return json.loads(path.read_bytes())
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cases(path):return load(path/'serie.json')['cases']

def records(path,turn):
    data=(path/f'turn-{turn:03}.bin').read_bytes()
    magic,tr,n=struct.unpack_from('<3I',data);assert magic==0x504d3430 and tr==turn
    at=12;rows=[];anchors={}
    while at<len(data):
        pos,has,stamp=struct.unpack_from('<IIQ',data,at);at+=16
        assert pos==len(rows) and has in (0,1)
        ids=np.frombuffer(data,'<u2',L*K,at).reshape(L,K);at+=2*L*K
        rows.append((ids&511).astype(np.int32))
        if has:
            hidden=np.frombuffer(data,'<f4',5120,at).copy();at+=20480
            mask=np.unpackbits(np.frombuffer(data,'u1',3072,at),bitorder='little').astype(bool);at+=3072
            assert np.isfinite(hidden).all()
            anchors[pos+1-n]=(stamp,hidden,~mask)
    assert at==len(data) and 0 in anchors
    return n,np.stack(rows),anchors

def events(path):
    plans={}
    for line in (path/'events.tsv').read_text().splitlines():
        stamp,tr,committed,kind,pos,count,_=line.split()
        assert kind=='A' and int(pos)<=int(committed)
        plans[int(tr),int(pos)]=int(stamp)
    return plans

def frames(path,turn,nprompt):
    out=[]
    with (path/'access.bin').open('rb') as f:
        while header:=f.read(24):
            tr,base,l,n,ts=struct.unpack('<4IQ',header)
            raw=f.read(20*n)
            if tr!=turn or base<nprompt:continue
            val=np.frombuffer(raw,'<u2')
            assert len(val)==n*K and (val<1024).all()
            if l==0:
                out.append(dict(pos=base-nprompt,stamp=ts,n=n,parts=[],observed_misses=0))
            a=out[-1]
            assert l==len(a['parts']) and (a['stamp'],a['pos'],a['n'])==(ts,base-nprompt,n)
            a['parts'].append((val&511).astype(np.int32)+l*E)
            a['observed_misses']+=int((val>=512).sum())
    for i,fr in enumerate(out):
        assert len(fr['parts'])==L and (not i or (out[i-1]['pos']<=fr['pos'] and out[i-1]['stamp']<fr['stamp']))
        raw=np.concatenate(fr.pop('parts'))
        ids,first,counts=np.unique(raw,return_index=True,return_counts=True)
        order=np.argsort(first)
        fr.update(ids=ids[order],counts=counts[order])
    return out
