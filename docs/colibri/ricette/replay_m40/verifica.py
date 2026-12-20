"""Audit causal prefix invariance, credit censoring, memory budget and the relaxed perfect-foresight ceiling."""
from pathlib import Path
import sys
import numpy as np
from replay import read_suite,training_bins,simulate,SOURCES,ROOT,L,E,N,json,load,sha

def summarize(rows,control):
    total=lambda key:sum(v.get(key,0) for v in rows)
    tokens=total('committed_tokens')
    moves=total('forecast_bytes')+total('reactive_bytes')
    return dict(token_confermati=tokens,domande=total('demand'),miss_distinti=total('unique_misses'),
        miss_netti_evitati=sum(v['unique_misses'] for v in control)-total('unique_misses'),
        miss_attivazioni=total('gross_misses'),copie_predittive=total('forecast_copies'),copie_ordinarie=total('reactive_copies'),
        MiB_predittivi_token=total('forecast_bytes')/(2**20*tokens),MiB_promozioni_totali_token=moves/(2**20*tokens),
        GiB_predittivi=total('forecast_bytes')/2**30,GiB_predittivi_non_usati=total('unused_forecast_bytes')/2**30,
        HBM_percento=100*(1-total('gross_misses')/total('demand')),frame_coda_piena=total('queue_busy_frames'),
        aggiornamenti_ranking=total('rank_updates'),vittime_nuovo_miss_entro_frame={
            h:[total(f'victim_remiss_full_window_{h}'),total(f'victims_observable_{h}')] for h in (1,4,8,16,32)})
def main(dest,out):
    r=load(dest/'riepilogo-validato.json');cal,test=[read_suite(s,dest) for s in SOURCES]
    prior=np.zeros(N,np.int64)
    for l,e,v in np.loadtxt(ROOT/'evidenze'/SOURCES[1]/'scelti.usage',dtype=int):
        if 0<=l<L:prior[l*E+e]=v
    for layer in prior.reshape(L,E):layer[:]=np.where(layer,1+31*layer//max(1,layer.max()),0)
    ctx=test['nuovo-archivio'];train=[training_bins(cal[k]) for k in list(cal)[1:6]]
    short=dict(ctx,frames=ctx['frames'][:24],plans=[a for a in ctx['plans'] if a[0]<ctx['frames'][23]['stamp']])
    checks={}
    modes=['off','attuale','cpu','simmetrica','simmetrica-protetta','volatile']
    for mode in modes:
        a=[];b=[];simulate(ctx,mode,train,prior,6000,audit=a);simulate(short,mode,train,prior,6000,audit=b)
        assert len(b)==24 and a[:24]==b
        checks[mode]=len(b)
    r['audit_prefisso_frame']=checks
    r['aggregati']={};r['p95_aggregati']={}
    for subset,names in [('cinque',list(test)[1:6]),('inediti',list(test)[6:])]:
        r['aggregati'][subset]={m:summarize([r['casi'][case][m] for case in names],[r['casi'][case]['off'] for case in names]) for m in modes}
        r['p95_aggregati'][subset]={m:summarize([r['sensibilita_p95'][case][m] for case in names],[r['sensibilita_p95'][case]['off'] for case in names]) for m in ('off','attuale','cpu','simmetrica')}
    bounds={}
    for case,series in r['casi'].items():
        ctx=test[case];seen=ctx['mask'].copy();distinct=0;must_miss=0
        for n,f in enumerate(ctx['frames'],1):
            ids=f['ids'];distinct+=int((~seen[ids]).sum());seen[ids]=True
            # Relax all admission/eviction constraints and allow 34 arbitrary preloads
            # before every frame. Each distinct initially cold ID requires one transfer.
            must_miss=max(must_miss,distinct-34*n)
        bounds[case]=dict(miss_iniziali_inevitabili_limite_inferiore=must_miss,
                          miss_evitabili_limite_superiore=series['off']['unique_misses']-must_miss)
    r['limite_chiaroveggente_rilassato']=bounds
    r['pari_tetto_due_copie']={}
    for case in list(test)[1:]:
        data={}
        ctx=test[case];keys=r['casi'][case]['off']['calibrazione']
        training=[training_bins(cal[k]) for k in keys]
        for mode in ('attuale','cpu','simmetrica'):
            a,_=simulate(ctx,mode,training,prior,0.,comparison_cap=2)
            a['miss_netti_evitati']=r['casi'][case]['off']['unique_misses']-a['unique_misses']
            assert a.get('forecast_copies',0)<=2*a.get('rank_updates',0)
            data[mode]=a
        r['pari_tetto_due_copie'][case]=data
    for case,series in r['casi'].items():
        for mode in modes:
            a=series[mode];assert case not in a['calibrazione'] and a['initial_bytes']==series['off']['initial_bytes'] and a['committed_tokens']==test[case]['native']
        assert series['off']['unique_misses']>=bounds[case]['miss_iniziali_inevitabili_limite_inferiore']
    r['scarto_baseline_punti_HBM']={case:100*(vs['off']['gross_misses']-vs['off']['observed_misses'])/vs['off']['demand'] for case,vs in r['casi'].items()}
    r['sorgenti_ricetta']={f.name:sha(f) for f in Path(__file__).parent.glob('*.py')}
    out.write_text(json.dumps(r,indent=2)+'\n')
    for s,ms in r['aggregati'].items():print(s,[(m,d['miss_netti_evitati'],d['copie_predittive'],round(d['MiB_promozioni_totali_token'],2)) for m,d in ms.items()])
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
