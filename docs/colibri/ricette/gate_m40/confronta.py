"""Credit end-to-end net avoided misses only on paired, identical ordered demands."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess as sp
import sys
import numpy as np
from cartelle import root, label_for


def demand_digests(folder):
    digest={};decode={}
    cases=json.loads((folder/'serie.json').read_bytes())['cases']
    prompt={x['case']:x['prompt_tokens'] for x in json.loads((folder/'misure.json').read_bytes())}
    with (folder/'access.bin').open('rb') as stream:
        while header:=stream.read(24):
            tr,base,layer,rows,t=struct.unpack('<4IQ',header)
            ids=np.frombuffer(stream.read(20*rows),'<u2')
            assert len(ids)==10*rows
            h=digest.setdefault(tr,hashlib.sha256())
            h.update(struct.pack('<3I',base,layer,rows))
            expert=ids&511
            h.update(expert.astype('<u2',copy=False).tobytes())
            if base>=prompt[cases[tr-1]]:
                selected=np.unique(expert)
                dh=decode.setdefault(tr,hashlib.sha256())
                dh.update(struct.pack('<4I',base,layer,rows,len(selected)))
                dh.update(selected.astype('<u2',copy=False).tobytes())
    return ({t:h.hexdigest() for t,h in digest.items()}, {t:h.hexdigest() for t,h in decode.items()})

def compare(mode):
    cat=root/'catalogo'
    baseline=json.loads((cat/'m40-gate-misura-off.json').read_bytes())
    test=json.loads((cat/f'm40-gate-misura-{mode}.json').read_bytes())
    base_folder=root.parent/'A'/label_for('off'); arm_folder=root.parent/'A'/label_for(mode)
    assert all(baseline[k]==test[k] for k in ('binario','mappa','kernel_down','kernel_gu','contesto'))
    sp.run([sys.executable,Path(__file__).with_name('prefissi.py'),mode],check=True)
    prefix=json.loads((cat/f'm40-gate-prefissi-{mode}.json').read_bytes())
    ref_demand,ref_decode=demand_digests(base_folder)
    test_demand,test_decode=demand_digests(arm_folder)
    names=json.loads((arm_folder/'serie.json').read_bytes())['cases']
    assert len(names)==len(ref_demand)==len(test_demand)
    cases={}
    for tr,name in enumerate(names,1):
        a,b=baseline['casi'][name],test['casi'][name]
        same=ref_decode[tr]==test_decode[tr]
        assert a['richiesta_sha256']==b['richiesta_sha256']
        net=a['collocazione']['miss_distinti_frame']-b['collocazione']['miss_distinti_frame'] if same else None
        cases[name]=dict(domanda_controllo=ref_demand[tr],domanda_braccio=test_demand[tr],rotte_ordinate_integrali_identiche=ref_demand[tr]==test_demand[tr],
                         insiemi_decode_controllo=ref_decode[tr],insiemi_decode_braccio=test_decode[tr],domanda_identica=same,
                         miss_distinti_netti_evitati=net,prefissi=prefix[name],testo_identico=a['risposta_sha256']==b['risposta_sha256'])
    out=dict(contro='off',braccio=mode,cinque={},inediti={},casi=cases)
    for group,part in [('cinque',names[1:6]),('inediti',names[6:])]:
        total=lambda f:sum(f(test['casi'][name]) for name in part)
        q=lambda v,k:v['trasferimenti']['eventi'].get(k,0)
        rows=[cases[name] for name in part]
        d=out[group]
        d['braccio_velocita']=test[group];d['controllo_velocita']=baseline[group]
        d['domande_identiche']=sum(r['domanda_identica'] for r in rows)
        d['testi_identici']=sum(r['testo_identico'] for r in rows)
        d['miss_distinti_netti_evitati']=sum(r['miss_distinti_netti_evitati'] for r in rows) if all(r['domanda_identica'] for r in rows) else None
        d['piani_calcolati']=total(lambda v:v['piani']['previsioni'])
        d['messaggi_ricevuti']=total(lambda v:q(v,'A'))
        d['accodate']=total(lambda v:q(v,'Q'))
        d['pubblicate']=total(lambda v:q(v,'P'))
        d['byte_pubblicati']=total(lambda v:v['trasferimenti']['byte_pubblicati'])
        d['pronte_al_primo_uso']=total(lambda v:v['trasferimenti']['copie_pronte_al_primo_uso'])
        d['vittime_nuovo_miss_entro_frame']={h:[total(lambda v:v['trasferimenti']['osservazioni_vittime'].get(f'ri_miss_{h}',0)),
                                               total(lambda v:v['trasferimenti']['osservazioni_vittime'].get(f'osservabili_{h}',0))] for h in (1,4,8,16,32)}
        for source,label in [(baseline,'controllo'),(test,'braccio')]:
            vs=[source['casi'][n] for n in part]
            tokens=sum(v['misura']['completion_tokens'] for v in vs)
            gib_promote=sum(v['trasferimenti']['promozioni_GiB_arrotondati'] for v in vs)
            gib_stage=sum(v['trasferimenti']['staging_GiB_arrotondati'] for v in vs)
            d['MiB_promozioni_per_token_'+label]=gib_promote*1024/tokens
            d['MiB_staging_per_token_'+label]=gib_stage*1024/tokens
            d['HBM_percento_'+label]=100*(1-sum(v['collocazione']['miss_attivazioni'] for v in vs)/sum(v['collocazione']['attivazioni'] for v in vs))
        print(group,mode,d['domande_identiche'],d['miss_distinti_netti_evitati'],d['pubblicate'],d['pronte_al_primo_uso'])
    (cat/f'm40-gate-confronto-{mode}.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':compare(sys.argv[1])
