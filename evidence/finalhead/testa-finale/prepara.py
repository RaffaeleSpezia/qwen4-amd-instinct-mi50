"""Ricostruzione verificabile del prefisso Lago, usando solo il vocabolario locale."""
import collections
import itertools
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parent
LAGO = SURVEY / "risposte/Lago"
INSTANCE = json.loads((LAGO / "instance.json").read_text())["directory"]
INVOCATION = json.loads((SURVEY / INSTANCE / "invocation.json").read_text())
MODEL = INVOCATION["command"][INVOCATION["command"].index("--model") + 1]
CODEC = "utf-8"
MARK = "La ditta prevede il ripristino **"
ALTERNATIVES = ("entro venerdì", "da venerdì", "a partire da venerdì")


def json_file(path):
    return json.loads(path.read_text(encoding=CODEC))


def read_sse():
    reasoning, content = [], []
    changes = collections.Counter()
    for line in (LAGO / "response.sse").read_text(encoding=CODEC).splitlines():
        if not line.startswith("data: {"):
            continue
        for choice in json.loads(line[6:])["choices"]:
            delta = choice.get("delta", {})
            changes.update([tuple(delta)])
            for key, target in (("reasoning_content", reasoning), ("content", content)):
                if delta.get(key):
                    target.append(delta[key])
    return reasoning, content, changes


def tokenize(queries, path):
    with path.open("wb") as stream:
        for add_special, value in queries:
            stream.write((str(int(add_special)) + value).encode(CODEC) + b"\0")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_ARG_", "GGML_", "VK_"))}
    env.update(LD_LIBRARY_PATH=INVOCATION["environment"]["LD_LIBRARY_PATH"],
               VK_DRIVER_FILES="/dev/null", VK_ICD_FILENAMES="/dev/null")
    with (HERE / "tokenize.log").open("wb") as log:
        output = subprocess.run([str(HERE / "testa"), "tokenize", MODEL, str(path)],
                                env=env, stdout=subprocess.PIPE, stderr=log, check=True).stdout
    rows = []
    for line in output.decode("ascii").splitlines():
        unpacked = [item.split(":") for item in line.split()]
        rows.append([(int(id), bytes.fromhex(raw)) for id, raw in unpacked])
    if len(rows) != len(queries):
        raise ValueError(f"{len(rows)} risposte a {len(queries)} query")
    return rows


def raw(tokens):
    return b"".join(raw_bytes for _, raw_bytes in tokens)


def write_ids(name, tokens):
    (HERE / (name + ".ids")).write_text(" ".join(str(id) for id, _ in tokens) + "\n", encoding="ascii")


def prepare():
    result = json_file(LAGO / "result.json")
    template = json_file(LAGO / "template-response.json")["prompt"]
    reasoning, content, changes = read_sse()
    assert "".join(reasoning) == result["reasoning"]
    assert "".join(content) == result["content"]
    assert result["content"].count(MARK + ALTERNATIVES[0]) == 1
    end = result["content"].index(MARK + ALTERNATIVES[0]) + len(MARK)
    prefix = result["content"][:end]
    streamed_prefix = list(itertools.takewhile(lambda size_value: size_value[0] <= end,
                        zip(itertools.accumulate(map(len, content)), content)))
    assert streamed_prefix[-1][0] == end
    cut = len(streamed_prefix)
    direct = template + result["reasoning"] + "</think>" + result["content"]
    direct_prefix = template + result["reasoning"] + "</think>" + prefix
    queries = [(True, template), (True, direct), (True, direct_prefix),
               (False, "</think>"), (False, "<|im_end|>")]
    queries.extend((True, direct_prefix + variant + " 13 giugno**") for variant in ALTERNATIVES)
    queries.extend((False, variant + " 13 giugno**") for variant in ALTERNATIVES)
    # Il parser del ragionamento può trattenere una newline e riemetterla
    # assieme al frammento seguente. Il testo completo mantiene entrambe.
    normalized, merges = [], 0
    for fragment in reasoning:
        if normalized and normalized[-1] == "\n" and fragment.startswith("\n"):
            normalized.pop()
            normalized.extend(("\n\n", fragment[1:]))
            merges += 1
        else:
            normalized.append(fragment)
    assert "".join(normalized) == result["reasoning"]
    queries.extend((False, fragment) for fragment in normalized + content)
    prompt, full, direct_ids, close, eog, *others = tokenize(queries, HERE / "tokenize.input")
    contextual = others[:len(ALTERNATIVES)]
    explicit = others[len(ALTERNATIVES):2 * len(ALTERNATIVES)]
    chunks = others[2 * len(ALTERNATIVES):]
    reason_tokens = sum(chunks[:len(normalized)], [])
    content_chunk_tokens = chunks[len(normalized):]
    content_tokens = sum(content_chunk_tokens, [])
    replay = reason_tokens + close + sum(content_chunk_tokens[:cut], [])
    assert raw(prompt + replay) == direct_prefix.encode(CODEC)
    assert raw(prompt + reason_tokens + close + content_tokens) == direct.encode(CODEC)
    assert raw(full) == direct.encode(CODEC)
    assert raw(direct_ids) == direct_prefix.encode(CODEC)
    assert len(prompt) == result["usage"]["prompt_tokens"]
    assert len(eog) == 1

    proposed = {}
    next_lago = content_chunk_tokens[cut][0]
    for label, in_context, appended in zip(ALTERNATIVES, contextual, explicit):
        suffix = in_context[len(direct_ids):] if in_context[:len(direct_ids)] == direct_ids else appended
        assert suffix and raw(suffix).startswith(label.encode(CODEC))
        proposed[label] = {"primo_id": suffix[0][0], "primi_byte": suffix[0][1].decode(CODEC),
                           "id_suffisso": [id for id, _ in suffix],
                           "confine_bpe_stabile": suffix is not appended}
    assert next_lago[0] == proposed[ALTERNATIVES[0]]["primo_id"]

    tok_count = result["usage"]["total_tokens"]
    reconstructed = len(prompt + reason_tokens + close + content_tokens)
    assert reconstructed + len(eog) == tok_count
    output = {"coppie_di_newline_ricomposte": merges, "fonte": "Tokenizzazione dei frammenti testuali SSE. Ricostruzione, senza ID originali.",
              "prompt_api": result["usage"]["prompt_tokens"], "prompt_ricostruito": len(prompt),
              "totale_api": tok_count, "totale_ragionamento_ricostruito": len(reason_tokens),
              "chiusura_ragionamento": len(close), "totale_risposta_ricostruita": len(content_tokens),
              "totale_testo_tokenizzato_in_blocco": len(full),
              "totale_ricostruito_senza_eog": reconstructed,
              "ipotesi_eog": {"id": eog[0][0], "testo": "<|im_end|>"},
              "residuo_api_con_eog_ipotizzato": tok_count - len(prompt + reason_tokens + close + content_tokens + eog),
              "prefisso_punto_misura": len(prompt + replay),
              "ultimo_token_riprodotto": {"id": replay[-1][0], "byte": replay[-1][1].decode(CODEC)},
              "alternativi": proposed, "delta_sse": {str(k): v for k, v in changes.items()}}
    for name, ids in (("prompt", prompt), ("replay", replay),
                      ("alternatives", [(v["primo_id"], b"") for v in proposed.values()])):
        write_ids(name, ids)
    (HERE / "ricostruzione.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding=CODEC)
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    prepare()
