#!/usr/bin/env python3
"""Download pinned model data, resumably, and verify all files before use."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

REPO = 'SC117/Qwen4-35B-A3B-abliterated-UD-GGUF'
REV = 'e37cb4dda0a125f1c3e62d882235c7513ee670f6'
BASE = Path(__file__).resolve().parent
DEST = Path('/mnt/raid0/llm/models/qwen4-35b-a3b-abliterated-sc117')
p = argparse.ArgumentParser()
p.add_argument('--quant', choices=['UD-Q4_K_M', 'UD-Q5_K_XL', 'UD-Q8_K_XL'])
p.add_argument('--vision-only', action='store_true')
a = p.parse_args()
if not a.vision_only and not a.quant:
    p.error('Choose an explicitly approved quantization or --vision-only')
req = urllib.request.Request(f'https://huggingface.co/api/models/{REPO}/revision/{REV}?blobs=true')
with urllib.request.urlopen(req) as r:
    metadata = json.load(r)
assert metadata['sha'] == REV
(BASE / 'source-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
files = [x for x in metadata['siblings'] if x['rfilename'] == 'mmproj-BF16.gguf' or
         (not a.vision_only and x['rfilename'].startswith(a.quant + '/') and x['rfilename'].endswith('.gguf'))]
assert len(files) == (1 if a.vision_only else 3), [x['rfilename'] for x in files]
manifest = {'repo': REPO, 'revision': REV, 'quant': a.quant, 'files': [], 'started': datetime.datetime.now().astimezone().isoformat()}
manifest_path = BASE / ('download-vision.json' if a.vision_only else 'download-' + a.quant + '.json')
def save():
    tmp = manifest_path.with_suffix('.tmp')
    tmp.write_text(json.dumps(manifest, indent=2) + '\n')
    tmp.replace(manifest_path)
save()
for item in files:
    rel = item['rfilename']
    expected_size = item['lfs']['size']
    expected_hash = item['lfs']['sha256']
    path = DEST / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + '.part')
    print(json.dumps({'event': 'download', 'file': rel, 'bytes': expected_size}), flush=True)
    if not path.exists():
        url = f'https://huggingface.co/{REPO}/resolve/{REV}/{rel}?download=true'
        subprocess.run(['curl', '--fail', '--location', '--silent', '--show-error', '--retry', '5',
                        '--continue-at', '-', '--output', str(partial), url], check=True)
        candidate = partial
    else:
        candidate = path
    if candidate.stat().st_size != expected_size:
        raise RuntimeError(f'Size mismatch: {candidate}')
    h = hashlib.sha256()
    with candidate.open('rb') as f:
        for block in iter(lambda: f.read(16 * 1024 * 1024), b''):
            h.update(block)
    if h.hexdigest() != expected_hash:
        raise RuntimeError(f'SHA256 mismatch: {candidate}')
    if candidate == partial:
        partial.replace(path)
    record = {'path': str(path), 'bytes': expected_size, 'sha256': expected_hash, 'verified': True}
    manifest['files'].append(record)
    save()
    print(json.dumps({'event': 'verified', **record}), flush=True)
manifest['complete'] = True
save()
