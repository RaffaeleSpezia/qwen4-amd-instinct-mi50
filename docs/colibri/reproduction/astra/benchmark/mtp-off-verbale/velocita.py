"""Measure visible, native intervals from an actual SSE response and the engine token log."""
import argparse,bisect,itertools,json,statistics
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('tokenizer',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
f=a.folder
r=json.loads((f/'result.json').read_bytes())
ev=[json.loads(l[5:]) for l in (f/'stream.sse').read_bytes().splitlines() if l.startswith(b'data:') and l[5:].strip()!=b'[DONE]']
times=[json.loads(l) for l in (f/'arrival.jsonl').read_text().splitlines()]
assert len(ev)==len(times)
chunks=[(t,c['delta']['content']) for t,e in zip(times,ev) for c in e.get('choices',[]) if c['delta'].get('content')]
tok=json.loads(a.tokenizer.read_bytes());assert tok['decoder']['type']=='ByteLevel'
code=list(range(33,127))+list(range(161,173))+list(range(174,256));glyph=code[:]
for x in range(256):
    if x not in code:glyph.append(256+len(glyph)-188);code.append(x)
reverse={chr(c):b for c,b in zip(glyph,code)}
vocab={i:bytes(reverse[c] for c in piece) for piece,i in tok['model']['vocab'].items() if all(c in reverse for c in piece)}
vocab.update({e['id']:e['content'].encode() for e in tok['added_tokens']})
rec=[(float(t),int(k),int(i)) for l in (f/'tokens.tsv').read_text().splitlines() for t,k,i in [l.split()]]
assert len(rec)==r['usage']['completion_tokens'] and [k for _,k,_ in rec]==list(range(1,len(rec)+1))
close=next(e['id'] for e in tok['added_tokens'] if e['content']=='</think>')
end=next(k for _,k,i in rec if i==close)
pieces=[vocab[i] for _,_,i in rec[end:]]
assert b''.join(pieces)==(f/'answer.txt').read_bytes()==''.join(text for _,text in chunks).encode()
n=len(pieces)-bisect.bisect_right(list(itertools.accumulate(map(len,pieces))),len(chunks[0][1].encode()))
duration=chunks[-1][0]-chunks[0][0]; assert n>0 and duration>0
lat=sorted((right[0]-left[0])*1000 for left,right in zip(rec[end:],rec[end+1:]))
out=dict(intervals=n,visible_s=duration,visible_native_tok_s=n/duration,visible_tokens=len(pieces),ttft_s=r['first_output_delta_s'],first_visible_s=r['first_text_s'],elapsed_s=r['elapsed_s'],bytes_verified=True,engine_physical_read_bytes=r['read_bytes'],native_p50_ms=statistics.median(lat),native_p95_ms=lat[max(0,(95*len(lat)+99)//100-1)],engine_decode_all_intervals_s=(len(rec)-1)/(rec[-1][0]-rec[0][0]))
a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
