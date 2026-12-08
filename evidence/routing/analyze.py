"""Compare observed routes, native router arithmetic and next-token distributions."""
from itertools import combinations
import json
from pathlib import Path
import sys
import time

from gguf import GGUFReader
import numpy as np
from first_layer import expert_reference

root = Path(__file__).resolve().parent
backends = ("cpu", "rocm", "vulkan")
langs = ("it", "en")
layers = range(40)
prompts = {lang: json.loads((root / (lang + ".json")).read_text())["tokens"] for lang in langs}
ids = {lang: [t["id"] for t in tokens] for lang, tokens in prompts.items()}
user = {}
for lang, seq in ids.items():
    # First <|im_start|> is system, second is user; skip role and newline.
    start = seq.index(248045, 1) + 3
    user[lang] = list(range(start, seq.index(248046, start)))


class Trace:
    def __init__(self, backend):
        self.dir = root / backend
        self.buffer = np.memmap(self.dir / "trace.bin", dtype="u1", mode="r")
        self.index = {}
        for line in (self.dir / "index.tsv").read_text().splitlines():
            lang, position, name, dtype, offset, count = line.split("\t")
            key = lang, int(position), name
            if key in self.index:
                raise ValueError(f"Duplicated record {backend} {key}")
            self.index[key] = ({"f32":"<f4", "i32":"<i4", "f16":"<f2"}[dtype], int(offset), int(count))
        self.output = {lang: np.memmap(self.dir / f"{lang}.logits.f32", mode="r", dtype="<f4").reshape(len(ids[lang]), 248320) for lang in langs}
        if any(not np.isfinite(logits).all() for logits in self.output.values()):
            raise ValueError(f"Nonfinite next-token scores for {backend}")

    def get(self, lang, pos, name):
        dtype, offset, count = self.index[lang, pos, name]
        return np.frombuffer(self.buffer, dtype=dtype, count=count, offset=offset)

    def matrix(self, lang, positions, name):
        return np.stack([self.get(lang, i, name) for i in positions])

    def selected(self, lang, positions, layer):
        gather = f"selected-{layer}"
        topk = f"ffn_moe_topk-{layer}"
        key = gather if (lang, positions[0], gather) in self.index else topk
        s = self.matrix(lang, positions, key)
        if key == gather and (lang, positions[0], topk) in self.index:
            if not np.array_equal(s, self.matrix(lang, positions, topk)):
                raise ValueError("Selected IDs changed before the weight gather")
        if s.shape != (len(positions), 8) or np.any(s < 0) or np.any(s >= 256) or np.any(np.diff(np.sort(s, axis=1),axis=1)==0):
            raise ValueError(f"Invalid routes for {lang}/{layer}")
        return s


def rel(a, b):
    a, b = np.asarray(a, dtype="f8"), np.asarray(b, dtype="f8")
    return float(np.linalg.norm(a-b) / max(np.linalg.norm(a), 1e-30))


def n_common(a, b):
    return (a[:, :, None] == b[:, None, :]).any(axis=2).sum(axis=1)


def cutoff_loss(scores, selected):
    outside = scores.copy()
    np.put_along_axis(outside, selected, -np.inf, axis=1)
    return np.maximum(0, outside.max(axis=1) - np.take_along_axis(scores, selected, axis=1).min(axis=1))


def logprobs(x):
    x = x.astype("f8")
    x -= x.max(axis=1, keepdims=True)
    return x - np.log(np.exp(x).sum(axis=1, keepdims=True))


model_path = json.loads((root / "cpu/invocation.json").read_text())["command"][-3]
reader = GGUFReader(model_path)
tensors = {t.name:t for t in reader.tensors}
if sys.argv[1:] == ["--follow"]:
    final_log = root / "rocm/log.txt"
    while not final_log.exists() or "TRACED en tokens=67 vocab=248320" not in final_log.read_text():
        time.sleep(3)
elif sys.argv[1:]:
    raise SystemExit("use --follow to wait for the in-flight comparison")
traces = {b: Trace(b) for b in backends}
result = {"token_counts": {l: len(ids[l]) for l in langs}, "user_token_counts": {l: len(user[l]) for l in langs},
          "arithmetic": {}, "pairs": {}, "common_prefix_control": {}, "italian_phrase": {}, "layer0_reference": {},
          "layer0_ffn_reference": {}}
reference = np.load(root / "layer0-reference.npz", allow_pickle=False)
for lang in langs:
    positions = user[lang]
    for backend, trace in traces.items():
        rows = []
        for name in ("model.input_embed", "linear_attn_out-0"):
            ref = reference[f"{lang}/{name}"][positions]
            actual = trace.matrix(lang, positions, name)
            per_token = [rel(a, b) for a, b in zip(ref, actual)]
            result["layer0_reference"][f"{backend}/{lang}/{name}"] = {
                "relative_l2":rel(ref, actual), "relative_l2_by_user_token":per_token}
        piece = " ne" if lang == "it" else " back"
        phrase_position = next(i for i, t in enumerate(prompts[lang]) if t["piece"] == piece)
        for pos in ([0, phrase_position] if lang == "it" else [phrase_position]):
            actual = trace.get(lang, pos, "ffn_out-0")
            components = expert_reference(tensors, trace.get(lang, pos, "router_input-0").astype("f8"),
                trace.selected(lang, [pos], 0)[0], trace.get(lang, pos, "ffn_moe_weights-0"))
            coefficients = np.linalg.lstsq(components.T, actual, rcond=None)[0]
            result["layer0_ffn_reference"][f"{backend}/{lang}/{pos}"] = {
                "piece":prompts[lang][pos]["piece"], "relative_l2":rel(components.sum(axis=0), actual),
                "component_fit":coefficients.tolist(), "fit_residual":rel(actual, coefficients @ components)}
        for layer in layers:
            w = tensors[f"blk.{layer}.ffn_gate_inp.weight"].data
            x = trace.matrix(lang, positions, f"router_input-{layer}")
            native = trace.matrix(lang, positions, f"ffn_moe_logits-{layer}")
            s = trace.selected(lang, positions, layer)
            assert w.shape == (256, 2048) and w.dtype == np.float32
            ref = x.astype("f8") @ w.astype("f8").T
            assert np.isfinite(native).all() and np.isfinite(ref).all()
            delta = cutoff_loss(native, s)
            ref_loss = cutoff_loss(ref, s)
            rows.append({"layer":layer, "gate_rel_l2":rel(ref,native),
                         "native_top8_violations":int((delta>1e-6).sum()), "max_native_violation":float(delta.max()),
                         "double_top8_violations":int((ref_loss>1e-6).sum()), "max_double_violation":float(ref_loss.max())})
        result["arithmetic"][f"{backend}/{lang}"] = rows
    for a,b in combinations(backends,2):
        ta, tb = traces[a], traces[b]
        rows, first = [], None
        for layer in layers:
            ra,rb = ta.selected(lang, positions, layer),tb.selected(lang, positions, layer)
            overlap = n_common(ra,rb)
            diff = np.flatnonzero(overlap != 8)
            if len(diff) and first is None:
                i = int(diff[0])
                first = {"layer": layer, "position": positions[i], "token": prompts[lang][positions[i]],
                         a: ra[i].tolist(), b: rb[i].tolist()}
            rows.append({"layer":layer,"identical_sets":int((overlap==8).sum()),"identical_order":int(np.all(ra==rb,axis=1).sum()),
                         "common":int(overlap.sum()), "router_input_rel_l2":rel(ta.matrix(lang,positions,f"router_input-{layer}"),
                                                                             tb.matrix(lang,positions,f"router_input-{layer}"))})
        la,lb = logprobs(ta.output[lang][positions]),logprobs(tb.output[lang][positions])
        symmetric_kl = 0.5*((np.exp(la)-np.exp(lb))*(la-lb)).sum(axis=1)
        early = {}
        for name in ("model.input_embed","hc_init","linear_attn_out-0","router_input-0","ffn_out-0",
                     "ple_gated_value-2","ple_conv_out-2"):
            if (lang,positions[0],name) in ta.index and (lang,positions[0],name) in tb.index:
                early[name] = rel(ta.matrix(lang,positions,name),tb.matrix(lang,positions,name))
        count = len(layers)*len(positions)
        result["pairs"][f"{a}-{b}/{lang}"] = {
            "rows": count, "same_sets":sum(r["identical_sets"] for r in rows),
            "mean_shared_of_8":sum(r["common"] for r in rows)/count,"first_different_layer":first,
            "early_relative_l2":early, "output_top1_same":int((la.argmax(axis=1)==lb.argmax(axis=1)).sum()),
            "mean_output_symmetric_kl":float(symmetric_kl.mean()), "layers":rows}
        if (lang, a, b) == ("it", "rocm", "vulkan"):
            pieces = [token["piece"] for token in prompts[lang]]
            first = pieces.index(" ne")
            for pos in range(first, pieces.index("quista", first) + 1):
                counts = []
                first_changed = None
                for layer in layers:
                    sa = set(ta.selected(lang, [pos], layer)[0].tolist())
                    sb = set(tb.selected(lang, [pos], layer)[0].tolist())
                    counts.append(len(sa & sb))
                    if sa != sb and first_changed is None:
                        first_changed = {"layer": layer, "only_rocm":sorted(sa-sb), "only_vulkan":sorted(sb-sa)}
                result["italian_phrase"][str(pos)] = {"piece":pieces[pos], "same_sets":counts.count(8),
                    "first_difference":first_changed, "common_by_layer":counts}

prefix = next(i for i,(a,b) in enumerate(zip(ids["it"],ids["en"])) if a != b)
for backend, trace in traces.items():
    positions = list(range(prefix))
    changed = sum((n_common(trace.selected("it",positions,l),trace.selected("en",positions,l)) < 8).sum() for l in layers)
    result["common_prefix_control"][backend] = {"tokens":prefix, "changed_sets":int(changed),
        "logits_identical":bool(np.array_equal(trace.output["it"][:prefix],trace.output["en"][:prefix]))}
(root / "comparison.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
for key, data in result["pairs"].items():
    print(key,{k:v for k,v in data.items() if k not in ("layers","first_different_layer")})
for key, rows in result["arithmetic"].items():
    print(key,"native misses",sum(x["native_top8_violations"] for x in rows),"double misses",sum(x["double_top8_violations"] for x in rows),
          "gate worst rel",max(x["gate_rel_l2"] for x in rows))
print("prefix",result["common_prefix_control"])
