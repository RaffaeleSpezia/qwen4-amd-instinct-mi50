"""Extract a recorded hidden state and token IDs, and locate the original Q8_0 LM head in place."""
import hashlib
import json
from pathlib import Path
import struct
import sys

tools, shard, fixture, capture, out = map(Path, sys.argv[1:])
sys.path.insert(0,str(tools))
from gguf_reader import GGUFReader

ids=json.loads(fixture.read_bytes())
prompt=ids['prompt_ids']
assert len(prompt)==15 and ids['full_ids'][:15]==prompt
seq=prompt+[ids['full_ids'][15]]
data=capture.read_bytes()
offset=0
for position in (14,15):
    pos,layers,width,h=struct.unpack_from('<4I',data,offset)
    assert (pos,layers,width,h)==(position,48,10240,2560)
    offset+=16+4*(layers*(width+3*h)+width)
    activation=data[offset:offset+4*h]
    offset+=4*h
assert len(data)==offset
with GGUFReader(shard) as g:
    t=g.tensor('output.weight')
assert t['dims']==[2560,248320] or tuple(t['dims'])==(2560,248320)
assert t['ggml_type']==8 and t['nbytes']==248320*(2560//32)*34
(out/'activation.f32').write_bytes(activation)
(out/'ids.i32').write_bytes(struct.pack('<16i',*seq))
meta={'tensor':'output.weight','type':'Q8_0','shape':[248320,2560],'offset':t['abs_offset'],'bytes':t['nbytes'],'source_fixture_sha256':hashlib.sha256(data).hexdigest(),'activation_sha256':hashlib.sha256(activation).hexdigest(),'position':15}
(out/'input.json').write_text(json.dumps(meta,indent=2)+'\n')
