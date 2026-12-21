"""Read node and lab-engine NUMA counters without inspecting prompts or changing policy."""
import json,re,time
from pathlib import Path
w=Path(__file__).resolve().parent
p=w/'PORT-SUITE-02'
fields=('pgmigrate_success','numa_pages_migrated','pgscan_kswapd','pswpout','pgscan_direct')
with (p/'numa-observations.jsonl').open('x') as out:
    while not (p/'run.json').exists():
        vm=dict(row.split() for row in Path('/proc/vmstat').read_text().splitlines())
        d=dict(t=time.monotonic(),vm={k:int(vm[k]) for k in fields if k in vm},nodes={},engine={})
        for n in Path('/sys/devices/system/node').glob('node[0-9]'):
            vals={l.split()[2].strip(':'):int(l.split()[3]) for l in (n/'meminfo').read_text().splitlines()}
            d['nodes'][n.name]={k:vals[k] for k in ('MemFree','FilePages','Active(file)','Inactive(file)','AnonPages','Mapped','Mlocked','Shmem','Slab')}
        for proc in Path('/proc').glob('[0-9]*'):
            try:
                if (proc/'comm').read_text().strip()!='qwen38' or 'colibri' not in (proc/'mountinfo').read_text(): continue
                rows=(proc/'numa_maps').read_text().splitlines()
            except (OSError,ValueError):continue
            for line in rows:
                pages=dict((n,int(v)) for n,v in re.findall(r' (N\d+)=(\d+)',line))
                kind='model_file' if '.gguf' in line else 'device' if 'file=/dev/' in line else 'other_file' if ' file=' in line else 'anon'
                sizes=d['engine'].setdefault(kind,{})
                for k,v in pages.items():sizes[k]=sizes.get(k,0)+v*int(re.search(r'kernelpagesize_kB=(\d+)',line).group(1))
        print(json.dumps(d),file=out,flush=True)
        time.sleep(20)

