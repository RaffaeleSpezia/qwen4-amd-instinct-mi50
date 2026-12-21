"""Measure GPU activity overlapping the caller's visible answer on the monotonic clock."""
import argparse, csv, gzip, json, re
from collections import Counter
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
d=args.folder
def source(name):
    if name=='kernel_trace' and (d/'kernel_trace.delta.json').is_file():
        from trace_delta import rows,COLUMNS
        for record in rows(d):yield dict(zip(COLUMNS,map(str,record)))
        return
    raw=list(d.glob('trace-recovered/*_'+name+'.csv')) or list(d.glob('trace/**/*_'+name+'.csv'))
    parts=sorted(d.glob(name+'.part*.csv.gz')) or sorted(d.glob(name+'.csv.gz'))
    files=raw or parts
    if not files:raise ValueError('missing trace: '+name)
    for f in files:
        with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as s:yield from csv.DictReader(s)
def union(events):
    ms=0;last=0
    for a,b in sorted(events):
        if b>last:ms+=b-max(a,last);last=b
    return ms/1e6
def bucket(name):
    if name.startswith('bd_stage_k'):return 'expert_staging'
    if 'qsa_score_gfx906' in name:return 'qsa_cooperative'
    if 'cc_qsa_score_k' in name:return 'qsa_key_scoring'
    if 'moe_bd_gu_k' in name:return 'expert_gate_up'
    if 'moe_bd_dn_k' in name:return 'expert_down'
    if 'bd_gemv_f_k' in name:return 'dense_float_gemv'
    return 'other'
r=json.loads((d/'result.json').read_bytes());v=json.loads((d/'velocita.json').read_bytes())
start=r['request_start_monotonic']
times=[round((start+r[z])*1e9) for z in ('first_text_s','last_output_delta_s')]
lo,hi=times
assert hi>lo and r['done'] and v['bytes_verified'] and v['intervals']>0
ints=[];copy=[];groups=Counter();num=Counter();dirs=Counter();names=Counter()
namefile=next((x for x in (d/'kernel-names.json',d/'trace-recovered/kernel-names.json') if x.is_file()),None)
names_by_id=json.loads(namefile.read_bytes()) if namefile else {}
within_before=False;within_after=False
for row in source('kernel_trace'):
    a=int(row['Start_Timestamp']);b=int(row['End_Timestamp'])
    within_before|=a<lo
    within_after|=b>=hi-1e9
    x=max(lo,a);y=min(hi,b)
    if x>=y:continue
    name=row.get('Kernel_Name') or names_by_id[row['Kernel_Id']];category=bucket(name)
    ints.append((x,y));groups[category]+=(y-x)/1e6;num[category]+=1;names[name.partition('(')[0]]+=(y-x)/1e6
lastcopy=0
for row in source('memory_copy_trace'):
    lastcopy=max(lastcopy,int(row['End_Timestamp']))
    a=max(lo,int(row['Start_Timestamp']));b=min(hi,int(row['End_Timestamp']))
    if a<b:copy.append((a,b));dirs[row['Direction']]+=(b-a)/1e6
assert within_before and within_after and num['expert_staging']>0
busy=union(ints);busycopy=union(copy);together=union(ints+copy)
coverage=('complete native export' if (d/'trace-recovery.json').is_file() and json.loads((d/'trace-recovery.json').read_bytes())['record_format'].startswith('complete native CSV') else 'unverified: exporter stopped before its final CSV, only flushed copy records available')
out=dict(window='first to last non-empty content event, observed caller monotonic seconds',window_s=(hi-lo)/1e9,intervals=v['intervals'],profiled_visible_tok_s=v['visible_native_tok_s'],kernel_union_ms=busy,explicit_copy_last_record_s_relative_to_visible_start=(lastcopy-lo)/1e9,explicit_copy_window_coverage=coverage,observed_explicit_copy_union_ms=busycopy,explicit_copy_ms_by_direction=dict(dirs),observed_kernel_and_copy_union_ms=together,observed_kernel_copy_overlap_ms=busy+busycopy-together,kernel_ms=dict(groups),kernel_count=dict(num),kernel_ms_per_visible_interval={k:t/v['intervals'] for k,t in groups.items()},stage_fraction_of_wall=groups['expert_staging']/((hi-lo)/1e6),top_12_kernels_ms=dict(names.most_common(12)),scope='Profiled response. Device activity overlapping visible SSE window; direct mapped-memory reads execute in kernels. Masked time at interval boundaries and instrumentation affect this diagnostic. Kernel groups include main and MTP where the operation is shared.')
(d/'profile-turn.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['window_s'],out['intervals'],out['kernel_ms_per_visible_interval'])
