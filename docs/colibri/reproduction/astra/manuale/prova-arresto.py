import json,subprocess as sp,time,urllib.request
from pathlib import Path
here=Path(__file__).resolve().parent
key=(here.parents[2]/'laboratorio-colibri-2026-12-19/lavoro/gateway.env').read_text().strip().partition('=')[2]
out=here/'arresto-attivo'
out.mkdir()
payload={'messages':[{'role':'user','content':'Il registro del coro contiene solo questa frase: «Prova venerdì alle 19 nella sala verde». Riporta data, ora e luogo. Il registro specifica se la sede è cambiata?'}],'stream':True}
(out/'richiesta.json').write_text(json.dumps(payload,ensure_ascii=False))
with (out/'richiesta.json').open('rb') as req,(out/'risposta.sse').open('wb') as log:
    proc=sp.Popen([here/'mi50-profili','flash','chat'],stdin=req,stdout=log)
    while proc.poll() is None:
        with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:18199/health',headers={'Authorization':'Bearer '+key}),timeout=3) as r:
            h=json.load(r)
        if h['scheduler']['active']==1 and h['scheduler']['admitted']==2 and h['scheduler']['queued']==0:break
        time.sleep(.1)
    else:raise SystemExit('Richiesta finita prima della verifica.')
    t=time.monotonic()
    q=sp.run([here/'mi50-profili','qwen4','start'],input=b'{}',capture_output=True)
    assert q.returncode!=0 and 'Flash sta usando' in q.stderr.decode()
    drain=sp.Popen([here/'mi50-profili','flash','stop'],stdout=sp.PIPE)
    assert proc.wait()==0
    received=time.monotonic()
    assert drain.wait()==0
    done=time.monotonic()
    detail={'richieste_attive_all_arresto':h['scheduler']['active'],'accodate':h['scheduler']['queued'],'qwen4_rifiutato':True,'risposta_completata_dopo_stop_s':received-t,'rilascio_dopo_stop_s':done-t}
events=[l[5:].strip() for l in (out/'risposta.sse').read_bytes().splitlines() if l.startswith(b'data:')]
assert events[-1]==b'[DONE]'
frames=[json.loads(line) for line in events[:-1]]
text=''.join(c['delta'].get('content','') or '' for e in frames for c in e.get('choices',[]))
assert text.strip() and any(c.get('finish_reason')=='stop' for e in frames for c in e.get('choices',[]))
(out/'risposta.txt').write_text(text)
(out/'esito.json').write_text(json.dumps(detail,indent=2))
print(detail,flush=True)
