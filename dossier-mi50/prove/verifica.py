"""Controlli sui due archivi Q51 già estratti. Richiede solo Python 3."""
import json, math, statistics
from pathlib import Path
root = Path(__file__).resolve().parent
def read(name):
    return json.loads((root / (name + '.json')).read_text(encoding='utf-8'))

data, suite, builds = map(read, ['misure','suite','build'])
assert set(data) == set(read('richieste')) == set(suite['same_ids_including_reasoning'])
for key in ('weights','weights_revision','tokenizer_sha256','image'):
    assert builds['base'][key] == builds['wave'][key]
for key in ('binario','shader_gu','mappa'):
    assert builds['base']['shaders'][key] == builds['wave']['shaders'][key]
assert builds['base']['shaders']['shader'] != builds['wave']['shaders']['shader']
for case, runs in data.items():
    same = runs['base']['ids_sha256'] == runs['wave']['ids_sha256']
    assert same == suite['same_ids_including_reasoning'][case]
for tag, arm in [('base','control'), ('wave','trial')]:
    speeds, durations, counts, passed = [], [], [], 0
    for case, row in suite[arm]['rows'].items():
        run = data[case][tag]
        t = run['timing']
        assert t['bytes_verified'] and t['intervals'] == t['visible_tokens'] - 1
        assert run['answer_sha256'] == row['answer_sha256']
        speed = t['intervals']/t['visible_s']
        assert math.isclose(speed, row['visible_tps'])
        assert run['quality']['passed'] == row['fidelity']
        passed += int(row['fidelity'])
        speeds.append(speed)
        counts.append(t['intervals'])
        durations.append(t['visible_s'])
    assert len(speeds) == 5
    print(tag, 'mediana, minimo, aggregata, fedeli', round(statistics.median(speeds),2),
          round(min(speeds),2), round(sum(counts)/sum(durations),2), passed)
