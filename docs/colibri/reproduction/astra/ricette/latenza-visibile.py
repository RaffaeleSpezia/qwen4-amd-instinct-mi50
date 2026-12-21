"""Align native token byte boundaries with actual HTTP delivery and engine timestamps."""
import argparse
import bisect
import importlib.util
import itertools
import json
import math
from pathlib import Path
import statistics

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('serie')
args=parser.parse_args()
assert '/' not in args.serie and args.serie.startswith('mtp-')
folder=root.parent/'A'/args.serie
path=root.parent/'esperimenti/esperti-it/sintesi.py'
spec=importlib.util.spec_from_file_location('sintesi_colibri',path)
summary=importlib.util.module_from_spec(spec);spec.loader.exec_module(summary)
vocab,close=summary.byte_vocab()
with (folder/'tokens.tsv').open() as token_log:
    all_tokens=[(float(t),int(index),int(token)) for t,index,token in (line.split() for line in token_log if line.endswith('\n'))]
def spread(values):
    ordered=sorted(values)
    return dict(p50=statistics.median(ordered),p95=ordered[math.ceil(.95*len(ordered))-1],minimo=min(ordered),massimo=max(ordered))

rows=[]
for f in sorted(folder.glob('*/result.json')):
    d=f.parent
    if d.name=='it-mele':continue
    result=json.loads(f.read_text())
    if not result.get('done'):continue
    base=summary.turn(d)
    events=[json.loads(line[5:]) for line in (d/'stream.sse').read_bytes().splitlines() if line.startswith(b'data:') and line[5:].strip()!=b'[DONE]']
    arrival=[json.loads(line) for line in (d/'arrival.jsonl').read_text().splitlines()]
    chunks=[(time,c['delta']['content'].encode()) for time,e in zip(arrival,events,strict=True) for c in e.get('choices',[]) if c.get('delta',{}).get('content')]
    start=result['request_start_monotonic']
    turn=[(t-start,idx,token) for t,idx,token in all_tokens if start<=t<=start+result['elapsed_s']]
    end_reason=next(i for i,(_,_,tk) in enumerate(turn) if tk==close)
    visible=turn[end_reason+1:]
    pieces=[vocab[tk] for t,idx,tk in visible]
    assert b''.join(pieces)==b''.join(b for t,b in chunks)==(d/'answer.txt').read_bytes()
    end_chunk=list(itertools.accumulate(len(b) for t,b in chunks))
    delivered=[chunks[bisect.bisect_left(end_chunk,j)][0] for j in itertools.accumulate(map(len,pieces))]
    skip=bisect.bisect_right(delivered,chunks[0][0])
    clock=[chunks[0][0],*delivered[skip:]]
    client=[(b-a)*1000 for a,b in itertools.pairwise(clock)]
    assert len(client)==base['visible_intervals'] and math.isclose(sum(client),1000*base['visible_s'],abs_tol=.001)
    engine=[(b[0]-a[0])*1000 for a,b in itertools.pairwise(visible)]
    rows.append(dict(caso=d.name,token_s_visibili=base['visible_tok_s'],latenza_primo_token_s=base['ttft_s'],primo_testo_s=base['first_visible_s'],n=len(client),
        intervalli_http_ms=spread(client),intervalli_motore_ms=spread(engine),stesso_evento=sum(v==0 for v in client),
        prefill_s=None,nota_prefill='Il primo token include parsing, scheduling e prefill. Manca una misura separata del solo prefill in questa serie.'))
out=root/'catalogo'/('latenza-'+args.serie+'.json')
out.write_text(json.dumps(dict(serie=args.serie,casi=rows),indent=2,ensure_ascii=False)+'\n')
print([(r['caso'],round(r['intervalli_http_ms']['p50'],1),round(r['intervalli_http_ms']['p95'],1)) for r in rows])
