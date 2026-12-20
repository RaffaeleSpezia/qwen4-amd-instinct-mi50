"""Find measured lead time and transfers with no observed HBM use before eviction or turn end."""
import bisect
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys
import numpy as np
from cartelle import root,label_for
from misure import locations

def audit(mode):
    raw=root.parent/'A'/label_for(mode)
    names=json.loads((raw/'serie.json').read_bytes())['cases']
    ms={r['case']:r for r in json.loads((raw/'misure.json').read_bytes())}
    frames=locations(raw,ms,names); data={}
    for epoch,name in enumerate(names,1):
        lookup=defaultdict(list)
        for line in (raw/'events.tsv').read_text().splitlines():
            t,tr,pos,kind,c,v,size=line.split()
            if int(tr)==epoch:lookup[kind,int(c)].append((int(t),int(v),int(size)))
        stats=Counter(); useful=[]; copies=[]
        for (k,c),batch in list(lookup.items()):
            if k!='Q':continue
            pubs=lookup['P',c]
            for t,v,_ in batch:
                i=bisect.bisect_left(pubs,(t,))
                if i==len(pubs):stats['non_pubblicata_nel_turno']+=1; continue
                published,_,size=pubs[i]
                evicts=lookup['E',c]
                j=bisect.bisect_left(evicts,(published,))
                evicted=evicts[j][0] if j<len(evicts) else None
                hits=[f['ts'] for f in frames[epoch] if c in f['hit'] and f['ts']>=published and (evicted is None or f['ts']<evicted)]
                first=next((f for f in frames[epoch] if f['ts']>=t and (c in f['hit'] or c in f['miss'])),None)
                if first is None:state='nessuna_domanda_nel_turno'
                elif first['ts']<published:state='domanda_prima_pubblicazione'
                elif evicted is not None and evicted<=first['ts']:state='espulso_prima_domanda'
                elif c in first['hit']:state='pronto'
                else:state='domanda_host_dopo_pubblicazione'
                stats[state]+=1
                if hits:
                    useful.append((hits[0]-published)/1e6)
                else:
                    stats['byte_senza_uso_HBM_osservato']+=size
                copies.append(dict(candidato=c,vittima=v,byte=size,esito_primo_uso=state,
                                   coda_alla_pubblicazione_ms=(published-t)/1e6,usi_frame_durante_residenza=len(hits),
                                   anticipo_primo_uso_HBM_ms=(hits[0]-published)/1e6 if hits else None))
        data[name]=dict(contatori=dict(stats),copie=copies)
    summary={}
    for key,part in [('cinque',names[1:6]),('inediti',names[6:])]:
        total=Counter()
        for case in part:total.update(data[case]['contatori'])
        copies=[c for case in part for c in data[case]['copie']]
        lead=[c['anticipo_primo_uso_HBM_ms'] for c in copies if c['usi_frame_durante_residenza']>0]
        summary[key]=dict(contatori=dict(total),copie_pubblicate=len(copies),con_uso_osservato=len(lead),
                          anticipo_ms_p50_p95=np.percentile(lead,[50,95]).tolist() if lead else None,
                          coda_alla_pubblicazione_ms_p50_p95=np.percentile([c['coda_alla_pubblicazione_ms'] for c in copies],[50,95]).tolist() if copies else None)
    print(mode,summary['cinque'],summary['inediti'],flush=True)
    (root/'catalogo'/('m40-gate-anticipo-'+mode+'.json')).write_text(json.dumps(dict(braccio=mode,gruppi=summary,casi=data),indent=2)+'\n')

if __name__=='__main__':audit(sys.argv[1])
