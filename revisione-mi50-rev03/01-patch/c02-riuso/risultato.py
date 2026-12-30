"""Summarise the complete runs and the per-turn (not cumulative) upload counts."""
import json
import re
import statistics
from pathlib import Path

root = Path(__file__).resolve().parents[2]
labels = ["mtp-cache-it", "mtp-riciclo"]
results = {}
for label in labels:
    data = root/"A"/label
    rows = json.loads((data/"misure.json").read_text())
    rows = [r for r in rows if r["case"] != "it-mele"]
    assert len(rows)==5 and all(r["correct"] and r["native_bytes_verified"] and r["finish"]=="stop" for r in rows)
    logs = (data/"motore.log").read_text()
    tier = [s for s in logs.splitlines() if s.startswith("[VK] tier qwen38 turn:")]
    assert len(tier) == 6
    def counter(line,pattern):
        return int(re.search(pattern,line)[1])
    def delta(pattern):
        return counter(tier[1],pattern)-counter(tier[0],pattern)
    mtp = re.search(r"MTP\] turn 2: .*?\((\d+) forwards per (\d+) tokens\) \| acceptance ([\d.]+)%",logs)
    assert mtp
    results[label] = dict(visible={r["case"]:r["visible_tok_s"] for r in rows},
        median=statistics.median(r["visible_tok_s"] for r in rows),
        pooled=sum(r["visible_intervals"] for r in rows)/sum(r["visible_s"] for r in rows),
        magazzino=dict(promoted=delta(r"(\d+) moved up to the device"),queue_skips=delta(r"skipped (\d+) queue"),
            mtp_forwards=int(mtp[1]),generated=int(mtp[2]),mtp_accept_pct=float(mtp[3])),
        final_cumulative=dict(promoted=counter(tier[-1],r"(\d+) moved up to the device"),
            queue_skips=counter(tier[-1],r"skipped (\d+) queue"),
            disk_loads=counter(tier[-1],r"disk loads (\d+)"),
            decode_hbm_hit_pct=float(re.search(r"([\d.]+)% of a decode step",tier[-1])[1])))
a,b=[root/"A"/l/"it-magazzino" for l in labels]
results["magazzino_identical_visible_bytes"]=(a/"answer.txt").read_bytes()==(b/"answer.txt").read_bytes()
assert results["magazzino_identical_visible_bytes"]
(root/"esperimenti/riciclo/risultato.json").write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
