"""Measure complete warm responses, exact route locations, and both sides of each transfer."""
import bisect
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import struct
import subprocess as sp
import sys
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'ricette/replay_m40'))
from tracce import SIZES, sha, load

def spread(vals):
    return {'mediana':statistics.median(vals),'minimo':min(vals),'massimo':max(vals)}

def summarize(rows):
    rate=spread([r['misura']['visible_tok_s'] for r in rows])
    return dict(**rate,aggregata=sum(r['misura']['visible_intervals'] for r in rows)/sum(r['misura']['visible_s'] for r in rows),
                sopra_15=sum(r['misura']['visible_tok_s']>=15 for r in rows))

def locations(raw, measurements, names):
    # Decode demand includes rejected MTP rows as well as accepted rows. Skip prefill.
    frames=defaultdict(list)
    with (raw/'access.bin').open('rb') as f:
        last=None
        while h:=f.read(24):
            tr,base,l,n,ts=struct.unpack('<4IQ',h)
            ids=np.frombuffer(f.read(20*n),'<u2')
            if base<measurements[names[tr-1]]['prompt_tokens']: continue
            assert np.all(ids<1024)
            if l==0:
                assert last is None or last['layers']==48
                last={'ts':ts,'layers':0,'hit':set(),'miss':set(),'requests':0,'miss_requests':0}
                frames[tr].append(last)
            assert last['ts']==ts and l==last['layers']
            last['layers']+=1
            last['requests']+=len(ids);last['miss_requests']+=int((ids>=512).sum())
            last['hit'].update((l*512+ids[ids<512].astype('i')).tolist())
            last['miss'].update((l*512+(ids[ids>=512].astype('i')&511)).tolist())
    assert last is not None and last['layers']==48
    return frames

def movements(raw,tr,frames):
    path=raw/'events.tsv'
    lines=path.read_text().splitlines() if path.exists() else []
    events=[line.split() for line in lines if int(line.split()[1])==tr]
    timestamps=[r['ts'] for r in frames]
    ready=defaultdict(list);eviction=defaultdict(list);count=Counter();history=[];completed_bytes=0
    for t,_,pos,k,i,j,size in events:
        t,i,j,size=map(int,(t,i,j,size))
        count[k]+=1
        if k=='P':
            ready[i].append(t);completed_bytes+=size
        if k=='E':
            eviction[i].append(t)
        if k=='Q':
            history.append((t,i,j))
    fresh=Counter();used=wasted=0;latencies=[]
    for t,c,v in history:
        frame=bisect.bisect_right(timestamps,t)
        ix=bisect.bisect_left(ready[c],t)
        if ix==len(ready[c]):continue
        pub=ready[c][ix];latencies.append((pub-t)/1e6)
        ex=bisect.bisect_left(eviction[c],pub)
        end=eviction[c][ex] if ex<len(eviction[c]) else float('inf')
        demand=next((x for x in frames[frame:] if c in x['hit'] or c in x['miss']),None)
        if demand and pub<=demand['ts']<end and c in demand['hit']:used+=1
        else:wasted+=int(SIZES[c])
        for h in (1,4,8,16,32):
            if frame+h<=len(frames):
                fresh[f'osservabili_{h}']+=1
                fresh[f'ri_miss_{h}']+=int(any(v in f['miss'] for f in frames[frame:frame+h]))
    return dict(eventi=dict(count),byte_pubblicati=completed_bytes,copie_pronte_al_primo_uso=used,
                byte_logici_non_pronti_al_primo_uso_o_non_usati_nel_turno=wasted,
                osservazioni_vittime=dict(fresh),coda_a_pubblicazione_ms=spread(latencies) if latencies else None)

def analyze(mode):
    label='mtp-pool-diretto-q8-q51-intero-gu-probabilita-ordine-down-stabile-gate-'+mode
    raw=root.parent/'A'/label
    pilot=root/('VULKAN-MODELLO-'+label.removeprefix('mtp-pool-diretto-').upper())
    run=load(pilot/'esperimento.json');names=load(raw/'serie.json')['cases']
    assert run['servizi_finali'] and 'arresto_protezione' not in run
    assert all(run[k] for k in ('config_viva_verificata','pool_intero_verificato','testa_mtp_verificata','politica_mtp_verificata','promozioni_ordinarie_attive'))
    assert run['iniziale']['pswpout']==run['finale']['pswpout'] and run['iniziale']['oom_kill']==run['finale']['oom_kill']
    samples=[json.loads(line) for line in (pilot/'risorse.jsonl').read_text().splitlines()]
    assert all(x['servizi'] and x['swap_banco']==0 for x in samples)
    sp.run([sys.executable if sys.version_info[:2]==(3,12) else '/usr/bin/python3',root/'ricette/latenza-visibile.py',label],check=True)
    latency={x['caso']:x['intervalli_http_ms'] for x in load(root/'catalogo'/('latenza-'+label+'.json'))['casi']}
    health=load(raw/'health-iniziale.json');assert health['context_tokens']==health['max_tokens']==262144
    measures={x['case']:x for x in load(raw/'misure.json')}
    frames=locations(raw,measures,names)
    times={(int(i),k):int(t) for i,k,t in (s.split() for s in (raw/'prefill.tsv').read_text().splitlines())}
    tier=[line for line in (raw/'motore.log').read_text(errors='replace').splitlines() if 'tier qwen38 turn:' in line]
    assert len(tier)==len(names)
    plans = []
    paired = mode in ('cpu-gate','m40-gate')
    planfile=raw/('pairs.jsonl' if paired else 'forecasts.jsonl')
    if planfile.is_file():
        plans=[json.loads(line) for line in planfile.read_text().splitlines()]
    with (raw/'m40.csv').open() as stream:
        m40=list(csv.DictReader(stream))
    polls={int(t):dict(polls=int(c),coda_occupata=int(b),tempo_poll_ms=int(d)/1e6)
           for t,c,b,d in re.findall(r'\[M40 gate\] turn=(\d+) polls=(\d+) busy=(\d+) poll_ns=(\d+)',(raw/'motore.log').read_text(errors='replace'))}
    rows={};last_upload=last_stage=None
    for tr,name in enumerate(names,1):
        m=measures[name]
        assert m['native_bytes_verified'] and m['finish']=='stop'
        req=load(raw/name/'request.json')
        assert req['context_compaction']=='off' and not req.keys()&{'max_tokens','max_completion_tokens','stop'}
        io=load(raw/name/'contatori-io.json')
        assert io['engine_read_delta']==0 and not any(io['device_read_deltas'].values())
        fs=frames[tr];requests=sum(f['requests'] for f in fs);misses=sum(f['miss_requests'] for f in fs)
        assert requests and all(not f['hit']&f['miss'] for f in fs)
        counts=movements(raw,tr,fs)
        u=float(re.search(r'uploads \d+ \(([\d.]+) GiB',tier[tr-1])[1])
        s=float(re.search(r'host pool experts copied into the slots \(([\d.]+) GiB',tier[tr-1])[1])
        totals=dict(promozioni_GiB_arrotondati=u-last_upload,staging_GiB_arrotondati=s-last_stage) if last_upload is not None else {}
        last_upload=u;last_stage=s
        timing=load(raw/name/'result.json')
        start=timing['request_start_monotonic']
        hot=[row for row in m40 if start <= int(row['monotonic_ns'])*1e-9 <= start+timing['elapsed_s']]
        assert hot
        worker_reads=[int(row['worker_read_bytes']) for row in hot]
        if mode!='off':
            assert min(worker_reads)>=0 and max(worker_reads)==min(worker_reads)
            assert all(int(row['worker_private_swap_kib'])==0 for row in hot)
        pp=[row for row in plans if row['epoch' if paired else 'turn']==tr]
        ms=[row['compute_us']/1000 for row in pp]
        if paired:assert tr in polls
        plan_stats=dict(previsioni=len(pp),messaggi_inviati=sum(row['sent'] for row in pp),
                        tempo_worker_ms=spread(ms) if ms else None,gate_motore=polls.get(tr),
                        worker_delta_letture_fisiche_B=max(worker_reads)-min(worker_reads) if mode!='off' else None,
                        memoria_M40_MiB_massima=max(int(row['memory_MiB']) for row in hot))
        rows[name]=dict(piani=plan_stats,misura=m,richiesta_sha256=sha(raw/name/'request.json'),risposta_sha256=sha(raw/name/'answer.txt'),
                        stream_sha256=sha(raw/name/'stream.sse'),prefill_s=(times[tr,'end']-times[tr,'begin'])*1e-9,
                        durata_totale_s=load(raw/name/'result.json')['elapsed_s'],http_ms=latency.get(name),collocazione=dict(
                        attivazioni=requests,miss_attivazioni=misses,HBM_pct=100*(1-misses/requests),miss_distinti_frame=sum(len(f['miss']) for f in fs),
                        byte_logici_letti_da_esperti_RAM=sum(int(SIZES[list(f['miss'])].sum()) for f in fs if f['miss'])),trasferimenti=dict(**counts,**totals))
    names5=names[1:6];new=names[6:]
    out=dict(modo=mode,ora=run['fine'],binario=run['binario'],mappa=run['mappa'],kernel_down=run['shader'],kernel_gu=run['shader_gu'],
             contesto=health['context_tokens'],cinque=summarize([rows[n] for n in names5]),inediti=summarize([rows[n] for n in new]),casi=rows,
             campioni_servizi_ok=len(samples),nessun_nuovo_OOM_o_pageout=True,swap_banco_B=0,
             test_python=load(raw/'val-python/verifica-python.json'),fonti={f:sha(raw/f) for f in ('motore.log','access.bin','m40.csv','prefill.tsv','risorse.json','manifest-lab.json','misure.json')})
    path=root/'catalogo'/('m40-gate-misura-'+mode+'.json')
    path.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    print(mode,out['cinque'],out['inediti'])
if __name__=='__main__':analyze(sys.argv[1])
