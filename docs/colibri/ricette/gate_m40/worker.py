"""Plan same-class exchanges off the inference thread, reading confirmed rows from tmpfs."""
import json
from pathlib import Path
import socket
import struct
import sys
import time
import numpy as np
import torch

root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root.parent/'esperimenti/m40-periodica'))
import rete
import importlib.util
spec = importlib.util.spec_from_file_location('periodic_worker', root.parent/'esperimenti/m40-periodica/worker.py')
# The archived worker reads its tmpfs path from argv and otherwise only defines functions.
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
sys.path.insert(0,str(root/'ricette/replay_m40'))
from punteggi import counts_add, mixtures

L,E,K,D=48,512,10,2560
N=L*E


class CpuRank:
    def __init__(self):
        self.maps=np.zeros((9,L,E), dtype=np.float32)
        self.loss=np.zeros(6)
        self.previous=None
        self.observed=[]

    def add(self, rows, prompt):
        ids=np.asarray(rows, dtype=np.int32)&511
        counts_add(self.maps,ids,prompt)
        if not prompt:
            self.observed.extend(ids)

    def scores(self, hidden, position):
        assert not hidden
        if self.previous is not None:
            rows=np.stack(self.observed)
            probabilities=self.previous[:,np.arange(L)[None,:,None],rows]
            self.loss=.75*self.loss+.25*(-np.log(probabilities.clip(1e-12)).mean((1,2,3)))
        self.observed.clear()
        parts=mixtures(self.maps)
        weights=np.exp(-(self.loss-self.loss.min())*2)
        weights/=weights.sum()
        self.previous=parts
        return torch.from_numpy(np.einsum('c,cle->le',weights,parts).astype('f').ravel())


class M40Rank(legacy.Counts):
    def scores(self, hidden, position):
        x=torch.from_numpy(np.frombuffer(hidden,'<f4').copy()).cuda()
        return rete.forward(self.maps,x,position).mean(0).flatten()


class Gate:
    def __init__(self, fit, key):
        self.device='cuda' if key=='rete' else 'cpu'
        def floats(values):
            return torch.tensor(values,dtype=torch.float32,device=self.device)
        self.bins=floats(fit['bins'])
        self.lower=floats(fit['bande'][key]['lower'])
        self.upper=floats(fit['bande'][key]['upper'])
        self.fee=fit['score']['worker_M40_storico_us_p50' if key=='rete' else 'tempo_mappe_cpu_offline_us_p50']
        costs=json.loads((root/'catalogo/replay-costo-miss.json').read_bytes())['misure']
        keys=['q5-q8' if l==2 else 'q4-q8' if l in (4,30,46,47) else 'q4-q51' for l in range(L)]
        self.groups=[]
        for kind in sorted(set(keys)):
            ids=np.flatnonzero(np.repeat(np.array(keys)==kind,E))
            self.groups.append((torch.from_numpy(ids).to(self.device),costs[kind]['min_us_per_miss'],
                                costs[kind]['byte']*1e6/(6.57*2**30)))
        self.shifts=torch.arange(8,dtype=torch.int32,device=self.device)
        self.previous=None
        self.previous_position=-1000

    def shortlist(self, scores, cold, position):
        bitmap=torch.from_numpy(np.frombuffer(cold,'u1').copy()).to(self.device)
        missing=((bitmap.int()[:,None]>>self.shifts)&1).bool().flatten()
        buckets=torch.bucketize(scores,self.bins)
        low=self.lower[buckets]; high=self.upper[buckets]
        choices=[]
        for ids,miss_us,copy_us in self.groups:
            # Descending candidate utility and ascending victim liability with
            # stable ID ties. The live tier rechecks recency and ownership.
            mask=missing[ids]
            c_order=torch.argsort(low[ids].masked_fill(~mask,-torch.inf),descending=True,stable=True)[:16]
            v_order=torch.argsort(high[ids].masked_fill(mask,torch.inf),stable=True)[:16]
            c=ids[c_order]; v=ids[v_order]
            gain=(low[c]-high[v])*miss_us-copy_us
            valid=mask[c_order] & ~mask[v_order] & (gain>.2*copy_us)
            gain=gain.masked_fill(~valid,-torch.inf)
            choices.append(torch.stack((c.float(),v.float(),gain),dim=1))
        choices=torch.cat(choices)
        ix=torch.argsort(choices[:,2],descending=True,stable=True)
        # One small readback. The probabilities of all experts stay on the Tesla.
        compact=choices[ix].cpu().numpy()
        pairs=[(int(c),int(v),float(g)) for c,v,g in compact if np.isfinite(g)]
        # Every optional move must repay the full calibrated worker cost on its
        # own: live revalidation may reject all other suggestions in this plan.
        pairs=[p for p in pairs if p[2]>self.fee]
        signature={p[:2] for p in pairs[:8]}
        if self.previous == signature == set():
            return None
        if self.previous is not None and position-self.previous_position<32 and len(signature^self.previous)<2:
            return None
        self.previous=signature
        self.previous_position=position
        return pairs


def record(stream):
    offset=stream.tell()
    header=stream.read(16)
    if len(header)<16:
        stream.seek(offset)
        return
    pos,kind,stamp=struct.unpack('<IIQ',header)
    assert kind in (0,1,2)
    hidden_bytes=2*D*4 if kind==1 else 0
    size=L*K*2+hidden_bytes+(3072 if kind else 0)
    body=stream.read(size)
    if len(body)<size:
        stream.seek(offset)
        return
    return pos,stamp,np.frombuffer(body,'<u2',L*K).reshape(L,K),body[960:960+hidden_bytes],body[960+hidden_bytes:]


def main(ram, mode, fit_path):
    torch.set_num_threads(1)
    assert mode in ('cpu-gate','m40-gate')
    neural=mode=='m40-gate'
    fit=json.loads(fit_path.read_bytes())
    checks={}
    if neural:
        rete.load()
        checks=legacy.check_exporter()
    gate=Gate(fit,'rete' if neural else 'cpu')
    make_rank=M40Rank if neural else CpuRank
    synthetic=make_rank()
    synthetic.add(np.zeros((1,L,K),dtype=np.int16),True)
    h0=bytes(2*D*4) if neural else b''
    scores=synthetic.scores(h0,0)
    assert gate.shortlist(scores,bytes(3072),0)==[]
    checks.update(mode=mode,horizon=fit['orizzonte_token'],single_move_fee_us=gate.fee)
    (ram/'ready.json').write_text(json.dumps(checks))
    with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM|socket.SOCK_NONBLOCK) as client,(ram/'pairs.jsonl').open('x',buffering=1) as log:
        epoch=0
        while not (ram/'stop').exists():
            path=ram/f'turn-{epoch+1:03}.bin'
            if not path.exists() or path.stat().st_size<12:
                time.sleep(.005)
                continue
            epoch+=1
            with path.open('rb',buffering=0) as stream:
                magic,tr,nprompt=struct.unpack('<3I',stream.read(12))
                assert (magic,tr)==(0x504d3430,epoch)
                rank=make_rank()
                gate.previous=None;gate.previous_position=-1000
                rows=[];index=0
                while True:
                    row=record(stream)
                    if row is None:
                        if (ram/'stop').exists() or (ram/f'turn-{epoch+1:03}.bin').exists():
                            break
                        time.sleep(.003)
                        continue
                    pos,stamp,ids,hidden,cold=row
                    assert pos==index and np.all(ids<(1536 if pos<nprompt else 1024))
                    index+=1;rows.append(ids)
                    start=time.monotonic_ns()
                    if len(rows)>=128 or index==nprompt or cold:
                        rank.add(rows,pos<nprompt);rows=[]
                    if not cold:
                        continue
                    assert bool(hidden)==neural
                    position=index-nprompt
                    pairs=gate.shortlist(rank.scores(hidden,position),cold,position)
                    ready=time.monotonic_ns();sent=False
                    if pairs is not None and epoch>1:
                        payload=struct.pack('<3I',epoch,position,len(pairs))+b''.join(struct.pack('<IIf',*pair) for pair in pairs)
                        try:
                            client.sendto(payload,str(ram/'plans.sock'))
                            sent=True
                        except (OSError,BlockingIOError):
                            pass
                    log.write(json.dumps(dict(epoch=epoch,pos=position,source_ns=stamp,ready_ns=ready,compute_us=(ready-start)/1000,
                                              sent=sent,pairs=pairs,hidden_bytes=len(hidden)))+'\n')


if __name__=='__main__':
    with torch.inference_mode():
        main(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
