"""Use the recorded Italian pronoun to build one identical input for each backend."""
import json
from pathlib import Path
from gguf import GGUFReader
from gguf.quants import dequantize
import numpy as np
from first_layer import sigmoid

root = Path(__file__).resolve().parent
out = root / "expert-op-input"
out.mkdir(exist_ok=True)
tokens = json.loads((root / "it.json").read_text())["tokens"]
pos = next(i for i, t in enumerate(tokens) if t["piece"] == " ne")
trace = np.memmap(root / "vulkan/trace.bin", dtype="u1", mode="r")
inputs = {}
for line in (root / "vulkan/index.tsv").read_text().splitlines():
    fields = line.split("\t")
    if len(fields) == 6 and fields[:2] == ["it", str(pos)] and fields[2] in ("router_input-0", "selected-0"):
        _, _, name, dtype, offset, count = fields
        inputs[name] = np.frombuffer(trace, dtype={"i32":"<i4", "f32":"<f4"}[dtype],
                                     offset=int(offset), count=int(count)).copy()
x, ids = inputs["router_input-0"], inputs["selected-0"]
x.tofile(out / "input.f32")
ids.tofile(out / "ids.i32")
reader = GGUFReader(json.loads((root / "cpu/invocation.json").read_text())["command"][-3])
tensors = {t.name:t for t in reader.tensors}
def project(kind, rows):
    weight = tensors[f"blk.0.ffn_{kind}_exps.weight"]
    return np.stack([dequantize(weight.data[i], weight.tensor_type).astype("f8") @ row
                     for i,row in zip(ids, rows)])
repeated = np.broadcast_to(x.astype("f8"), (8, x.size))
gate = project("gate", repeated)
up = project("up", repeated)
activation = (gate * sigmoid(gate) * up).astype("<f4")
activation.tofile(out / "activation.f32")
down = project("down", activation.astype("f8"))
np.savez(out / "reference.npz", gate=gate, up=up, down=down)
(out / "source.json").write_text(json.dumps({"lang":"it", "token_position":pos, "token":tokens[pos],
    "backend_input":"vulkan", "layer":0, "expert_ids":ids.tolist(),
    "down_input":"Independent F64 SwiGLU conversion to F32, same bytes for all backends."}, indent=2)+"\n")
