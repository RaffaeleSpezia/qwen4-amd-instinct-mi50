"""Inventory archived requests and exact routes. Usage: python3 inventario-turni.py A"""
import hashlib
import json
import struct
import sys
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_routes(file, expected_turn, usage):
    data = file.read_bytes()
    magic, turn, prefill = struct.unpack_from('<3I', data)
    assert (magic, turn, prefill) == (0x504d3430, expected_turn, usage['prompt_tokens'])
    offset = 12
    rows = 0
    anchors = []
    while offset < len(data):
        pos, kind, _ = struct.unpack_from('<IIQ', data, offset)
        assert pos == rows and kind in (0, 1, 2)
        assert max(struct.unpack_from('<480H', data, offset + 16)) < 1024
        if kind:
            anchors.append(pos + 1 - prefill)
        offset += 16 + 960 + {0: 0, 1: 23552, 2: 3072}[kind]
        rows += 1
    assert offset == len(data) and rows == prefill + usage['completion_tokens']
    return dict(sha256=digest(data), decode_rows=rows-prefill, prefill_rows=prefill,
                snapshots=len(anchors), horizons_with_future={
                    str(h):sum(0 <= p <= rows-prefill-h for p in anchors) for h in (8,32,128,512)})


def inventory(root):
    arms = {'A':'gate-off', 'B':'gate-cpu-gate-r1', 'C':'gate-shadow',
            'D':'gate-prefetch', 'E':'gate-m40-gate', 'calibration':'calibra-m40'}
    result = {}
    seen = set()
    for arm, suffix in arms.items():
        folder, = root.glob('*-stabile-' + suffix)
        cases = json.loads((folder/'serie.json').read_bytes())['cases']
        assert len(cases) == (4 if arm == 'calibration' else 8)
        out = {}
        for turn, case in enumerate(cases, 1):
            request = (folder/case/'request.json').read_bytes()
            messages = json.loads(request)['messages']
            roles = [m['role'] for m in messages]
            assert roles == ['user']
            result_json = json.loads((folder/case/'result.json').read_bytes())
            assert result_json['http'] == 200 and result_json['done'] and result_json['finish'] == 'stop'
            assert (folder/case/'answer.txt').stat().st_size and (folder/case/'stream.sse').stat().st_size
            trace = read_routes(folder/f'turn-{turn:03}.bin', turn, result_json['usage'])
            inputs = digest(request)
            seen.add(inputs)
            if arm not in ('A','calibration'):
                assert inputs == result['A'][case]['request_sha256']
            out[case] = dict(roles=roles, request_sha256=inputs, **trace)
        result[arm] = out
    assert len(seen) == 11 and set(result['A']).intersection(result['calibration']) == {'it-mele'}
    return dict(scope='Inventory only. Anchors with enough subsequent committed decode rows; windows overlap. No accuracy, timing or physical transition inferred.',
                requests=sum(map(len,result.values())), distinct_requests=len(seen), multi_turn=0, arms=result)


if __name__ == '__main__':
    print(json.dumps(inventory(Path(sys.argv[1])), indent=2))
