"""Exact language/answer checks from the service validation module, SHA256 53bc1f4d94036df35e5ea69b818cc5e75d2cb8c926dc0a1951b9a62ac1de6c7f."""
import re

DIALECT_WORDS = [
    "magnazîn", "magnazin", "al ricev", "al ven\\b", "stâts", "secont ordin", "mercj",
    "al vegne", "passaçs", "gjacence", "reçevù", "calcolà", "venditi\\b", "sotrazione",
    "operaziuni", "usciuti", "usciut", "corrispònduni", "calcolauni", "manera\\b",
    "\\bdla\\b", "\\bdirett\\b", "resultato", "\\bdoi calcoli", "\\best de\\b",
]

DIALECT_RE = re.compile("|".join(DIALECT_WORDS), re.IGNORECASE)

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

def judge(case, prompt, res):
    issues = []
    if not res["content"].strip():
        issues.append("no final answer")
    if not re.search(case["expect"], res["content"]):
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
