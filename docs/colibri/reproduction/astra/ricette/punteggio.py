"""Recompute the original visible throughput from public fixture bytes and the model tokenizer."""
import argparse, importlib.util, json, statistics, sys
from pathlib import Path
sys.dont_write_bytecode=True
parser=argparse.ArgumentParser()
parser.add_argument('tokenizer',type=Path)
parser.add_argument('--baseline',type=Path,default=Path(__file__).resolve().parents[1]/'baseline')
args=parser.parse_args()
spec=importlib.util.spec_from_file_location('originale',Path(__file__).with_name('sintesi.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
# Use the original byte-vocabulary routine with an explicit tokenizer path.
from functools import lru_cache
def byte_vocab():
    tok=json.loads(args.tokenizer.read_bytes())
    assert tok['decoder']['type']=='ByteLevel'
    code=list(range(33,127))+list(range(161,173))+list(range(174,256)); glyph=code[:]
    for b in range(256):
        if b not in code:
            glyph.append(256+len(glyph)-188);code.append(b)
    inverse={chr(c):b for c,b in zip(glyph,code)}
    vocab={i:bytes(inverse[c] for c in piece) for piece,i in tok['model']['vocab'].items() if all(c in inverse for c in piece)}
    vocab.update({e['id']:e['content'].encode() for e in tok['added_tokens']})
    return vocab,next(e['id'] for e in tok['added_tokens'] if e['content']=='</think>')
module.byte_vocab=lru_cache(1)(byte_vocab)
rows=[module.turn(p.parent) for p in sorted(args.baseline.glob('*/result.json')) if p.parent.name!='it-mele']
assert len(rows)==5
values=[r['visible_tok_s'] for r in rows]
aggregate=sum(r['visible_intervals'] for r in rows)/sum(r['visible_intervals']/r['visible_tok_s'] for r in rows)
print(json.dumps({'cases':rows,'median':statistics.median(values),'minimum':min(values),'pooled':aggregate},indent=2))
