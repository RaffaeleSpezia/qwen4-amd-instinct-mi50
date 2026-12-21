"""Verify native KV dimensions, DRAM-backed allocation bytes and driver accounting."""
import argparse
import json
import re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("run",type=Path)
p.add_argument("page_size",type=int)
a=p.parse_args()
raw=(a.run/"motore.log").read_text()
alloc=[tuple(map(int,m)) for m in re.findall(r"^\[flash-kv-gtt\] payload=(\d+) allocation=(\d+)$",raw,re.M)]
models=re.findall(r"mapped host KV/index: (\d+) layers, 262144 positions, KV FP16, (\d+) bytes",raw)
assert len(models)==1,models
layers,payload=map(int,models[0])
assert len(alloc)==4*layers and sum(x for x,_ in alloc)==payload
assert all(y==(x+a.page_size-1)//a.page_size*a.page_size for x,y in alloc)
assert "[flash-kv-numa]" not in raw
entries=re.findall(r"immutable GTT published \d+ blocks (\d+) bytes",raw)
assert len(entries)==1
pool=int(entries[0])
samples=[json.loads(line) for line in (a.run/"risorse.jsonl").read_text().splitlines()]
baseline=json.loads((a.run/"run.json").read_bytes())["start"]["mem_info_gtt_used"]
allocated=sum(y for _,y in alloc); expected=baseline+pool+allocated
# Isolated device, baseline includes small driver allocations. BO accounting is page-aligned.
peak=max(s["mem_info_gtt_used"] for s in samples)
assert expected-2**20<=peak<=expected+128*2**20,(peak,expected)
mapped=dict(verified=True,layers=layers,allocations=len(alloc),payload_bytes=payload,kv_bo_bytes=allocated,
    initial_driver_gtt=baseline,expert_pool_bytes=pool,driver_peak_gtt=peak,driver_peak_minus_expected=peak-expected,
    minimum_immediately_free_KiB_by_node={n:min(s["node_free_kb"][n] for s in samples) for n in samples[0]["node_free_kb"]})
(a.run/"kv-gtt.json").write_text(json.dumps(mapped,indent=2)+"\n")
print(json.dumps(mapped))

