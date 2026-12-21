"""Aggregate completed native-text measurements against the immutable service reference."""
import argparse
import hashlib
import json
import re
import statistics
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("suite", type=Path)
parser.add_argument("baseline", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
labels = ["it-magazzino", "val-acqua", "val-python", "val-richiamo", "val-verbale"]
order = ["it-mele", *labels]

def read(path):
    return json.loads(path.read_bytes())

def aggregate(rows):
    return dict(median=statistics.median(r["visible"] for r in rows),
                minimum=min(r["visible"] for r in rows),
                pooled=sum(r["intervals"] for r in rows)/sum(r["visible_s"] for r in rows),
                median_ttft_s=statistics.median(r["ttft_s"] for r in rows),
                median_first_visible_s=statistics.median(r["first_visible_s"] for r in rows),
                median_decode=statistics.median(r["decode"] for r in rows),
                pooled_decode=sum(r["decode_intervals"] for r in rows)/sum(r["decode_intervals"]/r["decode"] for r in rows),
                measured=len(rows), fidelity_passes=sum(r["passes"] for r in rows))

def counters(line):
    return {k:int(v) for k,v in re.findall(r"(\w+)=(\d+)(?![.\d])(?:\s|$)", line)}

prior = {r["case"]:r for r in read(args.baseline/"misure.json")}
native = read(args.baseline/"confronto.json")["cases"]
log = (args.suite/"motore.log").read_text()
def lines(marker):
    return [s for s in log.splitlines() if s.startswith(marker)]
phases = {tag:lines("[flash-"+tag+"]") for tag in ("prefill","visible","turn")}
for value in phases.values():
    assert len(value) == len(order), [len(value), order]
rates = {"Vulkan":{}, "HIP":{}}
for pos, label in enumerate(order):
    case = args.suite/label
    req = (case/"request.json").read_bytes()
    assert req == (args.baseline/label/"request.json").read_bytes()
    m = read(case/"velocita.json")
    assert m["bytes_verified"] and m["engine_physical_read_bytes"] == 0
    q = read(case/"quality.json")
    start, visible, end = [counters(phases[t][pos]) for t in ("prefill","visible","turn")]
    diffs = {k:end[k]-start[k] for k in ("routes","host","copied","bytes")}
    text_diffs = {k:end[k]-visible[k] for k in diffs}
    assert diffs["routes"] > 0 and min(diffs.values()) >= 0
    rates["HIP"][label] = dict(visible=m["visible_native_tok_s"], intervals=m["intervals"],
        visible_s=m["visible_s"], ttft_s=m["ttft_s"], first_visible_s=m["first_visible_s"],
        prefill_s=float(re.search(r"seconds=([.\d]+)", phases["prefill"][pos]).group(1)),
        decode=m["engine_decode_all_intervals_s"], decode_intervals=read(case/"result.json")["usage"]["completion_tokens"]-1, end_s=m["elapsed_s"],
        native_p50_ms=m["native_p50_ms"], native_p95_ms=m["native_p95_ms"],
        passes=q["passed"], issues=q["issues"], time_to_correct_s=m["elapsed_s"] if q["passed"] else None,
        forward_hbm_percent=100*(1-diffs["host"]/diffs["routes"]), decode_counters=diffs, visible_boundary_counters=text_diffs,
        request_sha256=hashlib.sha256(req).hexdigest())
    v = prior[label]
    passes = bool(v["correct"])
    review = args.baseline/label/"revisione-fedelta.json"
    if review.exists():
        passes = passes and read(review)["fedelta_integrale_alla_fonte"]
    rates["Vulkan"][label] = dict(visible=v["visible_tok_s"],intervals=v["visible_intervals"],
        visible_s=v["visible_s"],ttft_s=v["ttft_s"],first_visible_s=v["first_visible_s"],decode=v["all_decode_tok_s"],
        decode_intervals=v["completion_tokens"]-1, passes=passes, reference_hbm_percent_cumulative=native[label]["hbm_decode_percent_cumulative"],
        logical_cold_bytes=native[label]["logical_cold_bytes"])
summary = {backend:aggregate([cases[k] for k in labels]) for backend,cases in rates.items()}
common=[label for label in labels if all(rates[b][label]["passes"] for b in rates)]
qualified={b:aggregate([cases[k] for k in common]) for b,cases in rates.items()} if common else {}
samples = [json.loads(v) for v in (args.suite/"risorse.jsonl").read_text().splitlines()]
run = read(args.suite/"run.json")
assert run["rc"] == 0 and run["healthy"] and not run["guard"]
resources = dict(min_available_bytes=min(x["avail"] for x in samples),
                 peak_vram_bytes=max(x["mem_info_vram_used"] for x in samples),
                 peak_gtt_bytes=max(x["mem_info_gtt_used"] for x in samples),
                 max_group_swap_bytes=max(x.get("process_group_swap_bytes",0) for x in samples),
                 swapouts=run["end"]["out"]-run["start"]["out"],
                 swapins=run["end"]["swap_in"]-run["start"]["swap_in"],
                 oom=run["end"]["oom"]-run["start"]["oom"])
assert resources["oom"]==resources["max_group_swap_bytes"]==resources["swapouts"]==0
result=dict(summary=summary, cases=rates, paired_qualified_labels=common, paired_qualified_summary=qualified, hip_resources=resources,
            exchanges=[counters(s) for s in lines("[flash-exchange]")],
            native_engine=[s for s in log.splitlines() if any(k in s for k in ("[flash-stage]","staged the host pool","conversation's routes","PEAK RSS"))],
            notes=["Warm-up excluded from summaries; cumulative counters include warm-up.",
                   "The Vulkan service comparison is historical. Each run uses backend-native kernels.",
                   "Staging and exchange counts are logical payloads and exclude direct reads.",
                   "Visible boundary is sampled at a verified MTP batch; accepted tokens can share a timestamp."])
args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(summary))

