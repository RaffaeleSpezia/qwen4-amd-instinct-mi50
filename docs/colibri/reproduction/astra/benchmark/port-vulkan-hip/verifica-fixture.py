import hashlib,json,re
from pathlib import Path
w=Path(__file__).resolve().parent
f=w/'fixture'
hashes=json.loads((f/'hashes.json').read_bytes())
for name in ('q4-q51','q4-q8','q5-q8'):
    for path in sorted(f.glob(name+'-*.log')):
        text=path.read_text()
        assert 'verified_distinct_staged=4' in text and 'slots_checked=30' in text
        rel=float(re.search('relative_L2=([0-9.e+-]+)',text)[1]); assert rel<2e-5
        assert hashes[path.stem+'.f32']==hashes[name+'-control.f32']
for k in (0,1):assert hashes['tile-'+str(k)+'.f32']==hashes['q4-q51-control.f32']
assert 'last ticket=3' in (f/'gtt.log').read_text()
assert 'payload_bytes=7372800' in (f/'q4-q51-service.log').read_text()
assert 'payload_bytes=14336000' in (f/'q4-q8-service.log').read_text()
assert 'payload_bytes=15974400' in (f/'q5-q8-service.log').read_text()
print('Three layouts, GTT A/B/A, tile order and gate/up staging verified.')

