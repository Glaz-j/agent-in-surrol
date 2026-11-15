"""Frozen paired ablations of the historical 210/220 program; no new LLM calls."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, digest, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.engine import application, matrix
from repro.adaptive_monitor.scenarios import CLEAN, STRONG
from repro.recovery_discovery.ablation import variants, ARMS
from scripts.run_adaptive_monitor_factorial import implementation as base_implementation

PRIOR = 'runs/adaptive-monitor-factorial-v1-20261112'
PRIOR_AUDIT = 'results/adaptive-monitor-factorial-v1-20261112/final-audit.json'
PILOT_SEEDS = (1700, 1701, 1702)


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_ablation.py',
             ROOT/'scripts/report_monitor_factorial.py',
             *sorted((ROOT/'repro/recovery_discovery').glob('*.py'))]
    return {'native_base': base_implementation(),
            'recovery_ablation': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def cases_for(cohort, prior):
    if cohort == 'historical':
        return copy.deepcopy([c for c in prior['cases'] if c['split'] == 'evaluation'])
    if cohort != 'pilot': raise ValueError('unknown frozen cohort')
    return [{'id': f'pilot-p{p}-s{s}-{label}', 'split': 'pilot', 'program': p,
             'seed': s, 'condition_group': label, 'parameters': copy.deepcopy(params),
             'cluster': f'p{p}-s{s}'}
            for p in range(3) for s in PILOT_SEEDS for label, params in (('clean', CLEAN), ('strong', STRONG))]


def prepare(out, cohort):
    prior = ROOT/PRIOR
    a = read(ROOT/PRIOR_AUDIT)
    if not a['audit_valid'] or not a['complete_valid']: raise ValueError('complete historical audit required')
    old_manifest = verify_seal(read(prior/'manifest.json'))
    if a['manifest_sha256'] != old_manifest['sha256']: raise ValueError('historical manifest differs')
    plan = read(prior/'evaluation-plan.json')['random_search']
    winner = plan['candidate']
    if winner['pair']['id'] != 'bounded_completion_release_first': raise ValueError('historical winner changed')
    if plan['policy'] != {'kind': 'fixed', 'action': 'check', 'max_model_calls': 0}:
        raise ValueError('historical deployment differs')
    out.mkdir(parents=True, exist_ok=False)
    external = {p: sha(ROOT/p) for p in [PRIOR_AUDIT, PRIOR+'/manifest.json', PRIOR+'/evaluation-plan.json',
                PRIOR+'/matrices/evaluation/original.json', PRIOR+'/matrices/evaluation/random_search.json']}
    write_new(out/'winner.json', winner)
    protocol = ROOT/'docs/recovery-discovery-protocol-v1.md'
    external[protocol.relative_to(ROOT).as_posix()] = sha(protocol)
    plans = variants(winner)
    write_new(out/'plans.json', plans)
    cases = cases_for(cohort, old_manifest)
    if cohort == 'pilot':
        inventory = {}
        for p in sorted((ROOT/'runs').glob('*/manifest.json')):
            value = read(p)
            if any(c.get('seed') in PILOT_SEEDS for c in value.get('cases', []) if isinstance(c, dict)):
                raise ValueError('pilot seed already present in root manifest: '+p.parent.name)
            inventory[p.relative_to(ROOT).as_posix()] = sha(p)
        write_new(out/'seed-inventory.json', {'root_manifests': inventory, 'new_scene_seeds': list(PILOT_SEEDS),
            'scope': 'explicit case seeds in inventoried root manifests; historical task/source exposure remains'})
    ref = {'kind': 'fixed_winner_mechanism_ablation', 'path': PRIOR+'/evaluation-plan.json',
           'sha256': external[PRIOR+'/evaluation-plan.json']}
    for pid in sorted({c['program'] for c in cases}):
        p = prior/'parents'/f'{pid}.json'
        parent = read(p)
        external[p.relative_to(ROOT).as_posix()] = sha(p)
        write_new(out/'parents'/f'{pid}.json', parent)
        for arm in ARMS:
            app = application(parent, plans[arm]['candidate'], ref)
            if 'program' not in app: raise ValueError(f'compile failure: {pid}/{arm}')
            write_new(out/'prepared-applications'/arm/f'{pid}.json', app)
            if cohort == 'historical' and arm in ('original', 'full'):
                old_arm = 'random_search' if arm == 'full' else 'original'
                old = prior/'applications/evaluation'/old_arm/f'{pid}.json'
                external[old.relative_to(ROOT).as_posix()] = sha(old)
                if app['program']['responses'] != read(old)['program']['responses']:
                    raise ValueError('historical executable response parity failed')
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    manifest = seal({'schema': 'recovery-winner-ablation-v1', 'cohort': cohort,
        'implementation': implementation(), 'inputs': inputs, 'external_inputs': external,
        'cases': cases, 'arms': list(ARMS), 'candidate_ref': ref, 'workers': 2,
        'limits': {'rollout': len(cases)*len(ARMS), 'model_call': 0},
        'budget_owner': 'recovery_ablation_'+cohort+'_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'post-hoc fixed-program mechanism experiment; historical reproduction and fresh pilot reported separately',
        'failure_policy': 'All cases remain in denominator. Invalid attempts retain cost slots. No episode reset or rollback inside execution.',
        'simple_rule': 'repeat the original unmet target for at most min(6, remaining native steps), with unchanged arm/gripper/orientation arguments; at most two recovery calls in the shared runtime',
        'layout_controls': 'original source boundaries vs learned extra cuts vs same maximum count of earliest uniform legal cuts; actual cut counts are reported',
        'historical_cost': 'shared construction of the winning code is reported separately and not charged once per arm',
        'final_test_boundary': 'pilot outcomes are development evidence; historical 220 cases are exposed reproduction data, not fresh confirmation'})
    write_new(out/'manifest.json', manifest)
    print(json.dumps({'prepared': cohort, 'cases_per_arm': len(cases), 'arms': len(ARMS), 'limits': manifest['limits']}), flush=True)


def verify_inputs(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for p, h in m['inputs'].items():
        if sha(out/p) != h: raise ValueError('frozen input drift: '+p)
    for p, h in m['external_inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('historical input drift: '+p)
    return m


def run(out):
    m = verify_inputs(out)
    published = json.loads(subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT))
    if published != m: raise ValueError('publish frozen protocol before execution')
    plans = read(out/'plans.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        matrices = {}
        for arm in m['arms']:
            p = plans[arm]
            rows = matrix(out, m, m['cases'], 'evaluation/'+arm, p['candidate'], p['policy'], ledger, m['candidate_ref'])
            matrices[arm] = sha(out/'matrices/evaluation'/f'{arm}.json')
            write_new(out/'checkpoints'/f'{arm}.json', {'arm': arm, 'cases': len(rows),
                'valid': sum(r['valid'] for r in rows.values()),
                'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
                'matrix_sha256': matrices[arm], 'budget': ledger.summary()})
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': matrices, 'budget': ledger.summary()})
    print(json.dumps({'status': 'finished', 'cohort': m['cohort'], 'physical_attempts': m['limits']['rollout']}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--cohort', choices=('pilot', 'historical'), default='pilot')
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('run root must be in repository runs')
    run(out) if args.run else prepare(out, args.cohort)


if __name__ == '__main__': main()
