"""Float64 reference for the first Qwen4 recurrent attention block of this GGUF."""
import numpy as np
from gguf.quants import dequantize


def sigmoid(values):
    return np.exp(-np.logaddexp(0.0, -values))


def expert_reference(tensors, x, selected, weights):
    """Reconstruct FFN-0 on a backend's observed input and actual expert IDs."""
    def project(kind, expert, vector):
        name = f"blk.0.ffn_{kind}_{'shexp' if expert is None else 'exps'}.weight"
        tensor = tensors[name]
        data = tensor.data if expert is None else tensor.data[expert]
        return dequantize(data, tensor.tensor_type).astype("f8") @ vector

    def evaluate(expert):
        gate = project("gate", expert, x)
        up = project("up", expert, x)
        return project("down", expert, (gate * sigmoid(gate)) * up)

    weights = np.asarray(weights, dtype="f8")
    weights = weights / weights.sum()
    components = [w * evaluate(int(i)) for w, i in zip(weights, selected)]
    shared_gate = sigmoid(tensors["blk.0.ffn_gate_inp_shexp.weight"].data.astype("f8") @ x)
    shared = shared_gate * evaluate(None)
    return np.stack([*components, shared])


def make_reference(tensors, token_ids):
    """Reference uses the serialized (quantized) weights, decoded to floating point."""
    def weight(name):
        tensor = tensors["blk.0." + name]
        return dequantize(tensor.data, tensor.tensor_type).astype("f8")

    eps = 1e-6
    norm = weight("hc_attn_norm.weight").reshape(4, 2048)
    down = weight("hc_attn_down_inject.weight")
    up = weight("hc_attn_up.weight")
    qkvz = weight("attn_qkv_gate.weight")
    conv = weight("ssm_conv1d.weight").reshape(8192, 4)
    beta_alpha = weight("ssm_beta_alpha.weight")
    dt = weight("ssm_dt.bias").ravel()
    decay = weight("ssm_a").ravel()
    norm_out = weight("ssm_norm.weight").reshape(1, 128)
    projection = weight("ssm_out.weight")
    embedding = tensors["token_embd.weight"]
    outputs = {}
    for lang, ids in token_ids.items():
        x = dequantize(embedding.data[ids], embedding.tensor_type).astype("f8")
        n = len(ids)
        xn = x / np.sqrt(np.mean(x*x, axis=-1, keepdims=True) + eps)
        streams = xn[:, None, :] * norm
        compressed = (streams.reshape(n, -1) @ down.T / 4)[:, :-4]
        gate = ((compressed * sigmoid(compressed)) @ up.T).reshape(n, 4, 2048)
        mixed = (streams * sigmoid(gate)).mean(axis=1)
        packed = mixed @ qkvz.T
        qkv, z = np.split(packed, [8192], axis=1)
        past = np.pad(qkv, ((3, 0), (0, 0)))
        convolved = sum(past[t:t+n] * conv[:, t] for t in range(4))
        activated = convolved * sigmoid(convolved)
        q, k, v = np.split(activated, [2048, 4096], axis=1)
        def head_vectors(values):
            vec = values.reshape(n, 16, 128)
            unit = vec / np.sqrt(np.sum(vec*vec, axis=-1, keepdims=True) + eps)
            # ggml assigns value head h the query/key head h modulo 16.
            return np.tile(unit, (1, 2, 1))
        q, k = head_vectors(q), head_vectors(k)
        v = v.reshape(n, 32, 128)
        beta, alpha = np.split(mixed @ beta_alpha.T, 2, axis=1)
        beta = sigmoid(beta)
        retention = np.exp(decay * np.logaddexp(0.0, alpha + dt))
        state = np.zeros((32, 128, 128), dtype="f8")
        recurrent = np.empty_like(v)
        for i in range(n):
            state *= retention[i, :, None, None]
            correction = (v[i] - (state @ k[i, :, :, None])[:, :, 0]) * beta[i, :, None]
            state += correction[:, :, None] * k[i, :, None, :]
            recurrent[i] = (state @ q[i, :, :, None])[:, :, 0] / np.sqrt(128)
        normalized = recurrent / np.sqrt(np.mean(recurrent**2, axis=-1, keepdims=True) + eps)
        gated = normalized * norm_out * sigmoid(z.reshape(n, 32, 128))
        outputs[lang] = {"model.input_embed": x, "linear_attn_out-0": gated.reshape(n, -1) @ projection.T}
    return outputs


if __name__ == "__main__":
    import json
    from pathlib import Path
    from gguf import GGUFReader

    root = Path(__file__).resolve().parent
    model = json.loads((root / "cpu/invocation.json").read_text())["command"][-3]
    ids = {lang: list(map(int, (root / f"{lang}.ids").read_text().split())) for lang in ("it", "en")}
    reader = GGUFReader(model)
    refs = make_reference({t.name:t for t in reader.tensors}, ids)
    np.savez(root / "layer0-reference.npz", **{
        f"{lang}/{name}": array for lang, outputs in refs.items() for name, array in outputs.items()
    })
