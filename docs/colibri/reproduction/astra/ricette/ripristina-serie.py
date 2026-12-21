"""Populate a new build tree from vanilla upstream plus the archived ordered patches."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('variant')
p.add_argument('upstream_clone',type=Path)
p.add_argument('new_directory',type=Path)
a=p.parse_args()
bundle=Path(__file__).resolve().parents[1]
idx=json.loads((bundle/'series.json').read_bytes())
files=idx['variants'][a.variant]['apply_in_order']
if a.new_directory.exists():p.error('Destination already exists')
subprocess.run(['git','clone','--local','--no-checkout',a.upstream_clone.resolve(),a.new_directory],check=True)
subprocess.run(['git','-C',a.new_directory,'checkout','--detach',idx['upstream']],check=True)
if files:subprocess.run(['git','-C',a.new_directory,'apply','--index','--whitespace=nowarn',*(bundle/v for v in files)],check=True)
