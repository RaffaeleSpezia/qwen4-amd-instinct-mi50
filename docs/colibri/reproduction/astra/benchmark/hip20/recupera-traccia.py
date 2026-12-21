"""Decode the ROCm 6.3.3 rocprofv3 flushed ring buffers and check the native CSV prefix."""
import argparse,csv,hashlib,json,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
d=args.folder;base=d/'trace';dst=d/'trace-recovered';dst.mkdir(exist_ok=True)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def records(path,stride,kind):
    layout=struct.Struct('<10Q' if stride==80 else '<12Q')
    with path.open('rb') as f:
        while h:=f.read(24):
            cap,rd,wr=struct.unpack('<QQQ',h)
            assert cap==4096*stride and rd==0 and 0<=wr<=cap and wr%stride==0
            data=f.read(cap); assert len(data)==cap
            for off in range(0,wr,stride):
                rec=layout.unpack_from(data,off)
                assert rec[0]==stride and rec[1]&0xffffffff==kind and rec[5]<=rec[6]
                yield rec
# Files on a normal exit include a complete native CSV. Here the server stopped the exporter
# after the inference had finished. Every complete exported row is an independent cross-check.
kern=next(base.rglob('*kernel_dispatch.dat'));mem=next(base.rglob('*memory_copy.dat'));native=next(base.rglob('*kernel_trace.csv'))
names={};count=0;checked=0;min_t=None;max_t=0;unknown=set()
with native.open(newline='') as f,(dst/'1_kernel_trace.csv').open('w',newline='') as out:
    parsed=iter(csv.reader(f));header=next(parsed);keys=['Dispatch_Id','Kernel_Id','Kernel_Name','Correlation_Id','Start_Timestamp','End_Timestamp'];di,ki,kn,ci,si,ei=[header.index(k) for k in keys]
    writer=csv.writer(out,lineterminator='\n');writer.writerow(['Dispatch_Id','Kernel_Id','Correlation_Id','Start_Timestamp','End_Timestamp'])
    for row in records(kern,184,11):
        corr,start,end,kid,dispatch=row[2],row[5],row[6],row[10],row[11]
        ref=next(parsed,None)
        if ref is not None:
            assert (dispatch,kid,corr,start,end)==tuple(int(ref[i]) for i in (di,ki,ci,si,ei)),(count,dispatch,ref[di])
            name=ref[kn]; assert names.setdefault(kid,name)==name;checked+=1
        elif kid not in names:unknown.add(kid)
        writer.writerow((dispatch,kid,corr,start,end));count+=1
        min_t=min(min_t or start,start);max_t=max(max_t,end)
    assert next(parsed,None) is None and not unknown and checked>0
(dst/'kernel-names.json').write_text(json.dumps(names,sort_keys=True,indent=2)+'\n')
directions=['UNKNOWN','HOST_TO_HOST','HOST_TO_DEVICE','DEVICE_TO_HOST','DEVICE_TO_DEVICE']
nc=0
with (dst/'1_memory_copy_trace.csv').open('w',newline='') as out:
    wr=csv.writer(out,lineterminator='\n');wr.writerow(['Direction','Correlation_Id','Start_Timestamp','End_Timestamp','Bytes'])
    for r in records(mem,80,10):
        op=r[1]>>32; assert 0<op<len(directions)
        wr.writerow(['MEMORY_COPY_'+directions[op],r[2],r[5],r[6],r[9]]);nc+=1
res=json.loads((d/'result.json').read_bytes());lo,hi=[round((res['request_start_monotonic']+res[x])*1e9) for x in ('first_text_s','last_output_delta_s')]
assert min_t<lo and max_t>=hi-1e9
report=dict(record_format='rocprofv3 ROCm 6.3.3 little-endian ring, 3 uint64 header values, capacity in bytes, used rows only',kernel_records=count,checked_native_csv_prefix=checked,kernel_names=len(names),copy_records=nc,kernel_first=min_t,kernel_last=max_t,first_visible_ns=lo,last_visible_ns=hi,original_sha256={p.name.split('-',1)[-1] if p.suffix=='.dat' else 'native_partial_kernel_trace.csv':digest(p) for p in (kern,mem,native)},normalized_sha256={p.name:digest(p) for p in dst.iterdir() if p.is_file()},note='Complete flushed kernel and copy records are exported with timestamps and correlations. Omitted private per-process and agent handles. The original binary buffers and incomplete native CSV are retained at the lab.')
(d/'trace-recovery.json').write_text(json.dumps(report,indent=2)+'\n');print(count,checked,nc)
