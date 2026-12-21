"""Export runnable counters from a complete ROCm 6.3.3 CSV without private per-process handles."""
import argparse,csv,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
d=args.folder;dst=d/'trace-recovered';dst.mkdir(exist_ok=True)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawfiles={k:next((d/'trace').rglob('*_'+k+'.csv')) for k in ('kernel_trace','memory_copy_trace')}
names={};sizes={};bounds={}
for k,native in rawfiles.items():
    kept=('Dispatch_Id','Kernel_Id','Correlation_Id','Start_Timestamp','End_Timestamp') if k=='kernel_trace' else ('Direction','Correlation_Id','Start_Timestamp','End_Timestamp')
    n=0;lo=None;hi=0
    with native.open(newline='') as f,(dst/('1_'+k+'.csv')).open('w',newline='') as out:
        rd=csv.reader(f);header=next(rd);idx=[header.index(c) for c in kept];wr=csv.writer(out,lineterminator='\n');wr.writerow(kept)
        if k=='kernel_trace':kn=header.index('Kernel_Name');ki=header.index('Kernel_Id')
        for row in rd:
            if k=='kernel_trace':assert names.setdefault(row[ki],row[kn])==row[kn]
            assert len(row)==len(header)
            vals=[row[i] for i in idx];wr.writerow(vals);n+=1
            s,e=map(int,vals[-2:]);assert s<=e;lo=min(lo or s,s);hi=max(hi,e)
    sizes[k]=n;bounds[k]=[lo,hi]
(dst/'kernel-names.json').write_text(json.dumps(names,sort_keys=True,indent=2)+'\n')
res=json.loads((d/'result.json').read_bytes());lo,hi=[round((res['request_start_monotonic']+res[x])*1e9) for x in ('first_text_s','last_output_delta_s')]
assert bounds['kernel_trace'][0]<lo and bounds['kernel_trace'][1]>=hi-1e9
report=dict(record_format='complete native CSV, all records and correlations; operator names moved to a dictionary',counts=sizes,bounds=bounds,names=len(names),original_sha256={k:digest(f) for k,f in rawfiles.items()},normalized_sha256={f.name:digest(f) for f in dst.iterdir() if f.is_file()})
(d/'trace-recovery.json').write_text(json.dumps(report,indent=2)+'\n');print(sizes)
