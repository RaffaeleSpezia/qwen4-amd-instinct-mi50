import bisect, importlib.util, itertools, json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
from statistics import median
profile, dest=sys.argv[1:]
out=Path(dest)
out.mkdir(exist_ok=False)
flash=profile=='flash'
port=18199 if flash else 18080
if flash:
    auth=(Path(__file__).resolve().parents[3]/'laboratorio-colibri-2026-12-19/lavoro/gateway.env').read_text().strip().partition('=')[2]
else:
    auth=(Path.home()/'ai-provider/config/api-key').read_text().strip()
headers={'Authorization':'Bearer '+auth, 'Content-Type':'application/json'}
client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def fetch(uri, data=None, target=port):
    return client.open(urllib.request.Request('http://127.0.0.1:'+str(target)+uri, json.dumps(data).encode() if data is not None else None, headers))
with fetch('/v1/models') as r:
    ids=[m['id'] for m in json.load(r)['data']]
model=ids[0] if flash else 'qwen4-35b-a3b-abliterated'
assert model in ids
payload={'model':model,'messages':[{'role':'user','content':'In officina ci sono 8 scatole contenenti 7 rondelle ciascuna. Ne vengono usate 9. Spiega il conto e indica quante rondelle restano.'}],'stream':True,'stream_options':{'include_usage':True}}
(out/'richiesta.json').write_text(json.dumps(payload,ensure_ascii=False))
def io_bytes():
    pid = int(subprocess.check_output(['pgrep','-n','-x','qwen38']))
    return int(re.search(r'^read_bytes: (\d+)', Path(f'/proc/{pid}/io').read_text(), re.M)[1])
before = io_bytes() if flash else None
t=time.monotonic()
events=[]
with (out/'stream.jsonl').open('w') as log, fetch('/v1/chat/completions',payload) as resp:
    for line in resp:
        now=time.monotonic()-t
        if not line.startswith(b'data:'): continue
        data=line[5:].strip()
        log.write(json.dumps([now,data.decode()],ensure_ascii=False)+'\n')
        if data==b'[DONE]':break
        events.append((now,json.loads(data)))
visible=[]; first=None; finish=None; usage=None; timings=None
for ts,e in events:
    if 'error' in e:raise RuntimeError('errore del motore nel flusso')
    usage=e.get('usage') or usage
    timings=e.get('timings') or timings
    for c in e.get('choices',[]):
        d=c.get('delta',{})
        if any(d.get(k) for k in ('reasoning','reasoning_content','content')) and first is None:first=ts
        if d.get('content'):visible.append((ts,d['content']))
        finish=c.get('finish_reason') or finish
txt=''.join(v for _,v in visible)
(out/'risposta.txt').write_text(txt)
result=dict(model=model,ttft_s=first,primo_visibile_s=visible[0][0] if visible else None,ultimo_visibile_s=visible[-1][0] if visible else None,finish=finish,usage=usage,timings=timings,corretto='47' in txt and finish=='stop')
if visible and not flash:
    def count(s):
        with fetch('/tokenize',{'content':s,'add_special':False},18081) as r:return len(json.load(r)['tokens'])
    result['intervalli_visibili']=count(txt)-count(visible[0][1])
    if len(visible)>1: result['tok_s_visibili']=result['intervalli_visibili']/(visible[-1][0]-visible[0][0])
if visible and flash:
    trace = subprocess.check_output(['docker','exec','colibri-flash-manuale','cat','/traccia/tokens.tsv'])
    (out/'tokens.tsv').write_bytes(trace)
    src=Path(__file__).resolve().parents[2]/'esperimenti/esperti-it/sintesi.py'
    spec=importlib.util.spec_from_file_location('sintesi',src)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    vocab,close=mod.byte_vocab()
    ids=[int(l.split()[2]) for l in trace.splitlines() if float(l.split()[0])>=t]
    pieces=[vocab[i] for i in ids[ids.index(close)+1:]]
    emitted=b''.join(pieces)
    assert emitted==txt.encode(), 'Confini del testo visibile incongruenti'
    first_bytes=len(visible[0][1].encode())
    intervals=len(pieces)-bisect.bisect_right(list(itertools.accumulate(map(len,pieces))),first_bytes)
    result.update(intervalli_visibili=intervals,tok_s_visibili=intervals/(visible[-1][0]-visible[0][0]),
                  read_bytes_motore_turno=io_bytes()-before)
(out/'risultato.json').write_text(json.dumps(result,indent=2))
print(result,flush=True)
