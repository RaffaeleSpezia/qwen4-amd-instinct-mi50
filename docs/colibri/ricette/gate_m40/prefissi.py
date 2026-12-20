"""Compare exact committed trunk routes only for identical input histories."""
from pathlib import Path
import json
import struct
import sys
import numpy as np
from cartelle import root, label_for

def tokens(folder):
    result=[]
    for line in (folder/'tokens.tsv').read_text().splitlines():
        _,i,v=line.split();i=int(i)
        if i==1:result.append([])
        assert i==len(result[-1])+1
        result[-1].append(int(v))
    return result

def rows(path):
    with path.open('rb') as f:
        magic,turn,n=struct.unpack('<3I',f.read(12))
        assert magic==0x504d3430
        data=[]
        while h:=f.read(16):
            p,kind,ts=struct.unpack('<IIQ',h)
            assert p==len(data) and kind in (0,1,2)
            ids=np.frombuffer(f.read(960),'<u2').reshape(48,10)&511
            data.append(ids)
            side={0:0,1:20480+3072,2:3072}[kind]
            assert len(f.read(side))==side
    return n,np.stack(data)

def match(a,b):
    same=(a==b).all(axis=2)
    sets=(np.sort(a,axis=2)==np.sort(b,axis=2)).all(axis=2)
    diff=np.argwhere(~same)
    return dict(posizioni=len(a),gruppi=same.size,rank_identico=int(same.sum()),insieme_identico=int(sets.sum()),
                prima_differenza_riga_layer=diff[0].tolist() if diff.size else None)

def analyze(mode):
    base=root.parent/'A'/label_for('off'); test=root.parent/'A'/label_for(mode)
    names=json.loads((base/'serie.json').read_bytes())['cases']
    assert json.loads((test/'serie.json').read_bytes())['cases']==names
    pairs=list(zip(tokens(base),tokens(test),strict=True))
    assert len(pairs)==len(names)
    report={}
    for i,(name,(ta,tb)) in enumerate(zip(names,pairs,strict=True),start=1):
        assert (base/name/'request.json').read_bytes()==(test/name/'request.json').read_bytes()
        same=next((j for j,(x,y) in enumerate(zip(ta,tb)) if x!=y),min(len(ta),len(tb)))
        n,a=rows(base/f'turn-{i:03}.bin')
        m,b=rows(test/f'turn-{i:03}.bin')
        assert m==n
        end=min(same,len(a)-n,len(b)-n)
        assert abs(len(ta)-(len(a)-n))<=1 and abs(len(tb)-(len(b)-n))<=1
        report[name]=dict(prefisso_nativo=same,token_controllo=len(ta),token_braccio=len(tb),
                          testi_visibili_uguali=(base/name/'answer.txt').read_bytes()==(test/name/'answer.txt').read_bytes(),
                          prefill=match(a[:n],b[:n]),decode=match(a[n:n+end],b[n:n+end]))
    out=root/'catalogo'/('m40-gate-prefissi-'+mode+'.json')
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(mode, [(k,v['prefisso_nativo'],v['decode']['gruppi']-v['decode']['insieme_identico']) for k,v in report.items()])
if __name__=='__main__':analyze(sys.argv[1])
