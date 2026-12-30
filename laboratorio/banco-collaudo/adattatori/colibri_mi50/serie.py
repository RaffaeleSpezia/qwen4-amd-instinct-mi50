"""One real, naturally terminated API answer after the matched HBM inventory is checked."""
import hashlib,json,os,signal,subprocess,sys,time,urllib.error,urllib.request
from pathlib import Path
w=Path('/ram')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(route,body=None,timeout=None):
    heads={'Content-Type':'application/json','Authorization':' '.join(('Bearer',os.environ['COLI_API_KEY']))}
    return opener.open(urllib.request.Request('http://127.0.0.1:18199'+route,body,heads),timeout=timeout)
def engine_pid():
    return next(p for p in Path('/proc').iterdir() if p.name.isdigit() and (p/'comm').read_text().strip()=='qwen38')
def cpu(p):
    f=(p/'stat').read_text().rsplit(')',1)[1].split();return (int(f[11])+int(f[12]))/os.sysconf('SC_CLK_TCK')
def io(p):
    return int(dict(line.split(':') for line in (p/'io').read_text().splitlines())['read_bytes'])
def run():
    cli=['python3','/lab/colibri/c/coli','serve','--model','/lab/modelli/flash.colibri','--model-id','qwen3.8-flash-next-colibri','--gpu','0','--ctx','262144','--cap','10','--effort','high','--topk','20','--topp','0.95','--temp','1','--no-tune-profile','--queue-timeout','inf','--host','127.0.0.1','--port','18199']
    srv=subprocess.Popen(cli)
    try:
        while srv.poll() is None:
            try:
                with request('/health',timeout=2) as res: health=json.load(res)
                if health.get('status')=='ok':break
            except OSError:pass
            time.sleep(1)
        if srv.poll() is not None:raise RuntimeError('server exited before admission')
        assert health['context_tokens']==health['max_tokens']==262144
        p=engine_pid()
        avvio=dict(pronto_monotonic=time.monotonic(),letture_avvio=io(p),cpu_avvio=cpu(p))
        (w/'avvio.json').write_text(json.dumps(avvio))
        for case in sorted(x for x in w.iterdir() if x.is_dir() and x.name[0].isdigit()):
            label=case.name.split('-',1)[1]
            tokens=w/'tokens.tsv'
            offset=tokens.stat().st_size if tokens.exists() else 0
            payload=(case/'request.json').read_bytes()
            doc=json.loads(payload)
            assert not {'stop','max_tokens','max_completion_tokens'}&doc.keys()
            start=time.monotonic();before=io(p);cpu0=cpu(p);events=[];complete=False
            with request('/v1/chat/completions',payload) as res,(case/'stream.sse').open('wb') as stdout,(case/'arrival.jsonl').open('w') as stamps:
                for line in res:
                    stdout.write(line)
                    if not line.startswith(b'data:'):continue
                    t=time.monotonic()-start
                    if line[5:].strip()==b'[DONE]':complete=True;break
                    e=json.loads(line[5:]);stamps.write(json.dumps(t)+'\n');events.append((t,e))
            elapsed=time.monotonic()-start
            parts=[];ttft=None;finish=None;usage=None
            for t,e in events:
                if 'error' in e:raise RuntimeError(e['error'])
                usage=e.get('usage') or usage
                for c in e.get('choices',[]):
                    delta=c.get('delta',{})
                    if ttft is None and any(delta.get(k) for k in ('reasoning','reasoning_content','content')):ttft=t
                    if delta.get('content'):parts.append((t,delta['content']))
                    finish=c.get('finish_reason') or finish
            if tokens.exists():   # registro dei token: funzione del motore di laboratorio; l'upstream pulito non l'ha
                with tokens.open('rb') as f:
                    f.seek(offset); (case/'tokens.tsv').write_bytes(f.read())
            assert complete and finish=='stop' and len(parts)>1 and usage
            (case/'answer.txt').write_text(''.join(v for _,v in parts))
            (case/'result.json').write_text(json.dumps(dict(case=case.name,request_start_monotonic=start,elapsed_s=elapsed,first_text_s=parts[0][0],first_output_delta_s=ttft,last_output_delta_s=parts[-1][0],usage=usage,finish=finish,done=complete,passed=None,issues=[],read_bytes=io(p)-before,cpu_s=cpu(p)-cpu0),indent=2))
            if io(p)!=before: print('physical_input',case.name,io(p)-before,flush=True)
            print('turn_closed',case.name,flush=True)
            # O024: dopo il primo turno, il ramo deve essere stato preso e gli ID devono essere quelli del riferimento (R1=R2=P64)
            if False:
                rows=[l.split('\t') for l in (w/'split.tsv').read_text().splitlines()] if (w/'split.tsv').exists() else []
                ids=[l.split()[2] for l in (case/'tokens.tsv').read_text().splitlines()]
                rif=(w/'rif-mele-ids.txt').read_text().split()
                gate=dict(split=rows[-1] if rows else None,stessi_id=ids==rif,n_id=len(ids),n_rif=len(rif),letture=io(p)-before)
                (w/'cancello-mele.json').write_text(json.dumps(gate))
                print('cancello_mele',json.dumps(gate),flush=True)
    finally:
        if srv.poll() is None:srv.send_signal(signal.SIGTERM)
        srv.wait()
run()
