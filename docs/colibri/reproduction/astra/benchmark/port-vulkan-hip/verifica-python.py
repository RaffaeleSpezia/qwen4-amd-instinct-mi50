import ast
import json
import re
import subprocess
import sys
from pathlib import Path
folder=Path(sys.argv[1])
answer=(folder/"answer.txt").read_text()
blocks=re.findall(r"```(?:python3?|py)?\s*\n(.*?)```",answer,re.DOTALL|re.IGNORECASE)
block=next((b for b in blocks if re.search(r"^def primo_unico\(",b,re.M)),"")
cases={"pepeo":"o","radar":"d","aabb":None,"":None,"aabccdez":"b","èèò":"ò"}
try:
    ast.parse(block)
    assert block, "blocco della funzione assente"
    source=block+"\ncases="+repr(cases)+"\nfor testo, atteso in cases.items():\n    assert primo_unico(testo)==atteso, repr(testo)\n"
    command=["docker","run","--rm","-i","--network","none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=20","--memory=128m","--memory-swap=128m","--ulimit","cpu=4:4","--user","65534:65534","collaudo-ai:mesa-26.3.2","python3","-I","-B","-"]
    res=subprocess.run(command,input=source,text=True,capture_output=True,timeout=30)
    validation=dict(passed=res.returncode==0,stdout=res.stdout,stderr=res.stderr,returncode=res.returncode)
except Exception as exc:
    validation=dict(passed=False,error=str(exc))
(folder/"verifica-python.json").write_text(json.dumps(dict(validation,cases=cases),ensure_ascii=False,indent=2)+"\n")
if not validation["passed"]:
    data=json.loads((folder/"result.json").read_text())
    data["passed"]=False
    data.setdefault("issues",[]).append("verifica della funzione Python fallita")
    (folder/"result.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    raise SystemExit(1)
