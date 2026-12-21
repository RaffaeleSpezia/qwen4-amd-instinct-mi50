"""Recompute the paired QSA evidence from native outputs and profiler windows."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('control',type=Path);p.add_argument('candidate',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
def read(d,n):return json.loads((d/n).read_bytes())
def sha(d,n):return hashlib.sha256((d/n).read_bytes()).hexdigest()
def ids(d):return [int(line.split()[2]) for line in (d/'tokens.tsv').read_text().splitlines()]
v=[read(d,'velocita.json') for d in (a.control,a.candidate)]
r=[read(d,'result.json') for d in (a.control,a.candidate)]
pr=[read(d,'profile-turn.json') for d in (a.control,a.candidate)]
assert all(x['bytes_verified'] and x['engine_physical_read_bytes']==0 for x in v)
assert r[0]['usage']['prompt_tokens']==r[1]['usage']['prompt_tokens']
x,y=ids(a.control),ids(a.candidate);idx=next((i for i,(l,h) in enumerate(zip(x,y)) if l!=h),None)
changed=pr[1]['kernel_count'].get('qsa_cooperative',0)>0
assert changed, 'Cooperative path not observed'
equal_input=sha(a.control,'request.json')==sha(a.candidate,'request.json')
equal_mask=sha(a.control,'residenza.bin')==sha(a.candidate,'residenza.bin')
assert equal_input and equal_mask
qref=pr[0]['kernel_ms_per_visible_interval'].get('qsa_key_scoring',0)
qcand=pr[1]['kernel_ms_per_visible_interval'].get('qsa_key_scoring',0)+pr[1]['kernel_ms_per_visible_interval'].get('qsa_cooperative',0)
out=dict(same_request=equal_input,same_mask=equal_mask,same_answer=sha(a.control,'answer.txt')==sha(a.candidate,'answer.txt'),same_all_generated_token_ids=x==y,first_different_generated_id_index=idx,native_output_counts=[len(x),len(y)],visible_native_tok_s=[g['visible_native_tok_s'] for g in v],visible_improvement_percent=100*(v[1]['visible_native_tok_s']/v[0]['visible_native_tok_s']-1),ttft_s=[g['ttft_s'] for g in v],first_visible_s=[g['first_visible_s'] for g in v],total_s=[g['elapsed_s'] for g in v],engine_decode_s=[g['engine_decode_all_intervals_s'] for g in v],qsa_scoring_ms_per_visible_interval=[qref,qcand],observed_cooperative_kernel_calls=pr[1]['kernel_count']['qsa_cooperative'],stage_ms_per_visible_interval=[g['kernel_ms_per_visible_interval']['expert_staging'] for g in pr],scope='One source-grounding question per profiled process; no five-prompt distribution. Shutdown occurs after the measured response.')
a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
