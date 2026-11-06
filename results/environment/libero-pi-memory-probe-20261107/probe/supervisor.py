"""One approved native Pi-only bounded load. Tests guards before admission."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
ENV = Path('/home/robotics/projects/pyrua-libero-paper-env')
RPENT = Path('/home/robotics/projects/pyrua-libero-paper-src/RPent')
PY = ENV / 'bin/python'
GIB = 2**30
MIB = 2**20
MODEL_UNIT = 'pyrua-pi-memory-probe-20261107.service'


def atomic(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, sort_keys=True) + '\n', encoding='utf-8')
    os.replace(temp, path)


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def run(command, timeout=5):
    p = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    return dict(command=command, exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr)


def show(unit):
    names = ['MainPID', 'ExecMainPID', 'ExecMainCode', 'ExecMainStatus', 'ActiveState',
        'SubState', 'Result', 'ControlGroup', 'MemoryCurrent', 'MemoryPeak', 'MemoryMax',
        'MemoryHigh', 'MemorySwapMax', 'RuntimeMaxUSec', 'KillMode', 'TimeoutStopUSec', 'SendSIGKILL']
    result = run(['systemctl', '--user', 'show', unit] + ['--property=' + x for x in names])
    result['properties'] = dict(line.split('=', 1) for line in result['stdout'].splitlines() if '=' in line)
    return result


def cgroup_sample(path):
    if not path:
        return {'exists': False}
    p = Path('/sys/fs/cgroup') / path.lstrip('/')
    if not str(p).startswith('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/'):
        raise ValueError('Unexpected unit cgroup')
    row = {'path': str(p), 'exists': p.exists()}
    for name in ['memory.current', 'memory.peak', 'memory.max', 'memory.high',
                 'memory.swap.current', 'memory.swap.max', 'memory.events', 'cgroup.procs']:
        try:
            row[name] = (p / name).read_text().strip()
        except FileNotFoundError:
            row[name] = None
    row['processes'] = {}
    for pid in (row.get('cgroup.procs') or '').split():
        try:
            status = Path('/proc', pid, 'status').read_text().splitlines()
            row['processes'][pid] = {line.split(':')[0]: line.split(':', 1)[1].strip()
                for line in status if line.startswith(('Name:', 'VmRSS:', 'VmSwap:', 'VmPeak:'))}
        except OSError:
            row['processes'][pid] = {'exited_during_read': True}
    return row


def resources():
    mem = {k: int(v.split()[0]) * 1024 for k, v in
        (line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        if k in ['MemTotal', 'MemAvailable', 'SwapTotal', 'SwapFree']}
    gpu = run(['nvidia-smi', '--query-gpu=memory.total,memory.used,memory.free', '--format=csv,noheader,nounits'], 3)
    if gpu['exit_code']:
        raise RuntimeError('GPU monitor failed')
    vals = [int(x.strip()) * MIB for x in gpu['stdout'].strip().split(',')]
    psi = Path('/proc/pressure/memory').read_text()
    full_line = next(line for line in psi.splitlines() if line.startswith('full '))
    full = float(dict(x.split('=') for x in full_line.split()[1:])['avg10'])
    host = read_json(ROOT / 'host-heartbeat.json')
    return dict(time_unix=time.time(), wsl_bytes=mem,
        gpu_bytes=dict(zip(['total', 'used', 'free'], vals)), psi=psi,
        full_avg10=full, windows=host)


def admission(row):
    reasons = []
    host = row['windows']
    if not host or time.time() - host['time_unix'] > 2:
        reasons.append('windows_heartbeat_not_fresh')
    else:
        if host['avail_phys_bytes'] < 4.5 * GIB: reasons.append('windows_physical_below_4.5GiB')
        if host['avail_pagefile_bytes'] < 4 * GIB: reasons.append('windows_commit_below_4GiB')
    if row['wsl_bytes']['MemAvailable'] < 10 * GIB: reasons.append('wsl_available_below_10GiB')
    if row['wsl_bytes']['SwapFree'] < 7.5 * GIB: reasons.append('swap_free_below_7.5GiB')
    if row['gpu_bytes']['free'] < 10 * GIB: reasons.append('gpu_free_below_10GiB')
    return reasons


def stop_reason(row):
    host = row['windows']
    if not host or time.time() - host['time_unix'] > 5: return 'windows_heartbeat_lost'
    if host['avail_phys_bytes'] < 1.5 * GIB: return 'windows_physical_low'
    if host['avail_pagefile_bytes'] < 4 * GIB: return 'windows_commit_low'
    if row['wsl_bytes']['MemAvailable'] < GIB: return 'wsl_available_low'
    if row['wsl_bytes']['SwapFree'] < 1.5 * GIB: return 'swap_free_low'
    if row['gpu_bytes']['free'] < 768 * MIB: return 'gpu_free_low'
    if row['full_avg10'] >= 50: return 'memory_pressure_instant'
    return None


def unit_launch(unit, out, command, host_file, monitor_file, memory_max, swap_max, high, deadline, model=False):
    spec = dict(out=str(out), command=command, host_file=str(host_file),
                monitor_file=str(monitor_file), timeout_s=deadline)
    atomic(out / 'spec.json', spec)
    environment = {
        'PATH': str(ENV / 'bin') + ':/usr/bin:/bin', 'HOME': str(out / 'home'), 'LANG': 'C.UTF-8',
        'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(RPENT),
        'RPENT_ROOT': str(RPENT), 'RPENT_REPO_ROOT': str(RPENT),
        'RPENT_RLINF_ROOT': str(ENV / 'lib/python3.11/site-packages'),
        'ROBOT_PLATFORM': 'LIBERO', 'CUDA_VISIBLE_DEVICES': '0',
        'OMP_NUM_THREADS': '4', 'OPENBLAS_NUM_THREADS': '4', 'MKL_NUM_THREADS': '4',
        'XLA_PYTHON_CLIENT_PREALLOCATE': 'false', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1',
        'OPENPI_DATA_HOME': str(out / 'openpi'), 'XDG_CACHE_HOME': str(out / 'cache'),
        'TORCHINDUCTOR_CACHE_DIR': str(out / 'torchinductor'), 'TRITON_CACHE_DIR': str(out / 'triton'),
        'NO_PROXY': 'localhost,127.0.0.1,::1', 'no_proxy': 'localhost,127.0.0.1,::1'}
    launch = ['systemd-run', '--user', '--quiet', '--unit=' + unit, '--service-type=exec',
        '--working-directory=' + str(out), '--nice=15', '-p', 'MemoryAccounting=yes',
        '-p', 'MemoryHigh=' + str(high), '-p', 'MemoryMax=' + str(memory_max),
        '-p', 'MemorySwapMax=' + str(swap_max), '-p', 'RuntimeMaxSec=' + str(deadline),
        '-p', 'KillMode=control-group', '-p', 'TimeoutStopSec=10', '-p', 'SendSIGKILL=yes',
        '-p', 'OOMPolicy=stop', '-p', 'TasksMax=256', '/usr/bin/env', '-i']
    launch.extend(key + '=' + value for key, value in environment.items())
    launch.extend(['/usr/bin/python3', '-B', str(ROOT / 'unit_guard.py'), '--spec', str(out / 'spec.json')])
    result = run(launch, 10)
    atomic(out / 'launch.json', result)
    if result['exit_code']:
        raise RuntimeError('Unit launch failed')
    state = show(unit)
    atomic(out / 'initial-unit.json', state)
    cg = state['properties'].get('ControlGroup', '')
    values = cgroup_sample(cg)
    atomic(out / 'initial-cgroup.json', values)
    for key, expected in [('memory.max', memory_max), ('memory.high', high), ('memory.swap.max', swap_max)]:
        if values.get(key) != str(expected):
            raise RuntimeError('Cgroup hard limit not applied: ' + key)
    return cg


def cleanup(unit, out, cg):
    before_unit = show(unit)
    cg = cg or before_unit['properties'].get('ControlGroup', '')
    before = {'unit': before_unit, 'cgroup': cgroup_sample(cg), 'time_unix': time.time()}
    atomic(out / 'pre-cleanup.json', before)
    stop = run(['systemctl', '--user', 'stop', unit], 20)
    state = show(unit)
    forced = None
    if state['properties'].get('ActiveState') not in ('inactive', 'failed'):
        forced = run(['systemctl', '--user', 'kill', '--kill-who=all', '--signal=KILL', unit], 5)
        time.sleep(0.5)
        state = show(unit)
    journal = run(['journalctl', '--user', '-u', unit, '--no-pager', '--output=short-iso'], 5)
    (out / 'unit-journal.txt').write_text(journal['stdout'], encoding='utf-8')
    remaining = cgroup_sample(cg)
    clean = state['properties'].get('ActiveState') in ('inactive', 'failed') and \
        state['properties'].get('MainPID') == '0' and not remaining.get('cgroup.procs')
    result = {'stop': stop, 'forced_kill': forced, 'unit': state, 'cgroup': remaining,
        'owned_processes_gone': clean, 'time_unix': time.time()}
    atomic(out / 'cleanup.json', result)
    return result


def fake_heartbeat(path, seq):
    atomic(path, dict(seq=seq, time_unix=time.time(), avail_phys_bytes=8 * GIB,
        avail_pagefile_bytes=16 * GIB))


def validate_guard(kind):
    out = ROOT / ('test-' + kind)
    out.mkdir(exist_ok=False)
    unit = 'pyrua-pi-probe-test-' + kind + '-20261107-v2.service'
    host_file, monitor_file = out / 'host.json', out / 'monitor.json'
    fake_heartbeat(host_file, 0)
    fake_heartbeat(monitor_file, 0)
    code = 'import time; time.sleep(600)'
    if kind == 'hard-limit':
        code = 'import time; time.sleep(2); chunks=[]\nfor n in range(256):\n chunks.append(bytearray(1024*1024)); print(n,flush=True); time.sleep(.01)\n'
    cg = ''
    start = time.monotonic()
    samples = []
    state = None
    try:
        cg = unit_launch(unit, out, ['/usr/bin/python3', '-B', '-c', code], host_file,
            monitor_file, 64 * MIB, 0, (64 if kind == 'hard-limit' else 48) * MIB, 30)
        seq = 1
        while time.monotonic() - start < 22:
            elapsed = time.monotonic() - start
            if kind != 'host-loss' or elapsed < 1.5: fake_heartbeat(host_file, seq)
            if kind != 'monitor-loss' or elapsed < 1.5: fake_heartbeat(monitor_file, seq)
            state = show(unit)
            samples.append({'time_unix': time.time(), 'elapsed_s': elapsed,
                'unit': state['properties'], 'cgroup': cgroup_sample(cg)})
            if state['properties'].get('ActiveState') in ('inactive', 'failed'):
                break
            seq += 1
            time.sleep(0.1 if kind == 'hard-limit' else 0.2)
    finally:
        atomic(out / 'samples.json', samples)
        cleaned = cleanup(unit, out, cg)
    guard = read_json(out / 'guard-result.json')
    if kind == 'hard-limit':
        observed_oom = any('oom_kill ' in (row['cgroup'].get('memory.events') or '') and int(dict(line.split() for line in row['cgroup']['memory.events'].splitlines()).get('oom_kill', 0)) > 0 for row in samples)
        guard_oom = bool(guard and int(guard.get('cgroup_memory_events', {}).get('oom_kill', 0)) > 0)
        passed = bool(state and (state['properties'].get('Result') == 'oom-kill' or observed_oom or guard_oom))
    else:
        passed = bool(guard and guard['reason'] == kind.replace('-loss', '_heartbeat_stale')
                      and guard['child_reaped'] and time.monotonic() - start < 18)
    passed = passed and cleaned['owned_processes_gone']
    result = dict(kind=kind, passed=passed, wall_s=time.monotonic() - start,
        final_unit=state['properties'] if state else None, guard=guard,
        cleanup_passed=cleaned['owned_processes_gone'], model_loads=0)
    atomic(out / 'result.json', result)
    print(json.dumps(result), flush=True)
    return result


def port_open():
    with socket.socket() as s:
        s.settimeout(.2)
        return s.connect_ex(('127.0.0.1', 18521)) == 0


def health():
    request = urllib.request.Request('http://127.0.0.1:18521/call',
        data=json.dumps({'method': 'healthz', 'args': [], 'kwargs': {}, 'session_id': None}).encode(),
        headers={'Content-Type': 'application/json'}, method='POST')
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=.25) as response:
            payload = json.loads(response.read(65536))
        if payload.get('ok') is True and payload.get('result', {}).get('status') == 'ok':
            return payload
    except (OSError, ValueError):
        pass
    return None


def model_probe(initial):
    out = ROOT / 'pi-load'
    out.mkdir(exist_ok=False)
    # A fresh, checked tokenizer copy prevents an incidental GCS fetch and
    # avoids chmod/writes in the user's existing OpenPI cache.
    token = Path('/home/robotics/.cache/openpi/big_vision/paligemma_tokenizer.model')
    expected = '8986bb4f423f07f8c7f70d0dbe3526fb2316056c17bae71b1ea975e77a168fc6'
    raw = token.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected: raise ValueError('Tokenizer source changed')
    target = out / 'openpi/big_vision/paligemma_tokenizer.model'
    target.parent.mkdir(parents=True)
    with target.open('xb') as f: f.write(raw)
    (out / 'home').mkdir()
    atomic(out / 'tokenizer-copy.json', {'source': str(token), 'target': str(target), 'sha256': expected})
    command = [str(PY), '-B', '-u', '-m', 'rpent.robots.components.pi05_vla_server',
        '--embodiment', 'libero', '--transport', 'http', '--host', '127.0.0.1', '--port', '18521',
        '--cuda-device', '0', '--model-backend', 'openpi_pytorch', '--model-path',
        '/mnt/e/2026study/sim-lab/route-demos/rpent/checkpoints/pi05-libero']
    monitor = out / 'monitor.json'
    fake_heartbeat(monitor, 0)
    with (ROOT / 'model-launch-claim.json').open('x') as f:
        json.dump({'time_unix': time.time(), 'unit': MODEL_UNIT, 'command': command,
            'max_attempts': 1, 'timeout_s': 600, 'source_sha256': {
                name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                for name in ['supervisor.py', 'unit_guard.py', 'windows_monitor.py']}}, f)
    cg = ''
    started = time.monotonic()
    healthy_at = None
    reason = None
    high_pressure_at = None
    healthy_payload = None
    terminal = None
    sample_count = 0
    try:
        cg = unit_launch(MODEL_UNIT, out, command, ROOT / 'host-heartbeat.json', monitor,
            int(9.5 * GIB), int(6.5 * GIB), 7 * GIB, 600, model=True)
        with (out / 'samples.jsonl').open('x') as samples:
            while True:
                elapsed = time.monotonic() - started
                fake_heartbeat(monitor, sample_count + 1)
                row = resources()
                unit = show(MODEL_UNIT)
                row.update(elapsed_s=elapsed, unit=unit['properties'], cgroup=cgroup_sample(cg))
                samples.write(json.dumps(row) + '\n')
                samples.flush()
                sample_count += 1
                reason = stop_reason(row)
                if row['full_avg10'] > 20:
                    high_pressure_at = high_pressure_at or time.monotonic()
                    if time.monotonic() - high_pressure_at >= 15: reason = 'memory_pressure_sustained'
                else:
                    high_pressure_at = None
                events = row['cgroup'].get('memory.events') or ''
                values = dict(line.split() for line in events.splitlines())
                if int(values.get('oom', 0)) or int(values.get('oom_kill', 0)): reason = 'cgroup_oom'
                if unit['properties'].get('ActiveState') in ('inactive', 'failed'):
                    terminal = unit
                    reason = reason or ('unit_exited_before_health' if healthy_at is None else 'unit_exited_after_health')
                    break
                if elapsed >= 600: reason = reason or 'startup_deadline'
                if not reason and healthy_at is None:
                    healthy_payload = health()
                    if healthy_payload is not None:
                        healthy_at = time.monotonic()
                        atomic(out / 'health.json', {'time_unix': time.time(), 'elapsed_s': elapsed, 'response': healthy_payload})
                        print('Pi health reached; measuring 30-second idle only.', flush=True)
                if healthy_at is not None and time.monotonic() - healthy_at >= 30:
                    reason = reason or 'health_plus_30s_complete'
                if reason:
                    atomic(out / 'stop-request.json', {'reason': reason, 'time_unix': time.time()})
                    break
                time.sleep(.5)
    except Exception as exc:
        reason = 'supervisor_error_' + type(exc).__name__
        atomic(out / 'stop-request.json', {'reason': reason, 'time_unix': time.time()})
    finally:
        cleaned = cleanup(MODEL_UNIT, out, cg)
    # Keep Windows heartbeat running while recording recovery. No new service.
    recovery = []
    for _ in range(30):
        recovery.append(resources())
        time.sleep(1)
    atomic(out / 'recovery.json', recovery)
    last = recovery[-1]
    result = {'reason': reason, 'health_reached': healthy_at is not None,
        'health_response': healthy_payload, 'elapsed_total_s': time.monotonic() - started,
        'sample_count': sample_count, 'native_command': command,
        'final_unit_before_cleanup': terminal, 'cleanup_passed': cleaned['owned_processes_gone'],
        'port_closed': not port_open(), 'gpu_recovered_within_512MiB':
            last['gpu_bytes']['free'] >= initial['gpu_bytes']['free'] - 512 * MIB,
        'guard_result': read_json(out / 'guard-result.json'), 'model_load_attempts': 1,
        'model_api_calls': 0, 'vla_predictions': 0, 'simulator_starts': 0, 'sam_loads': 0}
    atomic(out / 'result.json', result)
    print(json.dumps(result), flush=True)
    return result


def main():
    with (ROOT / 'supervisor-claim.json').open('x') as f:
        json.dump({'pid': os.getpid(), 'time_unix': time.time()}, f)
    summary = {'schema': 'pyrua-libero-pi-bounded-load-v1', 'tests': [],
        'model_load_attempts': 0, 'model_api_calls': 0, 'simulator_starts': 0, 'sam_loads': 0}
    try:
        for kind in ['hard-limit', 'host-loss', 'monitor-loss']:
            result = validate_guard(kind)
            summary['tests'].append(result)
            if not result['passed']:
                summary['status'] = 'guard_validation_failed_no_model_launch'
                return 0
        initial = resources()
        reasons = admission(initial)
        if port_open(): reasons.append('port_18521_already_bound')
        summary.update(admission=initial, admission_rejection_reasons=reasons)
        atomic(ROOT / 'admission.json', {'snapshot': initial, 'rejection_reasons': reasons})
        if reasons:
            summary['status'] = 'admission_rejected_no_model_launch'
            print(json.dumps({'admission_rejected': reasons}), flush=True)
            return 0
        summary['model_load_attempts'] = 1
        result = model_probe(initial)
        summary.update(status='probe_terminal', probe=result)
        return 0 if result['cleanup_passed'] and result['port_closed'] else 2
    except Exception as exc:
        summary.update(status='supervisor_failed', error_type=type(exc).__name__)
        return 2
    finally:
        summary['finished_unix'] = time.time()
        atomic(ROOT / 'summary.json', summary)


if __name__ == '__main__':
    raise SystemExit(main())
