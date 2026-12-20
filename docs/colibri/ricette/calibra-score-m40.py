"""Estimate deployment score bands on three independent calibration requests."""
import csv
import hashlib
import statistics
import json
from pathlib import Path
import sys
import numpy as np
import torch

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'ricette/replay_m40'))
from punteggi import build,network
from tracce import cases,records,events,frames,sha
from replay import BINS,HORIZON,training_bins,band,CPU,NET

label='mtp-pool-diretto-q8-q51-intero-gu-probabilita-ordine-down-stabile-calibra-m40'
folder=root.parent/'A'/label
pilot=root/('VULKAN-MODELLO-'+label.removeprefix('mtp-pool-diretto-').upper())
run=json.loads((pilot/'esperimento.json').read_bytes())
assert run['config_viva_verificata'] and run['servizi_finali'] and 'arresto_protezione' not in run
dest=Path(sys.argv[1]); dest.mkdir(parents=True,exist_ok=True)
assert dest.resolve().is_relative_to('/dev/shm')
torch.set_num_threads(1)
net,source=network()
with torch.inference_mode():
    check=build(net,folder,dest)
saved=events(folder)
suite=cases(folder)
names=['corpus-biblioteca','corpus-dati','corpus-fermata']
assert suite==['it-mele',*names]
catalog=json.loads((root/'qualita/corpus.json').read_bytes())
excluded={row['request']['messages'][0]['content'] for row in catalog.values()}
evaluation = root/'evidenze/mtp-m40-shadow-residenza'
excluded.update(json.loads((evaluation/name/'request.json').read_bytes())['messages'][0]['content']
                for name in cases(evaluation))
measurements = {r['case']:r for r in json.loads((folder/'misure.json').read_bytes())}
with (folder/'m40.csv').open() as stream:
    samples = list(csv.DictReader(stream))
prefill = {}
for line in (folder/'prefill.tsv').read_text().splitlines():
    epoch, event, stamp = line.split()
    prefill[int(epoch), event] = int(stamp)
training=[];summaries={}
for sample in (pilot/'risorse.jsonl').read_text().splitlines():
    status = json.loads(sample)
    assert status['servizi'] and status['swap_banco'] == 0
assert all(run['iniziale'][key] == run['finale'][key] for key in ('pswpout','oom_kill'))
for i,name in enumerate(names,2):
    request=json.loads((folder/name/'request.json').read_bytes())
    prompt=request['messages'][0]['content'];assert prompt not in excluded
    n,rows,anchors=records(folder,i)
    assert n>0 and n<len(rows)
    ff=frames(folder,i,n);ss=np.load(dest/f'{label}-{i}.npy',mmap_mode='r')
    plans=[(saved[i,pos],pos,ss[ii]) for ii,pos in enumerate(sorted(anchors)) if (i,pos) in saved]
    eligible=sum(pos+HORIZON<=len(rows)-n for _,pos,_ in plans)
    data=training_bins(dict(frames=ff,plans=plans,native=len(rows)-n))
    if eligible:
        training.append(data)
    result = json.loads((folder/name/'result.json').read_bytes())
    measure = measurements[name]
    assert result['done'] and measure['native_bytes_verified'] and measure['finish'] == 'stop'
    assert not {'stop','max_tokens','max_completion_tokens'} & request.keys() and request['context_compaction']=='off'
    io = json.loads((folder/name/'contatori-io.json').read_bytes())
    assert io['engine_read_delta']==0 and not any(io['device_read_deltas'].values())
    start = result['request_start_monotonic']
    hot = [row for row in samples if start <= int(row['monotonic_ns'])*1e-9 <= start+result['elapsed_s']]
    reads = [int(row['worker_read_bytes']) for row in hot]
    assert len(hot)>1 and min(reads)>=0 and max(reads)==min(reads)
    assert all(int(row['worker_private_swap_kib'])==0 for row in hot)
    assert prefill[i,'end']>=prefill[i,'begin']
    summaries[name]=dict(token_prompt=n,confermati=len(rows)-n,piani_adottati=len(plans),finestre_complete=eligible,
                           sha256_prompt=hashlib.sha256(prompt.encode()).hexdigest(),sha256_cattura=sha(folder/f'turn-{i:03}.bin'),
                           input_sha256=sha(folder/name/'request.json'), risposta_sha256=sha(folder/name/'answer.txt'),
                           stream_sha256=sha(folder/name/'stream.sse'), misura=measure,
                           prefill_s=(prefill[i,'end']-prefill[i,'begin'])*1e-9, campioni_worker=len(hot),
                           worker_letture_fisiche_delta=max(reads)-min(reads), worker_massimo_MiB=max(int(row['memory_MiB']) for row in hot),
                           etichette_per_bin=dict(osservazioni=data[0].tolist(),somma_domande_future=data[1].tolist()))
assert len(training)>=2, 'Richiesti almeno due prompt distinti con orizzonte completo'
raw=(folder/'events.tsv').read_text().splitlines()
counts={kind:sum(line.split()[3]==kind for line in raw) for kind in ('A','Q','P','F')}
assert counts['A']>0 and sum(counts.values())==len(raw)==counts['A']
bands={}
for m,key in [(CPU,'cpu'),(NET,'rete')]:
    lower,upper=band(training,m)
    assert (upper>=lower).all() and np.isfinite(lower).all() and np.isfinite(upper).all()
    bands[key]=dict(lower=lower.tolist(),upper=upper.tolist(),bin_utilizzabili=int((upper<1e6).sum()))
rates=[summaries[name]['misura'] for name in names]
summary=dict(mediana=statistics.median(v['visible_tok_s'] for v in rates),
             minimo=min(v['visible_tok_s'] for v in rates),aggregata=sum(v['visible_intervals'] for v in rates)/sum(v['visible_s'] for v in rates))
manifest=json.loads((folder/'manifest-lab.json').read_bytes())
health=json.loads((folder/'health-iniziale.json').read_bytes())
assert health['context_tokens']==health['max_tokens']==262144 and all(run[k] for k in ('pool_intero_verificato','testa_mtp_verificata','politica_mtp_verificata','inventario_completo','nessun_fallback_staging'))
out=dict(configurazione=dict(binario=run['binario'],revisione=manifest['revision'],mappa=run['mappa'],kernel_gu=run['shader_gu'],kernel_down=run['shader'],
                             contesto=health['context_tokens'],kv=manifest['engine_env']['Q38_KV'],kv_in_ram=manifest['engine_env']['COLI_Q38_VK_HOST_KV'],fine=run['fine']),
         velocita_visibile_calibrazione_sola=summary, id='M40-CALIBRAZIONE-INDIPENDENTE',casi=summaries,score=check,forward_sha256=source,
         eventi=counts,orizzonte_token=HORIZON,bins=BINS.tolist(),bande=bands,worker_M40_verifica=json.loads((folder/'ready.json').read_bytes()),
         SHA256_fonti={f:sha(folder/f) for f in ('forecasts.jsonl','access.bin','events.tsv','tokens.tsv','scelti.usage','manifest-lab.json','misure.json','m40.csv','prefill.tsv')})
assert all(q['bin_utilizzabili']>0 for q in bands.values())
outpath=root/'catalogo/m40-calibrazione-indipendente.json'
outpath.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print({c:a['finestre_complete'] for c,a in summaries.items()},counts,{k:v['bin_utilizzabili'] for k,v in bands.items()})
