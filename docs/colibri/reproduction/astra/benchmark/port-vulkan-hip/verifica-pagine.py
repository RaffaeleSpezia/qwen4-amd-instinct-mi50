"""Verify every expected KV and QSA-index mapping in the HIP host-NUMA recipe."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("run",type=Path)
p.add_argument("page_size",type=int)
a=p.parse_args()
text=(a.run/"motore.log").read_text()
node_bytes=Counter()
pages=Counter()
entries=re.findall(r"^\[flash-kv-numa\] node=(\d+) pages=(\d+) bytes=(\d+)$",text,re.M)
for node,num,size in entries:
    assert int(num)==(int(size)+a.page_size-1)//a.page_size
    node_bytes[node]+=int(size)
    pages[node]+=int(num)
mirror=re.findall(r"mapped host KV/index: (\d+) layers, 262144 positions, KV FP16, (\d+) bytes",text)
assert len(mirror)==1, mirror
layers,total=map(int,mirror[0])
assert len(entries)==4*layers and sum(node_bytes.values())==total
samples=[json.loads(line) for line in (a.run/"risorse.jsonl").read_text().splitlines()]
result={"verified":True,"registered_mappings":len(entries),"layers":layers,"bytes":total,
        "bytes_by_node":node_bytes,"pages_by_node":pages,"page_size":a.page_size,
        "minimum_immediately_free_KiB_by_node":{n:min(s["node_free_kb"][n] for s in samples) for n in samples[0]["node_free_kb"]}}
(a.run/"kv-pages.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result))

