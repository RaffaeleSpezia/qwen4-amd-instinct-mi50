"""Populate a fresh RAM work directory with the original usage file and suite requests."""
import argparse
import hashlib
import shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("baseline",type=Path)
p.add_argument("ram",type=Path)
p.add_argument("mode",choices=("tf","suite"))
a=p.parse_args()
a.ram.mkdir(exist_ok=True,parents=True)
if any(a.ram.iterdir()):p.error("Use an empty RAM work directory")
usage=a.baseline/"scelti.usage"
assert hashlib.sha256(usage.read_bytes()).hexdigest()=="7873370e4fb1f067026c795f0b1f425d4208f6a5d4f054e86e01ca5df1dc9444"
shutil.copyfile(usage,a.ram/"esperti.usage")
if a.mode=="suite":
    for label in ("it-mele","it-magazzino","val-acqua","val-python","val-richiamo","val-verbale"):
        (a.ram/label).mkdir()
        shutil.copyfile(a.baseline/label/"request.json",a.ram/label/"request.json")

