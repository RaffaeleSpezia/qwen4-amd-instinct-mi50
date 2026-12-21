"""Execute one archived Docker argv. MOUNT_n values and LOCAL_AUTH_ENV are supplied locally."""
import argparse, json, os, re, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('recipe',type=Path)
args=p.parse_args()
recipe=json.loads(args.recipe.read_bytes())
def local(m):
    key=m[1]
    if key not in os.environ:raise SystemExit(f'Set {key} for this host before running')
    return os.environ[key]
argv=[re.sub(r'\$\{([A-Z][A-Z_0-9]*)\}',local,arg) for arg in recipe['argv']]
assert argv[:2]==['docker','run'] and '/run/mi50.lock' in argv and '-n' in argv
raise SystemExit(subprocess.run(argv).returncode)
