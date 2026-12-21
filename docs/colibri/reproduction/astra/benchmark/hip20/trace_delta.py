"""Lossless delta coding for the normalized five-integer kernel CSV; keep each gzip part standalone."""
import argparse,csv,gzip,hashlib,io,json
from pathlib import Path
COLUMNS=('Dispatch_Id','Kernel_Id','Correlation_Id','Start_Timestamp','End_Timestamp')
INDEX='kernel_trace.delta.json'
def encode(source,destination,rows_per_part=500000):
    entries=[];total=0
    with source.open('rb') as raw:
        header=raw.readline()
        assert tuple(header.decode().strip().split(','))==COLUMNS
        digest=hashlib.sha256(header)
        while True:
            name=f'kernel-delta-{len(entries):03}.gz'
            payload=io.BytesIO();prev_id=prev_corr=prev_t=0;count=0
            with gzip.GzipFile(fileobj=payload,mode='wb',compresslevel=5,mtime=0) as encoded:
                for _ in range(rows_per_part):
                    line=raw.readline()
                    if not line:break
                    di,k,ci,start,end=map(int,line.split(b','))
                    digest.update(line)
                    encoded.write(f'{di-prev_id},{k},{ci-prev_corr},{start-prev_t},{end-start}\n'.encode())
                    prev_id,prev_corr,prev_t=di,ci,start;count+=1
            if count:
                (destination/name).write_bytes(payload.getvalue());entries.append({'file':name,'rows':count});total+=count
            if count<rows_per_part:break
    (destination/INDEX).write_text(json.dumps(dict(columns=COLUMNS,parts=entries,rows=total,normalized_csv_sha256=digest.hexdigest(),format='per-part signed deltas for dispatch, correlation and start; absolute kernel id; duration'),indent=2)+'\n')
def rows(folder):
    spec=json.loads((folder/INDEX).read_bytes());total=0
    for part in spec['parts']:
        di=ci=t=n=0
        with gzip.open(folder/part['file'],'rt') as f:
            for line in f:
                a,k,b,c,delta=map(int,line.split(','))
                di+=a;ci+=b;t+=c;n+=1
                yield di,k,ci,t,t+delta
        assert n==part['rows'];total+=n
    assert total==spec['rows']
def reconstruct(folder,output=None):
    spec=json.loads((folder/INDEX).read_bytes());digest=hashlib.sha256()
    def emit(b):
        digest.update(b)
        if output is not None:output.write(b)
    emit((','.join(COLUMNS)+'\n').encode())
    for row in rows(folder):emit((','.join(map(str,row))+'\n').encode())
    assert digest.hexdigest()==spec['normalized_csv_sha256']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('csv',type=Path);args=p.parse_args()
    with args.csv.open('xb') as f:reconstruct(args.folder,f)
