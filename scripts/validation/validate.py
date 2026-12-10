#!/usr/bin/env python3
"""Two-level validation of a served LLM: numbers and meaning.

Level 1, numeric (optional): runs llama.cpp's `test-backend-ops`, which computes
the same operators on the tested backend and on the CPU and compares them.
Language-independent. Finds the *cause*.

Level 2, meaning: questions with exactly one checkable answer, in Italian and
with an English control, plus a long-context retrieval. Every answer is also
checked for the symptoms the IQ4_XS bug produced: dialect drift, foreign
script, repetition loops, echoing the question. Measures the *damage*.

Talks to any OpenAI-compatible server (llama-server, the gateway...). Standard
library only. See README.md / LEGGIMI.md.

  python3 validate.py --url http://127.0.0.1:18081 --label mesa-26.3.2 \
      [--backend-ops /path/test-backend-ops --backend Vulkan0] [--no-needle]
"""
import argparse
import datetime
import json
import random
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

# --- symptom detectors -------------------------------------------------------

# Forms actually produced by the broken model (steps 8 and 18), plus generic
# markers of Friulian/Occitan/Ladin orthography that standard Italian never uses.
DIALECT_WORDS = [
    "magnazîn", "magnazin", "al ricev", "al ven\\b", "stâts", "secont ordin", "mercj",
    "al vegne", "passaçs", "gjacence", "reçevù", "calcolà", "venditi\\b", "sotrazione",
    "operaziuni", "usciuti", "usciut", "corrispònduni", "calcolauni", "manera\\b",
    "\\bdla\\b", "\\bdirett\\b", "resultato", "\\bdoi calcoli", "\\best de\\b",
]
DIALECT_RE = re.compile("|".join(DIALECT_WORDS), re.IGNORECASE)
# circumflex vowels and ç inside words: absent from standard Italian spelling
ORTHO_RE = re.compile(r"\w*[âêîôûç]\w*", re.IGNORECASE)
CJK_RE = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")


def strip_math(text):
    """Drop LaTeX and code so formulas do not trigger the detectors."""
    text = re.sub(r"\$\$.*?\$\$", " ", text, flags=re.S)
    text = re.sub(r"\$[^$\n]*\$", " ", text)
    text = re.sub(r"\\\[.*?\\\]", " ", text, flags=re.S)
    return re.sub(r"```.*?```", " ", text, flags=re.S)


def dialect_markers(text):
    t = strip_math(text)
    found = [m.group(0) for m in DIALECT_RE.finditer(t)]
    found += [w for w in ORTHO_RE.findall(t) if w.lower() not in {"perché", "più", "può", "già", "ciò"}]
    return sorted(set(found))


def loop_score(text, n=6):
    """Share of the text covered by the most repeated word n-gram (0..1)."""
    words = re.findall(r"\w+", text.lower())
    if len(words) < n * 4:
        return 0.0, ""
    counts = {}
    for i in range(len(words) - n + 1):
        g = " ".join(words[i:i + n])
        counts[g] = counts.get(g, 0) + 1
    gram, c = max(counts.items(), key=lambda kv: kv[1])
    return (c * n) / len(words) if c >= 4 else 0.0, gram


def is_echo(answer, prompt):
    """The model repeats (a near copy of) the question instead of answering."""
    import difflib
    a = re.sub(r"\s+", " ", answer.strip().lower())
    p = re.sub(r"\s+", " ", prompt.strip().lower())
    if len(a) < 20 or len(a) > len(p) * 1.5:
        return False
    return difflib.SequenceMatcher(None, a, p[-len(a) - 40:]).ratio() > 0.8


# --- server ------------------------------------------------------------------

def chat(url, prompt, args):
    body = {"model": args.model, "seed": args.seed, "temperature": args.temperature,
            "max_tokens": args.max_tokens, "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", **({"Authorization": "Bearer " + args.api_key} if args.api_key else {})})
    t0 = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=args.timeout))
    ch = r["choices"][0]
    msg = ch.get("message", {})
    t = r.get("timings", {})
    return {"content": msg.get("content") or "", "reasoning_chars": len(msg.get("reasoning_content") or ""),
            "finish": ch.get("finish_reason"), "usage": r.get("usage", {}),
            "prefill_tps": round(t.get("prompt_per_second", 0), 1), "decode_tps": round(t.get("predicted_per_second", 0), 1),
            "seconds": round(time.time() - t0, 1)}


def haystack(spec):
    r = random.Random(7)
    citta = ["Pavia", "Lodi", "Cremona", "Voghera", "Vigevano", "Casteggio", "Stradella", "Broni"]
    merci = ["bulloni", "viti", "guarnizioni", "cuscinetti", "molle", "rondelle", "tubi", "raccordi"]
    rows = []
    for i in range(1, spec["records"] + 1):
        c, m = r.choice(citta), r.choice(merci)
        rows.append(f"Registro {i}: il deposito di {c} ha ricevuto {r.randint(3, 90)} casse di {m}, ne ha spedite "
                    f"{r.randint(1, 40)} e ne ha rese {r.randint(0, 9)} al fornitore; il responsabile di turno ha "
                    f"firmato il verbale alle ore {r.randint(6, 21)}.{r.randint(10, 59)}.")
        if i == spec["needle_at"]:
            rows.append(spec["needle"])
    return "\n".join(rows) + "\n\n" + spec["question"]


# --- checks ------------------------------------------------------------------

def judge(case, prompt, res):
    tail = res["content"][-600:]
    issues = []
    if not res["content"].strip():
        issues.append("no final answer")
    if not re.search(case["expect"], tail):
        issues.append(f"expected {case['expect']!r} not found in the final answer")
        # A known wrong value only counts when the right final answer is missing:
        # a correct answer may legitimately discuss the wrong reading in a note
        # (seen in production on 10/12: "278 ... otherwise 243 - 35 = 208").
        for rj in case.get("reject", []):
            if re.search(rj, res["content"]):
                issues.append(f"known wrong answer ({rj})")
    if case["lang"] == "it":
        d = dialect_markers(res["content"])
        if d:
            issues.append("dialect/foreign forms: " + ", ".join(d[:8]))
    if CJK_RE.search(strip_math(res["content"])):
        issues.append("CJK characters in the answer")
    ls, gram = loop_score(res["content"])
    if ls > 0.3:
        issues.append(f"repetition loop ({ls:.0%} of text is «{gram}»)")
    if res["finish"] == "length":
        issues.append("stopped by max_tokens (possible loop)")
    if is_echo(res["content"], prompt):
        issues.append("echoes the question instead of answering")
    return issues


def backend_ops(binary, backend, ops, params, timeout):
    out = {}
    for op in ops:
        try:
            cmd = [binary, "test", "-b", backend, "-o", op] + (["-p", params] if params else [])
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            txt = p.stdout + p.stderr
            txt = re.sub(r"\x1b\[[0-9;]*m", "", txt)
            fails = [l.strip() for l in txt.splitlines() if l.rstrip().endswith("FAIL")]
            m = re.findall(r"(\d+)/(\d+) tests passed", txt)
            passed, total = (int(m[-1][0]), int(m[-1][1])) if m else (None, None)
            out[op] = {"passed": passed, "total": total, "failures": fails[:40], "exit": p.returncode}
        except Exception as e:  # report, do not hide
            out[op] = {"error": str(e)}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--label", required=True, help="what is being validated, e.g. 'mesa-26.3.2 int-dot on'")
    ap.add_argument("--model", default="model")
    ap.add_argument("--api-key", default="")
    ap.add_argument("--temperature", type=float, default=0.0,
                    help="0 = greedy: amplifies a wrong top score, which is what we want to expose")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--cases", default=str(HERE / "cases.json"))
    ap.add_argument("--no-needle", action="store_true")
    ap.add_argument("--backend-ops", help="path to llama.cpp test-backend-ops (level 1)")
    ap.add_argument("--backend", default="Vulkan0")
    ap.add_argument("--ops", default="MUL_MAT,MUL_MAT_ID")
    ap.add_argument("--ops-params", default="type_a=(iq4_xs|iq4_nl|q5_K)",
                    help="regex on test params; default = the weight formats of the Qwen4 UD-Q4_K_M file")
    ap.add_argument("--out", default="validation-report")
    a = ap.parse_args()

    spec = json.loads(Path(a.cases).read_text())
    report = {"label": a.label, "url": a.url, "time": datetime.datetime.now().isoformat(timespec="seconds"),
              "settings": {"temperature": a.temperature, "seed": a.seed, "max_tokens": a.max_tokens}, "numeric": None, "cases": []}

    if a.backend_ops:
        print(f"[1/2] numeric: test-backend-ops {a.ops} on {a.backend} vs CPU", flush=True)
        report["numeric"] = backend_ops(a.backend_ops, a.backend, a.ops.split(","), a.ops_params, a.timeout)

    cases = list(spec["cases"])
    if not a.no_needle:
        n = dict(spec["needle"]); n["prompt"] = haystack(n); cases.append(n)
    print(f"[2/2] meaning: {len(cases)} probes against {a.url}", flush=True)
    for c in cases:
        try:
            res = chat(a.url, c["prompt"], a)
            issues = judge(c, c["prompt"], res)
        except Exception as e:
            res, issues = {"error": str(e)}, [f"request failed: {e}"]
        row = {"id": c["id"], "lang": c["lang"], "ok": not issues, "issues": issues,
               **{k: v for k, v in res.items() if k != "content"}, "answer_tail": res.get("content", "")[-400:]}
        report["cases"].append(row)
        print(f"  {'OK  ' if row['ok'] else 'FAIL'} {c['id']:<22} {'; '.join(issues)[:150]}", flush=True)

    num_bad = any(v.get("failures") or v.get("error") or (v.get("passed") is not None and v["passed"] != v["total"])
                  for v in (report["numeric"] or {}).values())
    bad = [c for c in report["cases"] if not c["ok"]]
    it_bad = {c["id"] for c in bad if c["lang"] == "it"}
    en_bad = {c["id"] for c in bad if c["lang"] == "en"}
    if num_bad or bad:
        verdict = "RED"
    else:
        verdict = "GREEN"
    hint = ("numeric operator mismatch: the backend computes wrong results" if num_bad else
            "both languages fail: suspect the computation, not the language" if it_bad and en_bad else
            "only Italian fails: suspect language handling, but run level 1 before concluding" if it_bad else
            "only English fails: unusual, inspect the answers" if en_bad else "no symptom found")
    report["verdict"], report["hint"] = verdict, hint

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^\w.-]+", "_", a.label)
    (out / f"{stem}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    md = [f"# Validation — {a.label}", "", f"**Verdict: {verdict}** — {hint}", "",
          f"{report['time']} · {a.url} · temperature {a.temperature}, seed {a.seed}", ""]
    if report["numeric"]:
        md += ["## Level 1 — numeric (test-backend-ops vs CPU)", "", "| Op | Passed | Failures |", "|---|---|---|"]
        md += [f"| {op} | {v.get('passed')}/{v.get('total')} | {len(v.get('failures', []))} {v.get('error', '')} |" for op, v in report["numeric"].items()]
        md.append("")
    md += ["## Level 2 — meaning", "", "| Case | Lang | Result | Issues | Decode tok/s |", "|---|---|---|---|---:|"]
    md += [f"| {c['id']} | {c['lang']} | {'✅' if c['ok'] else '❌'} | {'; '.join(c['issues'])} | {c.get('decode_tps', '')} |" for c in report["cases"]]
    (out / f"{stem}.md").write_text("\n".join(md) + "\n")
    print(f"\nVERDICT: {verdict} — {hint}\nreport: {out / stem}.md / .json")
    sys.exit(0 if verdict == "GREEN" else 1)


if __name__ == "__main__":
    main()
