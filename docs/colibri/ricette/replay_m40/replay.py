"""Frame-level, fixed-routing counterfactual. Future labels are used only by calibration and the separate ceiling."""
import argparse
from bisect import bisect_right
from collections import Counter,defaultdict
import numpy as np
from tracce import ROOT,L,E,K,N,SIZES,OFF,cases,events,frames,records,sha,load,json,Path

HORIZON=128
BINS=np.geomspace(.0001,.15,18)
HORIZONS=(1,4,8,16,32)
CPU,NET=0,1
SOURCES=('mtp-m40-shadow-r2','mtp-m40-shadow-residenza')
CLASS=np.searchsorted(np.unique(SIZES),SIZES)
COSTS=load(ROOT/'catalogo/replay-costo-miss.json')['misure']
miss_us=np.array([COSTS[k]['min_us_per_miss'] for k in ('q4-q51','q4-q8','q5-q8')])
copy_us=SIZES/(6.57*2**30)*1e6
delay_ns=round(load(ROOT.parent/'esperimenti/m40-residenza/tempi-storici.json')['fasi_tempi_ms']['coda_a_pubblicazione_ms']['p50']*1e6)
# Use the earlier run only for transfer latency, never a future frame's observed completion.
def read_suite(source,dest):
    path=ROOT/'evidenze'/source
    adopted=events(path)
    suite={}
    for turn,name in enumerate(cases(path),1):
        nprompt,rows,anchors=records(path,turn)
        fs=frames(path,turn,nprompt)
        data=np.load(dest/f'{source}-{turn}.npy',mmap_mode='r')
        assert len(data)==len(anchors) and len(data.shape)==3
        plans=[]
        for i,(pos,(stamp,_,mask)) in enumerate(sorted(anchors.items())):
            if (turn,pos) in adopted:
                ts=adopted[turn,pos]
                assert ts>=stamp
                plans.append((ts,pos,data[i]))
        assert all(j[0]>=i[0] and j[1]>i[1] for i,j in zip(plans,plans[1:]))
        suite[name]=dict(frames=fs,plans=plans,mask=anchors[0][2],rows=rows,nprompt=nprompt,
            native=len(rows)-nprompt,request_hash=sha(path/name/'request.json'))
    return suite

def training_bins(context):
    # Offline labels count frames touching an expert over the next 128 confirmed positions.
    counts=np.zeros((2,len(BINS)+1),dtype=np.int64)
    freq=np.zeros_like(counts,dtype=float)
    fs=context['frames']
    for ts,pos,scores in context['plans']:
        if pos+HORIZON>context['native']:continue
        y=np.zeros(N,np.int32)
        for f in fs:
            if f['pos']>=pos+HORIZON:break
            if f['stamp']>ts and f['pos']>=pos:y[f['ids']]+=1
        for model in (CPU,NET):
            b=np.searchsorted(BINS,scores[model])
            counts[model]+=np.bincount(b,minlength=len(BINS)+1)
            freq[model]+=np.bincount(b,weights=y,minlength=len(BINS)+1)
    return counts,freq

def band(train,model):
    # Candidate lower limit / victim upper limit across disjoint calibration prompts.
    # Suppress bins with fewer than 64 training expert-anchor observations per prompt.
    bounds=[]
    for c,f in train:
        values=np.divide(f[model],c[model],out=np.full(len(BINS)+1,np.nan),where=c[model]>=64)
        bounds.append(values)
    bounds=np.stack(bounds)
    return np.nan_to_num(bounds.min(0),nan=0.),np.nan_to_num(bounds.max(0),nan=1.e6)

def upper_bound(cxt):
    # Relaxed hindsight upper limit on hits for a cache frozen within 16-position blocks.
    # No migration costs or bandwidth limit. Separate from all causal arms.
    mask=cxt['mask'];groups=defaultdict(list)
    for f in cxt['frames']:groups[f['pos']//16].append(f)
    misses=0
    for fs in groups.values():
        hits=np.zeros(N,np.int32)
        for f in fs:hits[f['ids']]+=f['counts']
        for k in range(3):
            values=hits[CLASS==k];cap=np.count_nonzero(mask&(CLASS==k))
            misses+=int(np.partition(values,len(values)-cap)[:-cap].sum()) if cap else int(values.sum())
    return misses

def simulate(ctx,policy,train,prior,overhead,*,initial=None,delay=delay_ns,audit=None,comparison_cap=None):
    fs=ctx['frames'];plans=ctx['plans'];mask=ctx['mask'].copy() if initial is None else initial.copy()
    stable_modes=('cpu','simmetrica','simmetrica-protetta','volatile')
    byte_budget=0;last_plan_ns=None
    initial_bytes=int(SIZES[mask].sum());cap=np.bincount(CLASS[mask],minlength=3)
    assert initial_bytes<26*2**30 and cap.sum()<=7722
    freq=prior.copy()
    rows=ctx['rows'][:ctx['nprompt']]
    freq+=np.bincount((rows+OFF).ravel(),minlength=N)
    last=np.full(N,-10000,np.int32);protected=np.full(N,-1,np.int32)
    booked=np.zeros(N,bool);pending=[];active_preds={};evicted={};history=[]
    stats=Counter();stats['initial_bytes']=initial_bytes;stats['initial_slots']=int(cap.sum())
    volatile_slot=np.zeros(N,bool)
    for k in range(3):
        residents=np.flatnonzero(mask&(CLASS==k))
        volatile_slot[residents[np.argsort(freq[residents],kind='stable')[:len(residents)//64]]]=True
    volatile_cap=np.bincount(CLASS[volatile_slot],minlength=3)
    lease_until=np.full(N,-1,np.int32)
    tick=0;decay=256;plan_i=0;current=-1;expiry=-1;plan_budget=0
    picks=[];plan_scores=None;model=CPU if policy=='cpu' else NET
    lower,upper=band(train,model)
    prev_candidates=None;issued_plan=0
    def mark_used(ids,frame):
        for e in ids:
            if (item:=active_preds.get(e)) is not None:
                item['used']=True
                protected[e]=-1
            if (item:=evicted.get(e)) is not None and not mask[e] and item['remiss'] is None:
                item['remiss']=frame-item['frame']
    def publish(t):
        nonlocal pending
        left=[]
        for ready,c,v,item in pending:
            if ready>t:left.append((ready,c,v,item));continue
            mask[c]=True;booked[c]=booked[v]=False;evicted.pop(c,None)
            if item is not None:active_preds[c]=item
        pending=left
    def admit(c,v,t,j,pred):
        assert mask[v] and not mask[c] and not booked[c] and not booked[v] and CLASS[c]==CLASS[v]
        mask[v]=False;booked[c]=booked[v]=True
        active_preds.pop(v,None)
        volatile_slot[c],volatile_slot[v]=volatile_slot[v],False
        lease_until[v]=-1
        item=None
        if pred:
            item=dict(c=int(c),v=int(v),frame=j,used=False,remiss=None)
            history.append(item);evicted[v]=item
            if policy=='volatile':
                assert volatile_slot[c]
                lease_until[c]=pos+32
            if policy=='simmetrica-protetta':protected[c]=j+8
        pending.append((t+delay,c,v,item))
        stats['forecast_bytes' if pred else 'reactive_bytes']+=int(SIZES[c])
        stats['forecast_copies' if pred else 'reactive_copies']+=1
    for j,f in enumerate(fs):
        t=f['stamp'];pos=f['pos']
        publish(t)
        # No information from the frame starting at t is supplied to the forecast gate.
        while plan_i<len(plans) and plans[plan_i][0]<t:
            adopted,p,score=plans[plan_i];plan_i+=1
            if p>pos or pos-p>=32:continue
            stats['plans_arrived']+=1
            if policy=='off':continue
            if policy=='attuale':
                candidates=np.flatnonzero(~mask&~booked)
                idx=np.argsort(-score[NET,candidates],kind='stable')[:192]
                picks=candidates[idx].tolist()
            else:
                new_lo=lower[np.searchsorted(BINS,score[model])];new_hi=upper[np.searchsorted(BINS,score[model])]
                # Worst transfer cost at 6.57 GiB/s with zero overlap; matched
                # exposure count for both sides. No decision if intervals overlap.
                cand=np.flatnonzero(~mask&~booked)
                val=new_lo[cand]*miss_us[CLASS[cand]]-copy_us[cand]
                ix=np.argsort(-val,kind='stable')[:192];new_picks=cand[ix].tolist()
                eligible=tuple(new_picks[:16])
                if prev_candidates is not None and pos<expiry and len(set(eligible)^set(prev_candidates))<4:
                    stats['unchanged_plans']+=1
                    # Keep previous active plan, including its cursor and budget.
                    continue
                prev_candidates=eligible
                lo,hi,picks=new_lo,new_hi,new_picks
                # Reserve bandwidth for demand. Shrink speculative budget when the queue is busy.
                free=min(4,max(0,4-len(pending)))
                plan_budget=min(32,free*4)
                # Between consecutive accepted plans, spend up to 0.5% of the
                # conservative measured H2D rate, also constrained by queue room.
                elapsed=0.25 if last_plan_ns is None else (adopted-last_plan_ns)*1e-9
                byte_budget=min(plan_budget*int(SIZES.max()),int(.005*6.57*2**30*elapsed))
                last_plan_ns=adopted
                if policy=='volatile':
                    plan_budget=min(plan_budget,8)
            if policy=='attuale':plan_budget=32
            if comparison_cap is not None:
                # A matched ceiling for comparing rankings. Two same-size maximum
                # payloads per plan. Unused capacity stays unused.
                plan_budget=min(plan_budget,comparison_cap)
                ceiling=comparison_cap*int(SIZES.max())
                byte_budget=ceiling if policy=='attuale' else min(byte_budget,ceiling)
            current=p;expiry=p+32;issued_plan=0
            plan_scores=score
            stats['rank_updates']+=1
        score=freq*256+np.maximum(0,255-(tick-last))
        if policy!='off' and current>=0 and pos<expiry and plan_budget and picks and len(pending)>=4:stats['queue_busy_frames']+=1
        if policy!='off' and current>=0 and pos<expiry and plan_budget and picks and len(pending)<4:
            room=min(2,plan_budget,4-len(pending))
            order_by_class={};moves=[]
            for k in range(3):
                legal=mask&~booked&(CLASS==k)&(tick-last>16)&(protected<j)
                victims=np.flatnonzero(legal)
                if policy=='volatile':
                    victims=victims[volatile_slot[victims] & (lease_until[victims]<=pos)]
                priority=score[victims] if policy=='attuale' else hi[victims]
                order_by_class[k]=iter(victims[np.argsort(priority,kind='stable')])
            scan=0;victims={}
            while picks and len(moves)<room and scan<32:
                c=picks.pop(0);scan+=1
                if mask[c] or booked[c]:continue
                if (policy in stable_modes or comparison_cap is not None) and SIZES[c]+sum(SIZES[x[0]] for x in moves)>byte_budget:continue
                k=CLASS[c]
                if k not in victims:victims[k]=next(order_by_class[k],None)
                v=victims[k]
                if v is None:continue
                if policy=='attuale':
                    boosted=max(freq[c],int(plan_scores[NET,c]*1280+.5))
                    if boosted*256+max(0,255-(tick-last[c]))<=score[v]+512:continue
                    gain=0.
                else:
                    gain=(lo[c]-hi[v])*miss_us[k]-copy_us[c]
                    if gain<=.20*copy_us[c]:continue
                moves.append((c,v,gain));victims[k]=next(order_by_class[k],None)
            if policy=='attuale' or sum(m[2] for m in moves)>max(0.,overhead-issued_plan):
                for c,v,gain in moves:
                    admit(c,v,t,j,True);plan_budget-=1;issued_plan+=gain
                    if policy in stable_modes or comparison_cap is not None:byte_budget-=int(SIZES[c])
        ids=f['ids'];counts=f['counts'];miss=~mask[ids]
        mark_used(ids,j)
        stats['gross_misses']+=int(counts[miss].sum());stats['unique_misses']+=int(miss.sum())
        stats['host_weight_bytes']+=int(SIZES[ids[miss]].sum());stats['demand']+=int(counts.sum())
        tick+=f['n']
        if tick>=decay:freq//=2;decay=tick+256
        freq[ids]+=counts;last[ids]=tick
        rate=32
        if rate and miss.any():
            # Same-class LFRU demand admission. At each safe point the finished
            # frame is protected; exact allocator fragmentation is not modelled.
            rank=freq*256+np.maximum(0,255-(tick-last))
            legal=mask&~booked&(protected<j);legal[ids]=False
            order={}
            for k in range(3):
                vi=np.flatnonzero(legal&(CLASS==k));order[k]=iter(vi[np.argsort(rank[vi],kind='stable')])
            head={k:next(v,None) for k,v in order.items()}
            for c in ids[miss]:
                if booked[c]:continue
                k=CLASS[c];v=head[k]
                if v is None or rank[c]<=rank[v]+512:continue
                admit(c,v,t,j,False);head[k]=next(order[k],None);rate-=1
                if not rate:break
        assert np.array_equal(np.bincount(CLASS[mask],minlength=3)+np.bincount([CLASS[c] for _,c,_,_ in pending],minlength=3),cap)
        if audit is not None:
            # Hash the actual post-frame state and pending IDs, not the input trace.
            import hashlib
            pending_ids=np.array([(c,v) for _,c,v,_ in pending],dtype='<i4')
            audit.append(hashlib.sha256(np.packbits(mask).tobytes()+pending_ids.tobytes()).hexdigest())
        assert np.array_equal(np.bincount(CLASS[volatile_slot],minlength=3),volatile_cap)
        stats['peak_pending']=max(stats['peak_pending'],len(pending))
    publish(float('inf'))
    for item in history:
        if not item['used']:stats['unused_forecast_bytes']+=int(SIZES[item['c']])
        for h in HORIZONS:
            if item['frame']+h<len(fs):
                stats[f'victims_observable_{h}']+=1
                if item['remiss'] is not None and item['remiss']<=h:stats[f'victim_remiss_full_window_{h}']+=1
            if item['remiss'] is not None and item['remiss']<=h:stats[f'victim_remiss_{h}']+=1
    assert int(SIZES[mask].sum())==initial_bytes
    stats['committed_tokens']=ctx['native'];stats['observed_misses']=sum(f['observed_misses'] for f in fs)
    return dict(stats),mask

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scores',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
    checks=load(args.scores/'verifica-punteggi.json');cal,test=[read_suite(s,args.scores) for s in SOURCES]
    labels={k:training_bins(v) for k,v in cal.items() if k not in ('nuovo-archivio','nuovo-battello')}
    prior=np.zeros(N,np.int64)
    for l,e,v in np.loadtxt(ROOT/'evidenze'/SOURCES[1]/'scelti.usage',dtype=int):
        if 0<=l<L:prior[l*E+e]=v
    for layer in prior.reshape(L,E):layer[:]=np.where(layer,1+31*layer//max(1,layer.max()),0)
    report=dict(casi={},transizioni={},verifica_punteggi=checks,orizzonte_token=HORIZON,ritardo_copia_ns=delay_ns)
    def run(name,mode,initial=None,delay=delay_ns):
        keys=[k for k in labels if k!=name and k!='it-mele' and cal[k]['request_hash']!=test[name]['request_hash']]
        train=[labels[k] for k in keys]
        overhead=checks['serie'][SOURCES[0]]['tempo_mappe_cpu_offline_us_p50' if mode=='cpu' else 'worker_M40_storico_us_p50']
        stat,mask=simulate(test[name],mode,train,prior,overhead,initial=initial,delay=delay)
        stat['calibrazione']=keys;return stat,mask
    modes=('off','attuale','cpu','simmetrica','simmetrica-protetta','volatile')
    for name in list(test)[1:]:
        by=report['casi'][name]={mode:run(name,mode)[0] for mode in modes}
        for m in modes:
            by[m]['miss_netti_evitati']=by['off']['unique_misses']-by[m]['unique_misses']
        by['oracle_blocchi_16_miss']=upper_bound(test[name])
        for mode in modes:
            by[mode]['delta_miss_activations']=by['off']['gross_misses']-by[mode]['gross_misses']
        print(name,[(m,by[m]['miss_netti_evitati'],by[m].get('forecast_copies',0)) for m in modes],flush=True)
    for mode in modes:
        mask=None;series=[]
        for case in ('nuovo-archivio','nuovo-battello','nuovo-archivio'):
            stat,mask=run(case,mode,mask);series.append(stat)
        report['transizioni'][mode]=series
    # Sensitivity to the long observed publication delay, disjoint from tuning.
    p95=round(load(ROOT.parent/'esperimenti/m40-residenza/tempi-storici.json')['fasi_tempi_ms']['coda_a_pubblicazione_ms']['p95']*1e6)
    report['sensibilita_p95_ns']=p95
    report['sensibilita_p95']={name:{mode:run(name,mode,delay=p95)[0] for mode in ('off','attuale','cpu','simmetrica')} for name in list(test)[1:]}
    report['fonti']={s:{p:sha(ROOT/'evidenze'/s/p) for p in ['access.bin','serie.json','scelti.usage','events.tsv','forecasts.jsonl',*[f'turn-{i:03}.bin' for i in range(1,9)]]} for s in SOURCES}
    args.output.write_text(json.dumps(report,indent=2)+'\n')
