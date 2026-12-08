"""Recompute the recorded output projection on CPU, without running the transformer."""
from pathlib import Path
import json
import sys
import numpy as np
from gguf import GGUFReader
from gguf.quants import dequantize

folder=Path(sys.argv[1])
invocation=json.loads((folder/"invocation.json").read_text())
reader=GGUFReader(invocation["command"][2])
weight=next(t for t in reader.tensors if t.name=="output.weight")
hidden=np.fromfile(folder/"hidden.f32",dtype="<f4").astype("f8")
logits=np.fromfile(folder/"logits.f32",dtype="<f4")
assert tuple(weight.shape) == (hidden.size,logits.size)
reference=np.empty(logits.size,dtype="f8")
for start in range(0,logits.size,512):
    chunk=dequantize(weight.data[start:start+512],weight.tensor_type).astype("f8")
    reference[start:start+len(chunk)]=chunk @ hidden
error=logits-reference
gpu_order=np.argsort(-logits,kind="stable")
cpu_order=np.argsort(-reference,kind="stable")
metrics={"n_token":int(logits.size),"hidden":int(hidden.size),"weights":weight.tensor_type.name,
         "max_abs_error":float(abs(error).max()),"mean_abs_error":float(abs(error).mean()),
         "relative_l2":float(np.linalg.norm(error)/np.linalg.norm(reference)),
         "argmax_cpu":int(cpu_order[0]),"argmax_vulkan":int(gpu_order[0]),
         "top20_same_order":bool(np.array_equal(cpu_order[:20],gpu_order[:20]))}
(folder/"confronto-vocabolario.json").write_text(json.dumps(metrics,indent=2)+"\n")
print(metrics)
