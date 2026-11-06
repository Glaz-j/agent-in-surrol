"""Publish immutable, file-backed evidence of the already completed one-Pi probe."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[3]
SETUP = Path(__file__).resolve().parent
SOURCE = SETUP / 'pi-memory-probe-02'
OUT = ROOT / 'results/environment/libero-pi-memory-probe-20261107'


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()


def main():
    summary = load(SOURCE / 'summary.json')
    samples = [json.loads(x) for x in (SOURCE / 'pi-load/samples.jsonl').read_text().splitlines()]
    windows = [json.loads(x) for x in (SOURCE / 'windows-samples.jsonl').read_text().splitlines()]
    recovery = load(SOURCE / 'pi-load/recovery.json')
    start = load(SOURCE / 'pi-load/guard-start.json')
    guard = load(SOURCE / 'pi-load/guard-result.json')
    cleanup = load(SOURCE / 'pi-load/cleanup.json')
    independent = load(SOURCE / 'post-cleanup-independent.json')
    initial = summary['admission']
    first_low = next(x for x in windows if x['time_unix'] >= start['time_unix']
                     and x['avail_phys_bytes'] < 1.5 * 2**30)
    assert summary['model_load_attempts'] == 1 and summary['status'] == 'probe_terminal'
    assert all(t['passed'] for t in summary['tests'])
    assert guard['reason'] == 'windows_physical_low' and guard['child_reaped']
    assert cleanup['owned_processes_gone'] and not independent['cgroup_exists']
    assert not independent['former_pids_still_present']
    assert len(samples) == 28 and len(recovery) == 30
    claim = load(SOURCE / 'model-launch-claim.json')
    for name, expected in claim['source_sha256'].items():
        assert sha((SOURCE / name).read_bytes()) == expected
    owner_observation = {
        'source': 'Tool execution session 4412 completion observed by operator',
        'windows_owner_exit_code': 1, 'exception_type': 'PermissionError', 'winerror': 5,
        'operation': 'os.replace(host-heartbeat.tmp, host-heartbeat.json)',
        'message': 'Access denied while publishing Windows heartbeat after model cleanup, near the end of recovery sampling; all saved recovery samples still had fresh Windows heartbeats.',
        'owner_final_result_file_present': (SOURCE / 'windows-owner-result.json').exists(),
        'exact_exception_time_not_recorded': True,
        'last_successful_windows_sample_time': windows[-1]['time_unix'],
        'cleanup_time': cleanup['time_unix'],
        'last_successful_windows_sample_seconds_after_cleanup': windows[-1]['time_unix']-cleanup['time_unix'],
        'limitations': 'The raw Windows traceback was returned by the tool, not saved by that owner. This is an explicit operator observation, not a fabricated original process log.'}
    with (SOURCE / 'operator-observation.json').open('x', encoding='utf-8') as f:
        f.write(canonical(owner_observation).decode())
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / '.gitattributes').write_bytes(b'* -text\n')
    evidence = {}
    excluded_parts = {'home', 'openpi', 'cache', 'torchinductor', 'triton'}
    for source_dir, prefix in [(SETUP / 'pi-memory-probe-01', 'guard-initial-throttled'),
                               (SOURCE, 'probe'), (SETUP / 'memory-feasibility', 'plan')]:
        for path in sorted(source_dir.rglob('*')):
            relative = path.relative_to(source_dir)
            if not path.is_file() or excluded_parts.intersection(relative.parts): continue
            if path.suffix not in {'.json', '.jsonl', '.py', '.log', '.txt', '.md'}: continue
            destination = OUT / prefix / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            raw = path.read_bytes()
            with destination.open('xb') as f: f.write(raw)
            assert destination.read_bytes() == path.read_bytes()
            evidence[destination.relative_to(OUT).as_posix()] = {'sha256': sha(raw), 'bytes': len(raw)}
    report = {
        'schema': 'pyrua-libero-pi-memory-probe-report-v1',
        'status': 'resource_protection_stop_before_health',
        'is_benchmark': False, 'native_model_initialized': False,
        'model_load_attempts': 1, 'same_config_retries': 0, 'different_config_retries': 0,
        'sam_loads': 0, 'simulator_starts': 0, 'vla_predictions': 0, 'model_api_calls': 0,
        'native_command': summary['probe']['native_command'],
        'admission': initial, 'admission_rejection_reasons': summary['admission_rejection_reasons'],
        'limits': {'timeout_s': 600, 'memory_high_bytes': 7 * 2**30,
            'memory_max_bytes': int(9.5 * 2**30), 'memory_swap_max_bytes': int(6.5 * 2**30),
            'windows_stop_physical_bytes': int(1.5 * 2**30), 'windows_stop_commit_bytes': 4 * 2**30,
            'wsl_stop_available_bytes': 2**30, 'wsl_stop_swap_free_bytes': int(1.5 * 2**30),
            'gpu_stop_free_bytes': 768 * 2**20, 'heartbeat_timeout_s': 5,
            'windows_sample_interval_target_s': 0.5},
        'guard_tests': summary['tests'],
        'initial_guard_validation': {'model_loads': 0, 'passed': False,
            'reason': '48-MiB MemoryHigh throttled the synthetic allocator below 64-MiB max; no OOM within 22 seconds, so no Pi launch. Preserved, then only synthetic test corrected to high=max64MiB.'},
        'timing': {'guard_start_unix': start['time_unix'], 'first_windows_below_threshold_unix': first_low['time_unix'],
            'child_reaped_unix': guard['time_unix'], 'cleanup_complete_unix': cleanup['time_unix'],
            'native_child_guard_wall_s': guard['wall_s'],
            'first_low_sample_to_reap_s': guard['time_unix'] - first_low['time_unix'],
            'whole_probe_including_cleanup_recovery_s': summary['probe']['elapsed_total_s']},
        'measured': {
            'load_samples': len(samples), 'recovery_samples': len(recovery), 'windows_samples': len(windows),
            'cgroup_observed_peak_bytes': max(max(int(x['cgroup'].get('memory.peak') or 0) for x in samples), int(load(SOURCE / 'pi-load/pre-cleanup.json')['cgroup'].get('memory.peak') or 0)),
            'cgroup_regular_sample_peak_bytes': max(int(x['cgroup'].get('memory.peak') or 0) for x in samples),
            'main_native_process_rss_peak_kib': max(int(x['cgroup']['processes'].get(str(start['child_pid']), {}).get('VmRSS', '0 kB').split()[0]) for x in samples),
            'max_processes_in_owned_cgroup': max(len(x['cgroup']['processes']) for x in samples),
            'windows_min_physical_during_load_bytes': min(x['avail_phys_bytes'] for x in windows if start['time_unix'] <= x['time_unix'] <= guard['time_unix']),
            'wsl_min_available_during_load_bytes': min(x['wsl_bytes']['MemAvailable'] for x in samples),
            'wsl_max_swap_used_during_load_bytes': max(x['wsl_bytes']['SwapTotal']-x['wsl_bytes']['SwapFree'] for x in samples),
            'gpu_peak_global_used_during_load_bytes': max(x['gpu_bytes']['used'] for x in samples),
            'gpu_min_global_free_during_load_bytes': min(x['gpu_bytes']['free'] for x in samples),
            'max_windows_heartbeat_age_load_s': max(x['time_unix']-x['windows']['time_unix'] for x in samples),
            'max_windows_heartbeat_age_recovery_s': max(x['time_unix']-x['windows']['time_unix'] for x in recovery),
            'full_native_load_peak_measured': False,
            'final_recovery_sample': recovery[-1]},
        'stop': {'reason': guard['reason'], 'child_exit_code': guard['child_exit_code'],
            'model_cgroup_memory_events': guard['cgroup_memory_events'], 'health_reached': False,
            'health_response': None},
        'cleanup': {'owned_processes_gone': cleanup['owned_processes_gone'],
            'port_closed': summary['probe']['port_closed'],
            'gpu_recovered_within_512MiB': summary['probe']['gpu_recovered_within_512MiB'],
            'independent_check': independent},
        'windows_owner_finalization_error': owner_observation,
        'interpretation': 'The one native initialization was stopped by the predefined Windows physical-memory guard. No model-health or complete CPU/VRAM peak was reached; this is not a policy failure or proof of impossibility on a less occupied or larger host.',
        'limitations': [
            'The observed 3.34-GiB cgroup peak is a cut-short initialization measurement, not Pi full-load peak.',
            'Up to 15 Python processes were present; their roles/cmdlines were not recorded. RSS values share pages and must not be summed as private memory.',
            'GPU readings are global, not exact per-model allocations. The model did not reach health.',
            'The Windows owner exited 1 during final heartbeat publication; Linux terminal/recovery records exist and all recorded Windows samples were fresh. This infrastructure defect must be fixed and retested before another probe.',
            'Weights were not modified and no backend/dtype fallback or model retry was attempted. Full weight provenance/key compatibility and inference remain unverified.'],
        'evidence_sha256': sha(canonical(evidence)), 'evidence_files': evidence}
    (OUT / 'report.json').write_bytes(canonical(report))
    (OUT / 'evidence-index.json').write_bytes(canonical(evidence))
    (OUT / 'publish-script.py').write_bytes(Path(__file__).read_bytes())
    print(json.dumps({'report': str(OUT / 'report.json'), 'sha256': sha((OUT / 'report.json').read_bytes()),
        'files': len(evidence), 'evidence_bytes': sum(x['bytes'] for x in evidence.values()),
        'heartbeat_max_load_s': report['measured']['max_windows_heartbeat_age_load_s'],
        'heartbeat_max_recovery_s': report['measured']['max_windows_heartbeat_age_recovery_s']}))


if __name__ == '__main__':
    main()
