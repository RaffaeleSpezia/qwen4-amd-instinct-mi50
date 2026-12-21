import bisect
import json
import re
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
from functools import lru_cache
@lru_cache(maxsize=1)
def byte_vocab():
    path=root.parent/"laboratorio-colibri-2026-12-19/modelli/flash.colibri/tokenizer.json"
    tok=json.loads(path.read_bytes())
    assert tok["decoder"]["type"]=="ByteLevel"
    code=list(range(33,127))+list(range(161,173))+list(range(174,256))
    glyph=code[:]
    for b in range(256):
        if b not in code:
            glyph.append(256+len(glyph)-188)
            code.append(b)
    inverse={chr(c):b for c,b in zip(glyph,code)}
    vocab={index:bytes(inverse[c] for c in piece) for piece,index in tok["model"]["vocab"].items() if all(c in inverse for c in piece)}
    vocab.update({e["id"]:e["content"].encode() for e in tok["added_tokens"]})
    close=next(e["id"] for e in tok["added_tokens"] if e["content"]=="</think>")
    return vocab,close
def turn(directory):
    res=json.loads((directory/"result.json").read_text())
    events=[json.loads(line[5:]) for line in (directory/"stream.sse").read_bytes().splitlines() if line.startswith(b"data:") and line[5:].strip()!=b"[DONE]"]
    arrivals=[json.loads(line) for line in (directory/"arrival.jsonl").read_text().splitlines()]
    assert len(arrivals)==len(events)
    visible=[t for t,e in zip(arrivals,events) if any(c.get("delta",{}).get("content") for c in e.get("choices",[]))]
    t0=res["request_start_monotonic"]
    stamps=[]
    native=[]
    # A later turn may currently be writing a buffered chunk ending mid-record.
    records=(directory.parent/"tokens.tsv").read_text().split("\n")[:-1]
    for line in records:
        t,ix,tk=line.split()
        if t0<=float(t)<=t0+res["elapsed_s"]: 
            assert int(ix)==len(stamps)+1
            stamps.append(float(t)-t0)
            native.append(int(tk))
    assert len(stamps)==res["usage"]["completion_tokens"] and len(visible)>1
    n=bisect.bisect_right(stamps,visible[-1])-bisect.bisect_right(stamps,visible[0])
    clock_count=n
    vocab,close=byte_vocab()
    start=native.index(close)+1
    pieces=[vocab[i] for i in native[start:]]
    full=b"".join(pieces)
    assert full==(directory/"answer.txt").read_bytes(),"Le identità native non ricostruiscono il testo HTTP"
    chunks=[c["delta"]["content"].encode() for e in events for c in e.get("choices",[]) if c.get("delta",{}).get("content")]
    assert b"".join(chunks)==full
    ends=[];length=0
    for piece in pieces:
        length+=len(piece);ends.append(length)
    n=len(pieces)-bisect.bisect_right(ends,len(chunks[0]))
    assert n>0
    duration=visible[-1]-visible[0]
    return dict(case=res["case"],correct=res["passed"],finish=res["finish"],visible_intervals=n,visible_native_tokens=len(pieces),clock_estimate_intervals=clock_count,native_bytes_verified=True,visible_s=duration,visible_tok_s=n/duration,
                all_decode_tok_s=(len(stamps)-1)/(stamps[-1]-stamps[0]),ttft_s=res["first_output_delta_s"],first_visible_s=visible[0],
                prompt_tokens=res["usage"]["prompt_tokens"],completion_tokens=len(stamps))
if __name__=="__main__":
    folder=root/"A"/sys.argv[1]
    result=[turn(f.parent) for f in sorted(folder.glob("*/result.json")) if json.loads(f.read_text()).get("done")]
    (folder/"misure.json").write_text(json.dumps(result,indent=2)+"\n")
    for row in result:print(row["case"],round(row["visible_tok_s"],2),row["correct"],row["visible_intervals"])
