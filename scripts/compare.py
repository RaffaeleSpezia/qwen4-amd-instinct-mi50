"""Screen hardware placements and replay the baseline workloads on viable profiles."""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
from provider import save_json

parser = argparse.ArgumentParser()
parser.add_argument('--quant', choices=['UD-Q5_K_XL', 'UD-Q4_K_M'], default='UD-Q5_K_XL')
parser.add_argument('--resume', action='store_true', help='Keep previous trials and run missing configurations')
parser.add_argument('--rocm633', action='store_true', help='Compare placements with the matching gfx906 ROCm stack')
parser.add_argument('--q4-decision', type=Path, metavar='ROCM_RUN',
                    help='Keep the existing Q4 result and run one Vulkan comparison')
options = parser.parse_args()
QUANT = options.quant
variant = 'q4' if QUANT == 'UD-Q4_K_M' else 'q5'
download_unit = f'qwen4-download-{variant}.service'
MANIFEST = ROOT / f'download-{QUANT}.json'
SUMMARY = ROOT / ('comparison-q4.json' if variant == 'q4' else 'comparison.json')
RUNS = ROOT / 'runs'
summary = {'quant': QUANT, 'status': 'waiting_for_verified_weights', 'runs': []}
if options.resume:
    summary = json.loads(SUMMARY.read_text())
    if summary['quant'] != QUANT:
        raise ValueError(f'Unexpected quantization in {SUMMARY}')


def publish(status):
    summary['status'] = status
    save_json(SUMMARY, summary)
    print(status, flush=True)


def wait_for_weights():
    while True:
        if MANIFEST.exists() and json.loads(MANIFEST.read_text()).get('complete'):
            return
        if subprocess.run(['systemctl', '--user', 'is-active', '--quiet',
                           download_unit]).returncode:
            if MANIFEST.exists() and json.loads(MANIFEST.read_text()).get('complete'):
                return
            raise RuntimeError(f'Download stopped before verification. Inspect {download_unit}.')
        time.sleep(20)


def wait_for_gpu():
    key = (ROOT.parents[1] / 'config/api-key').read_text().strip()
    with httpx.Client(timeout=None, trust_env=False) as client:
        while True:
            state = client.get('http://127.0.0.1:18080/internal/mi50',
                               headers={'Authorization': 'Bearer ' + key}).raise_for_status().json()
            if not any(state.get(k) for k in ('requests', 'waiting', 'switching', 'pid')) and not list(Path('/sys/class/kfd/kfd/proc').iterdir()):
                return
            time.sleep(15)


def probe(label, args, screening):
    if options.resume:
        for row in summary['runs']:
            if (row['profile'], row['args'], row['screening']) == (label, args, screening):
                return row
    while True:
        wait_for_gpu()
        publish(('screening ' if screening else 'validating ') + label)
        before = set(RUNS.glob(f'*-qwen4-{QUANT}-*'))
        cmd = [sys.executable, str(ROOT / 'probe.py'), '--quant', QUANT, *args]
        if screening:
            cmd.append('--screen')
        exit_code = subprocess.run(cmd).returncode
        created = set(RUNS.glob(f'*-qwen4-{QUANT}-*')) - before
        if len(created) != 1:
            raise RuntimeError(f'Ambiguous result directory for {label}: {created}')
        directory = created.pop()
        data = json.loads((directory / 'result.json').read_text())
        if data['status'] != 'production_busy':
            break
    return record_run(label, args, screening, directory, data, exit_code)


def record_run(label, args, screening, directory, data, exit_code):
    row = {'profile': label, 'args': args, 'screening': screening, 'path': str(directory),
           'status': data['status'], 'exit_code': exit_code, 'tests': []}
    for test in data['tests']:
        timings = test.get('timings') or {}
        content = json.loads((directory / (test['task'] + '-message.json')).read_text())['content']
        row['tests'].append({'task': test['task'], 'elapsed_s': test['elapsed_s'], 'first_content_s': test.get('first_content_s'), 'gen_tok_s': timings.get('predicted_per_second'),
                             'prefill_tok_s': timings.get('prompt_per_second'), 'generated': timings.get('predicted_n'),
                             'finish': test['finish_reasons'], 'visible_answer': bool(content.strip()),
                             'screen_number_present': bool(re.search(r'\b278\b', content)) if screening else None,
                             'retrieval': test.get('needle_found')})
    summary['runs'].append(row)
    save_json(SUMMARY, summary)
    return row


def screen_speed(row):
    if row['exit_code'] or not row['tests']:
        return 0
    test = row['tests'][0]
    return (test['gen_tok_s'] or 0) if test['finish'] == ['stop'] and test['screen_number_present'] else 0


def compare_rocm633():
    if not options.resume:
        raise ValueError('Use --resume to preserve existing results')
    if not (ROOT / 'build-74e7f44/hip633.ready').is_file():
        raise RuntimeError('The matched ROCm 6.3.3 runtime is not ready')
    if (ROOT / 'build-74e7f44/vulkan.ready').is_file():
        screen_vk_system_memory()
    common = ['--runtime', 'mi50-rocm633']
    checks = [
        ('rocm633-kv-ram', ['--profile', 'host-kv', '--ubatch', '128']),
        ('rocm633-split', ['--profile', 'split', '--gpu-layers', '24', '--host-expert-layers', '30', '--ubatch', '128']),
        ('rocm633-experts-ram', ['--profile', 'cpu-experts', '--ubatch', '16', '--host-mmproj']),
        ('rocm633-managed', ['--profile', 'gpu', '--managed-memory', '--ubatch', '16', '--host-mmproj']),
    ]
    for label, args in checks:
        row = probe(label, common + args, True)
        if screen_speed(row) > 10:
            probe(label, common + args, False)
    finish_comparison([r for r in summary['runs'] if r['screening']])


def screen_vk_system_memory():
    return probe('vulkan-gpu-system-memory', ['--profile', 'gpu', '--runtime', 'mi50-vulkan',
                 '--vk-system-memory', '--host-mmproj', '--ubatch', '32'], True)


def q4_decision():
    if not options.resume or variant != 'q4':
        raise ValueError('The single comparison requires Q4 with --resume')
    directory = options.q4_decision.resolve()
    if directory.parent != RUNS or not directory.name.endswith('-qwen4-UD-Q4_K_M-host-kv'):
        raise ValueError(f'Unexpected ROCm reference directory: {directory}')
    reference = json.loads((directory / 'result.json').read_text())
    if reference['status'] != 'completed_pending_quality_review':
        raise RuntimeError(f'ROCm reference not complete: {reference["status"]}')
    if not any(r['path'] == str(directory) for r in summary['runs']):
        record_run('kv-ram-ubatch1', ['--profile', 'host-kv', '--ubatch', '1'], True, directory, reference, 0)
    row = screen_vk_system_memory()
    summary['decision_screen_tok_s'] = screen_speed(row) or None
    summary.pop('vulkan_build_error_log', None)
    publish('q4_single_comparison_above_minimum' if screen_speed(row) > 10 else 'q4_single_comparison_no_candidate')


def main():
    publish('waiting_for_verified_weights')
    wait_for_weights()
    build = ROOT / 'build-74e7f44'
    publish('waiting_for_qwen4_compatible_runtime')
    while not (build / 'hip.ready').exists():
        if (build / 'hip.failed').exists():
            raise RuntimeError('The Qwen4 HIP build failed; see build-74e7f44/hip.log')
        time.sleep(10)
    if variant == 'q4':
        publish('waiting_for_q5_gpu_trials')
        while subprocess.run(['systemctl', '--user', 'is-active', '--quiet', 'qwen4-compare-q5.service']).returncode == 0:
            time.sleep(20)
    profiles = [
        ('experts-ram', ['--profile', 'cpu-experts']),
        ('cache-1GiB', ['--profile', 'gpu-cache', '--cache-mib', '1024']),
        ('cache-2GiB-numa0', ['--profile', 'gpu-cache-numa0', '--cache-mib', '2048']),
        ('cache-2GiB-numa0-cpu50', ['--profile', 'gpu-cache-numa0', '--cache-mib', '2048', '--cpu-share', '0.5']),
        ('layers-split', ['--profile', 'split', '--gpu-layers', '24', '--host-expert-layers', '30']),
        ('kv-ram', ['--profile', 'host-kv']),
    ]
    measured = []
    if (build / 'vulkan.ready').is_file():
        measured.append(screen_vk_system_memory())
    for label, args in profiles:
        args = [*args, '--ubatch', '128']
        measured.append(probe(label, args, True))
    if not any(screen_speed(row) for row in measured if '--runtime' not in row['args']):
        # Reduce temporary graph buffers while keeping the full FP16 KV cache.
        measured.append(probe('experts-ram-ubatch16', ['--profile', 'cpu-experts', '--ubatch', '16'], True))
        if not screen_speed(measured[-1]):
            # Single-token microbatches exercise the decode kernels during prefill as well.
            measured.append(probe('kv-ram-ubatch1', ['--profile', 'host-kv', '--ubatch', '1'], True))
    best_hip = max((row for row in measured if '--runtime' not in row['args']), key=screen_speed)
    best = max(measured, key=screen_speed)
    if screen_speed(best):
        measured.append(probe(best['profile'] + '-mtp', [*best['args'], '--mtp'], True))
    if not (build / 'vulkan.ready').exists() and not (build / 'vulkan.failed').exists():
        publish('building_qwen4_vulkan_for_comparison')
        subprocess.run(['/bin/bash', str(build / 'build-vulkan.sh')])
    if (build / 'vulkan.ready').exists():
        summary.pop('vulkan_build_error_log', None)
        vk_args = best_hip['args'] if screen_speed(best_hip) else [*profiles[1][1], '--ubatch', '128']
        measured.append(probe('same-placement-vulkan', [*vk_args, '--runtime', 'mi50-vulkan'], True))
        if '--no-kv-offload' not in vk_args and 'host-kv' not in vk_args:
            measured.append(probe('kv-ram-vulkan', [*profiles[-1][1], '--ubatch', '128', '--runtime', 'mi50-vulkan'], True))
    else:
        summary['vulkan_build_error_log'] = str(build / 'vulkan.log')
    if max(map(screen_speed, measured)) < 20:
        measured.append(probe('kv-ram-partial-experts', ['--profile', 'host-kv', '--host-expert-layers', '12', '--ubatch', '64'], True))
    finish_comparison(measured)


def finish_comparison(measured):
    eligible = []
    for row in sorted(measured, key=screen_speed, reverse=True):
        if screen_speed(row) <= 10:
            continue
        trial = next((r for r in summary['runs'] if not r['screening'] and
                      r['profile'] == row['profile'] and r['args'] == row['args']), None)
        if trial is None:
            trial = probe(row['profile'], row['args'], False)
        if not trial['exit_code'] and len(trial['tests']) == 2 and all(
                t['finish'] == ['stop'] and t['visible_answer'] and (t['gen_tok_s'] or 0) > 10
                for t in trial['tests']) and trial['tests'][1]['retrieval']:
            eligible.append(trial)
    if eligible:
        # Rank by the slower of the coding and occupied-context decode speeds.
        best = max(eligible, key=lambda x: min(t['gen_tok_s'] for t in x['tests']))
        summary['candidate_for_quality_review'] = best['path']
        publish('completed_candidate_pending_quality_review')
    elif any(not row['exit_code'] for row in measured):
        publish('completed_no_validated_profile_above_threshold')
    else:
        publish('no_profile_completed_inspect_runtime_logs')


if __name__ == '__main__':
    try:
        if options.q4_decision:
            q4_decision()
        elif options.rocm633:
            compare_rocm633()
        else:
            main()
    except Exception as exc:
        summary['error'] = repr(exc)
        publish('failed')
        raise
