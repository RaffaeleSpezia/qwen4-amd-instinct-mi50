"""Recheck immutable inputs, outputs, native timing, quality review and the Python example."""
import argparse
import hashlib
import json
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument("suite",type=Path)
parser.add_argument("tokenizer",type=Path)
parser.add_argument("baseline",type=Path)
parser.add_argument("review",type=Path)
parser.add_argument("--timing", type=Path, default=Path(__file__).resolve().parent.parent/"mtp-on-verbale/velocita.py")
args=parser.parse_args()
here=Path(__file__).resolve().parent
score=runpy.run_path(str(here/"giudizio-testo.py"))["judge"]
review=json.loads(args.review.read_bytes())
for case in json.loads((here/"casi.json").read_bytes()):
    label=case["id"]
    folder=args.suite/label
    ref=(args.baseline/label/"request.json").read_bytes()
    assert ref==(folder/"request.json").read_bytes()
    prompt=json.loads(ref)["messages"][-1]["content"]
    assert prompt==case["prompt"]
    output=(folder/"answer.txt").read_bytes()
    response=json.loads((folder/"result.json").read_bytes())
    natural=response["done"] and response["finish"]=="stop"
    assert natural and response["read_bytes"]==0 and not {"max_tokens","max_completion_tokens","stop"} & json.loads(ref).keys()
    item=review[label]
    assert hashlib.sha256(output).hexdigest()==item["answer_sha256"]
    issues=score(case,prompt,dict(content=output.decode(),finish=response["finish"]))
    if label=="val-python":
        with tempfile.TemporaryDirectory() as temporary:
            work=Path(temporary)
            for name in ("answer.txt","result.json"):
                shutil.copyfile(folder/name,work/name)
            proc=subprocess.run([sys.executable,str(here/"verifica-python.py"),str(work)])
            if proc.returncode:
                issues.append("Funzione generata errata sulla prova eseguibile.")
            shutil.copyfile(work/"verifica-python.json",folder/"verifica-python.json")
    issues.extend(item["fidelity_issues"])
    out=dict(passed=not issues,issues=issues,review=item,finish=response["finish"])
    (folder/"quality.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    subprocess.run([sys.executable,str(args.timing),str(folder),str(args.tokenizer),str(folder/"velocita.json")],check=True)

