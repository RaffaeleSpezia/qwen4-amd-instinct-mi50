"""Evaluate the frozen, independently calibrated admission bounds on archived decode traces."""
import hashlib
from pathlib import Path
import sys

import numpy as np

from replay import BINS, CPU, NET, N, L, E, ROOT, SOURCES, band, delay_ns, read_suite, simulate
from tracce import json, load, sha
from verifica import summarize


def run(scores, calibration, out):
    fit = load(calibration)
    assert fit['bins'] == BINS.tolist()
    labels = [v['etichette_per_bin'] for v in fit['casi'].values() if v['finestre_complete']]
    train = [(np.array(x['osservazioni']), np.array(x['somma_domande_future'])) for x in labels]
    for model, key in [(CPU, 'cpu'), (NET, 'rete')]:
        lower, upper = band(train, model)
        assert np.array_equal(lower, fit['bande'][key]['lower']) and np.array_equal(upper, fit['bande'][key]['upper'])

    source = SOURCES[1]
    archive = ROOT/'evidenze'/source
    old = load(ROOT/'catalogo/m40-replay-ammissione.json')
    for file, digest in old['fonti'][source].items():
        assert sha(archive/file) == digest
    suite = read_suite(source, scores)
    evaluated = list(suite)[1:]
    calibration_prompts = {v['sha256_prompt'] for v in fit['casi'].values()}
    for name in evaluated:
        request = load(archive/name/'request.json')
        assert hashlib.sha256(request['messages'][0]['content'].encode()).hexdigest() not in calibration_prompts
    prior = np.zeros(N, np.int64)
    for layer, expert, count in np.loadtxt(archive/'scelti.usage', dtype=int):
        if 0 <= layer < L:
            prior[layer*E+expert] = count
    for layer in prior.reshape(L, E):
        layer[:] = np.where(layer, 1 + 31*layer//max(1, layer.max()), 0)
    fees = fit['score']
    overhead = {'off':0, 'attuale':0, 'cpu':fees['tempo_mappe_cpu_offline_us_p50'],
                'simmetrica':fees['worker_M40_storico_us_p50']}
    modes = list(overhead)
    delays = {'p50':delay_ns, 'p95':old['sensibilita_p95_ns']}
    result = dict(id='M40-REPLAY-BANDE-INDIPENDENTI', calibrazione_sha256=sha(calibration),
                  punteggi_sha256={f.name:sha(f) for f in scores.glob(source+'-*.npy')},
                  ritardi_ns=delays, tetto_copie_per_piano=2, overhead_us=overhead,
                  casi={}, aggregati={})
    for delay_name, latency in delays.items():
        by_case = result['casi'][delay_name] = {}
        for case in evaluated:
            ctx = suite[case]
            arms = by_case[case] = {}
            for mode in modes:
                stats, _ = simulate(ctx, mode, train, prior, overhead[mode], delay=latency, comparison_cap=2)
                assert stats.get('forecast_copies', 0) <= 2*stats.get('rank_updates', 0)
                assert stats['committed_tokens'] == ctx['native']
                arms[mode] = stats
            previous = (old['casi'] if delay_name=='p50' else old['sensibilita_p95'])[case]['off']
            assert arms['off']['unique_misses'] == previous['unique_misses']
        groups = result['aggregati'][delay_name] = {}
        for group, names in [('cinque', evaluated[:5]), ('inediti', evaluated[5:])]:
            groups[group] = {m:summarize([by_case[c][m] for c in names], [by_case[c]['off'] for c in names]) for m in modes}
            for mode in modes:
                stats = [by_case[c][mode] for c in names]
                confirmed = groups[group][mode]['token_confermati']
                demand = sum(r['host_weight_bytes'] for r in stats)/(2**20*confirmed)
                groups[group][mode]['MiB_logici_esperti_RAM_per_token'] = demand
                groups[group][mode]['MiB_logici_domanda_piu_promozioni_per_token'] = demand + groups[group][mode]['MiB_promozioni_totali_token']
            print(delay_name, group, {m:(v['miss_netti_evitati'],v['copie_predittive'],round(v['MiB_promozioni_totali_token'],2)) for m,v in groups[group].items()}, flush=True)
    out.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
