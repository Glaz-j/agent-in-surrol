"""Continue a stopped frozen search without repeating completed calls or trials.

Existing JSON and request writes become exact-equality checks. Existing native
attempts and model submissions are read back with their original costs. A lost
outer process receipt is explicitly invalid, even if the inner result completed.
The original search algorithm, schedule, source files and budgets are unchanged.
"""
import argparse
from contextlib import nullcontext
import io
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.monitor_learning.learning import runtime_valid
from repro.adaptive_monitor.scenarios import specification
from repro.paired.suite import suite_lock
from repro.recovery_search import engine
from scripts import run_recovery_independent_search as runner
from scripts import run_adaptive_monitor_factorial as selector
from scripts.run_recovery_fixed_pool import published

PROTOCOL = ROOT/'docs/recovery-search-resumption-v2.md'
ORIGINAL_EXECUTE = engine.execute_one
ORIGINAL_PROPOSE = runner.propose
ORIGINAL_LEDGER_INIT = BudgetLedger.__init__


def write_equal(path, value):
    if Path(path).exists():
        # Match write_new's JSON representation: integer map keys become text.
        # Canonical digests also distinguish booleans from equal-valued numbers.
        normalized = json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))
        if digest(read(path)) != digest(normalized):
            raise ValueError('resumed deterministic artifact differs: '+str(path))
    else:
        write_new(path, value)


class ComparedRequest(io.BytesIO):
    def __init__(self, expected):
        super().__init__()
        self.expected = expected

    def __exit__(self, exc_type, exc, traceback):
        if exc_type is None and self.getvalue() != self.expected:
            raise ValueError('resumed planned request bytes differ')
        return super().__exit__(exc_type, exc, traceback)


class ReplayPath(type(Path())):
    def open(self, mode='r', *args, **kwargs):
        if mode == 'xb' and self.name == 'request.planned.json' and self.exists():
            return ComparedRequest(Path(self).read_bytes())
        return super().open(mode, *args, **kwargs)


def ledger_init(self, root, limits, *, owner, create=False):
    ORIGINAL_LEDGER_INIT(self, root, limits, owner=owner,
                         create=create and not (Path(root)/'budget.json').exists())


def existing_row(out, m, case, label, program, policy, ledger):
    dest = out/label/case['id']
    job_path = dest.parent/(dest.name+'-job.json')
    if not job_path.exists():
        if dest.exists():
            raise ValueError('partial native directory has no accounted job')
        return ORIGINAL_EXECUTE(out, m, case, label, program, policy, ledger)
    job = read(job_path)
    spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
    expected_case = {'id': dest.relative_to(out).as_posix(), 'seed': case['seed'], 'condition': spec['condition']}
    if (job['program'] != program or job['policy'] != policy or job['case'] != expected_case
            or job['scenario_parameters'] != case['parameters'] or job['implementation'] != m['implementation']
            or job['manifest_sha256'] != m['sha256'] or job['budget_owner'] != ledger.config['owner']
            or job['budget_limits'] != ledger.config['limits']):
        raise ValueError('resumed native job does not match the frozen request')
    claim = verify_seal(job['claim'])
    if read(ledger.root/(claim['id']+'.claim.json')) != claim:
        raise ValueError('native claim ownership differs')
    result = read(dest/'result.json') if (dest/'result.json').exists() else None
    process, receipt = read(dest/'process.json'), read(dest/'receipt.json')
    models = [read(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))]
    model_hashes = {p.relative_to(dest).as_posix(): sha(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))}
    valid = runtime_valid(dest, result, process)
    expected = {'job_sha256': sha(job_path), 'process_sha256': sha(dest/'process.json'),
                'result_sha256': sha(dest/'result.json') if result else None, 'valid': valid,
                'model_result_hashes': model_hashes}
    if receipt != expected:
        raise ValueError('resumed native receipt differs')
    settlement = verify_seal(read(ledger.root/(claim['id']+'.receipt.json')))
    costs = {'env_steps': result.get('env_steps') if result else None,
             'public_state_queries': result.get('public_state_queries') if result else None,
             'episode_wall_s_including_model_wait': result.get('total_wall_s') if result else None}
    disposition = ('completed' if result['success'] else 'task_failure') if valid else 'runtime_error'
    if (settlement['claim_sha256'] != claim['sha256'] or settlement['evidence_sha256'] != sha(dest/'receipt.json')
            or settlement['costs'] != costs or settlement['status'] != disposition):
        raise ValueError('resumed native settlement differs')
    if result:
        for rel, expected_hash in result['evidence_sha256'].items():
            if sha(dest/rel) != expected_hash:
                raise ValueError('resumed native raw evidence changed')
    model_wall = sum(v['wall_s'] for v in models) if result and len(models) == result['model_calls'] else None
    return {'result': result, 'valid': valid, 'receipt': receipt, 'model_wall_s': model_wall,
            'result_path': (dest/'result.json').relative_to(out).as_posix()}


def existing_proposal(request, tool, out, ledger, validator, **kwargs):
    out = Path(out)
    if not out.exists():
        return ORIGINAL_PROPOSE(request, tool, out, ledger, validator, **kwargs)
    if not (out/'result.json').exists():
        raise ValueError('unfinished model request cannot be retried by this continuation')
    result, claim = read(out/'result.json'), verify_seal(read(out/'claim.json'))
    if (request != (out/'request.body.json').read_bytes() or sha(out/'request.body.json') != result['request_sha256']
            or result['tool_sha256'] != digest(tool) or read(ledger.root/(claim['id']+'.claim.json')) != claim):
        raise ValueError('resumed proposal request or ownership differs')
    settlement = verify_seal(read(ledger.root/(claim['id']+'.receipt.json')))
    costs = {'tokens': result['tokens']['total_tokens'] if result['tokens'] else None,
             'wall_s': result['wall_s'], 'http_attempts': result['http_attempts']}
    if settlement['evidence_sha256'] != sha(out/'result.json') or settlement['costs'] != costs:
        raise ValueError('resumed proposal settlement differs')
    if result['response_sha256'] is not None and (out/'response.body').exists() and sha(out/'response.body') != result['response_sha256']:
        raise ValueError('resumed model response changed')
    if result['status'] == 'valid_proposal':
        submission = read(out/'submission.json')
        if sha(out/'submission.json') != result['submission_sha256'] or validator(submission) != submission:
            raise ValueError('resumed generated submission differs')
    return result


def live_owners(out):
    if not Path('/proc').exists():
        raise ValueError('resume inspection requires the native Linux process namespace')
    found = []
    needle = out.as_posix().encode()
    for path in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            raw = path.read_bytes()
        except (OSError, ProcessLookupError):
            continue
        if int(path.parent.name) != os.getpid() and needle in raw and (
                b'repro.adaptive_monitor.episode' in raw or b'run_recovery_independent_search.py' in raw
                or b'resume_recovery_independent_search.py' in raw):
            # Parent shell command strings can contain the invocation; only
            # consider actual Python executable argv, never shell wrappers.
            if b'python' in raw.split(b'\0', 1)[0]:
                found.append(int(path.parent.name))
    return found


def missing_process_record(manifest_sha256):
    return {'exit_code': 'unobserved_after_runner_interruption', 'timed_out': None,
            'pid': None, 'wall_s': None, 'resume_manifest_sha256': manifest_sha256,
            'scope': 'Outer process completion was not recorded. No exit code, timeout or outer duration is inferred. '
                     'This nonzero-status marker makes the legacy validity check false; inner result remains unchanged.'}


def previous_record(previous, out):
    if previous is None:
        return None
    previous = previous.resolve()
    if not previous.is_relative_to(ROOT/'runs'):
        raise ValueError('previous continuation must be under runs')
    m = verify_seal(read(previous/'manifest.json'))
    r = read(previous/'reconciled.json')
    if (m['source_root'] != out.relative_to(ROOT).as_posix()
            or r['resume_manifest_sha256'] != m['sha256']
            or (previous/'results.json').exists()):
        raise ValueError('previous continuation source or stopped state differs')
    return {'root': previous.relative_to(ROOT).as_posix(),
            'manifest_file_sha256': sha(previous/'manifest.json'),
            'reconciled_file_sha256': sha(previous/'reconciled.json')}


def prepare(out, continuation, previous=None):
    if live_owners(out):
        raise ValueError('search still has a live owner or native worker')
    with suite_lock(out):
        prior_continuation = previous_record(previous, out)
        m = runner.verify_inputs(out)
        if (out/'results.json').exists():
            raise ValueError('search already has a terminal result')
        budgets, pending = {}, {}
        for name, config in m['budget_specs'].items():
            ledger = BudgetLedger(out/'budgets'/name, config['limits'], owner=config['owner'])
            budgets[name] = ledger.summary()
            for item in budgets[name]['attempts']:
                if item['receipt'] is None:
                    if item['claim']['kind'] != 'rollout':
                        raise ValueError('unsettled model request needs separate cost recovery')
                    pending[item['claim']['sha256']] = {'budget': name, 'claim': item['claim']}
        anchors, located = {}, {}
        for path in sorted(out.rglob('*-job.json')):
            job = read(path)
            dest = ROOT/job['out']
            for p in (path, *[dest/name for name in ('result.json', 'process.json', 'receipt.json')]):
                if p.exists():
                    anchors[p.relative_to(ROOT).as_posix()] = sha(p)
            h = job['claim']['sha256']
            if h not in pending:
                continue
            if h in located or (dest/'process.json').exists() or (dest/'receipt.json').exists():
                raise ValueError('pending job is not the inspected missing-process case')
            result = read(dest/'result.json')
            if result['status'] != 'completed' or result['error'] is not None or result['model_calls'] != 0:
                raise ValueError('this continuation only handles fully recorded model-free inner episodes')
            for rel, expected in result['evidence_sha256'].items():
                if sha(dest/rel) != expected:
                    raise ValueError('interrupted inner evidence differs')
            located[h] = {**pending[h], 'job_path': path.relative_to(ROOT).as_posix(),
                          'result_sha256': sha(dest/'result.json'), 'disposition': 'runtime_error_unobserved_outer_exit'}
        if set(located) != set(pending):
            raise ValueError('unmapped pending claims')
        for directory in ('budgets', 'search', 'learning', 'matrices', 'applications'):
            for p in sorted((out/directory).rglob('*')):
                if p.is_file():
                    anchors[p.relative_to(ROOT).as_posix()] = sha(p)
        continuation.mkdir(parents=True, exist_ok=False)
        write_new(continuation/'prior-budgets.json', budgets)
        write_new(continuation/'manifest.json', seal({
            'schema': 'recovery-search-resumption-v2', 'source_root': out.relative_to(ROOT).as_posix(),
            'previous_continuation': prior_continuation,
            'source_manifest_sha256': m['sha256'], 'source_implementation': m['implementation'],
            'implementation': {Path(__file__).relative_to(ROOT).as_posix(): sha(__file__)},
            'protocol': {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)},
            'prior_budgets_sha256': sha(continuation/'prior-budgets.json'), 'anchors': anchors,
            'pending': list(located.values()), 'additional_budget': {'rollout': 0, 'model_call': 0},
            'scope': 'Exact deterministic replay of existing artifacts, then the unmodified remaining search schedule. '
                     'No repeated native trials or model requests; incomplete outer receipts are not certified successes.'}))
        print(json.dumps({'prepared': True, 'pending_native_records': len(located), 'anchored_files': len(anchors),
                          'prior_rollouts': sum(b['consumed']['rollout'] for b in budgets.values()),
                          'prior_model_requests': sum(b['consumed']['model_call'] for b in budgets.values())}))


def run(continuation):
    m = verify_seal(read(continuation/'manifest.json'))
    out = (ROOT/m['source_root']).resolve()
    if live_owners(out):
        raise ValueError('search still has a live owner or native worker')
    published(continuation, 'manifest.json')
    with suite_lock(out):
        prior = m.get('previous_continuation')
        if prior is not None and previous_record(ROOT/prior['root'], out) != prior:
            raise ValueError('previous continuation provenance changed')
        if (m['implementation'] != {Path(__file__).relative_to(ROOT).as_posix(): sha(__file__)}
                or sha(ROOT/m['protocol']['path']) != m['protocol']['sha256']
                or sha(continuation/'prior-budgets.json') != m['prior_budgets_sha256']
                or runner.verify_inputs(out)['sha256'] != m['source_manifest_sha256']):
            raise ValueError('continuation provenance differs')
        for rel, expected in m['anchors'].items():
            if sha(ROOT/rel) != expected:
                raise ValueError('previous artifact changed before continuation: '+rel)
        source_manifest = read(out/'manifest.json')
        for item in m['pending']:
            job_path = ROOT/item['job_path']
            job = read(job_path)
            dest = ROOT/job['out']
            if (dest/'process.json').exists() or (dest/'receipt.json').exists():
                raise ValueError('interrupted process already reconciled')
            result = read(dest/'result.json')
            if sha(dest/'result.json') != item['result_sha256'] or job['claim'] != item['claim']:
                raise ValueError('interrupted native artifact changed')
            process = missing_process_record(m['sha256'])
            if runtime_valid(dest, result, process):
                raise ValueError('unknown outer completion must not become valid')
            write_new(dest/'process.json', process)
            receipt = {'job_sha256': sha(job_path), 'process_sha256': sha(dest/'process.json'),
                       'result_sha256': sha(dest/'result.json'), 'valid': False,
                       'model_result_hashes': {p.relative_to(dest).as_posix(): sha(p)
                                              for p in sorted((dest/'allocation/models').glob('*/result.json'))}}
            write_new(dest/'receipt.json', receipt)
            spec = source_manifest['budget_specs'][item['budget']]
            ledger = BudgetLedger(out/'budgets'/item['budget'], spec['limits'], owner=spec['owner'])
            ledger.settle(item['claim'], status='runtime_error', evidence_sha256=sha(dest/'receipt.json'), costs={
                'env_steps': result['env_steps'], 'public_state_queries': result['public_state_queries'],
                'episode_wall_s_including_model_wait': result['total_wall_s']})
        write_new(continuation/'reconciled.json', {'resume_manifest_sha256': m['sha256'],
                  'invalid_native_records': len(m['pending']), 'retried_native_attempts': 0, 'retried_model_requests': 0})
        with patch.object(BudgetLedger, '__init__', ledger_init), patch.object(engine, 'execute_one', existing_row), \
                patch.object(engine, 'write_new', write_equal), patch.object(runner, 'write_new', write_equal), \
                patch.object(selector, 'write_new', write_equal), patch.object(runner, 'propose', existing_proposal), \
                patch.object(runner, 'suite_lock', lambda path: nullcontext()):
            runner.run(ReplayPath(out))
        write_new(continuation/'results.json', {'status': 'finished', 'source_terminal_sha256': sha(out/'results.json'),
                  'resume_manifest_sha256': m['sha256'], 'interrupted_native_records': len(m['pending'])})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    continuation = args.out.resolve()
    if not continuation.is_relative_to(ROOT/'runs'):
        raise ValueError('continuation record must be under runs')
    if args.run:
        run(continuation)
    elif args.source is not None:
        prepare(args.source.resolve(), continuation, args.previous)
    else:
        parser.error('--source is required for preparation')


if __name__ == '__main__':
    main()
