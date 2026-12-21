"""Summarize the single decode in a two-forward rocprofv3 fixture, without double counting."""
import argparse, csv, gzip, json, re
from collections import Counter
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
d=args.folder
def source(name):
    files=list(d.rglob('*'+name+'.csv'))+list(d.glob(name+'.csv.gz')); assert len(files)==1
    f=files[0]
    with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as s:return list(csv.DictReader(s))
def bounds(x):return int(x['Start_Timestamp']),int(x['End_Timestamp'])
def span(events):
    length=0;last=0
    for a,b in sorted(events):
        if b>last:length+=b-max(last,a);last=b
    return length/1e6
lines=[json.loads(i) for i in (d/'timeline.jsonl').read_text().splitlines()]
lo,hi=(e['mono_ns'] for e in lines[-2:])
allk=sorted(source('kernel_trace'),key=bounds)
k=[e for e in allk if lo<=bounds(e)[0] and bounds(e)[1]<=hi]
begin,end=bounds(k[0])[0],bounds(k[-1])[1]
assert not any(a<lo<b or a<hi<b for a,b in map(bounds,allk))
assert k[0]['Kernel_Name'].startswith('cc_copy_k') and 'bd_gemv_f_k<1>' in k[-1]['Kernel_Name']
assert len([e for e in k if e['Kernel_Name'].startswith('bd_stage_k')])==48
groups=Counter()
for e in k:
    a,b=bounds(e);name=e['Kernel_Name'].partition('(')[0].removeprefix('void ')
    if 'moe_bd_' in name: name=re.sub('<.*','',name)
    groups[name]+=(b-a)/1e6
api=[x for x in source('hip_api_trace') if 'Synchronize' in x['Function'] and lo<=bounds(x)[0] and bounds(x)[1]<=hi]
copy=[x for x in source('memory_copy_trace') if bounds(x)[1]>begin and bounds(x)[0]<end]
wall=1000*float(re.search(r'seconds=([0-9.]+)',lines[-1]['line'])[1])
out=dict(fixture='15 prompt tokens, then one teacher-forced decode, MTP off',forward_wall_ms=wall,kernel_count=len(k),kernels_union_ms=span(map(bounds,k)),gpu_span_ms=(end-begin)/1e6,kernel_sum_ms=sum(groups.values()),per_kernel_ms=dict(groups.most_common()),runtime_sync_ms_including_overlap=span(map(bounds,api)),copy_api_events_overlapping_kernel_window=len(copy),profiler_timestamps='host monotonic timestamps of both completed forwards bracket all 48 staging kernels; includes all intervening dispatches',unprofiled_control_forward_ms=149.939)
(d/'profile.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if isinstance(v,(float,int))});print(groups.most_common(5))
