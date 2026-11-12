"""Reconstruct adaptive decisions, actual monitor alarms and paid physical pairs."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts.run_counterexample_acquisition import implementation, PRIOR, ARMS, NONE, FIXED
from scripts.report_skill_roles_preflight import NativeEvidence, need
from scripts.report_monitor_factorial import replay
from scripts.run_monitor_factorial import pair_check
from repro.counterexample_search.domain import specification, pool
from repro.counterexample_search.acquisition import choose, select_confirmation
from repro.counterexample_search.evidence import paired_evidence, intervention_events
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.monitor_learning.learning import runtime_valid
from repro.efficiency.scenarios import transformed_action
from repro.program_learning.artifacts import read, write_new, sha, digest, validate_program


class AcquisitionAudit(NativeEvidence):
    def __init__(self, out):
        super().__init__(out, implementation())
        self.expected_pairs = set()
        self.expected_decisions = set()
        self.applications = {}
        for p, h in self.m['external_inputs'].items(): need(sha(ROOT/p) == h, 'historical input drift')

    def episode(self, i, candidate, seed, label, policy):
        out = self.out
        m = self.m
        program = self.applications[i]['program']
        spec = specification(candidate['parameters'], program['task'], program['max_episode_steps'])
        case = {'id': label, 'seed': seed, 'condition': spec['condition']}
        dest = out/label
        jp = dest.parent/(dest.name+'-job.json')
        self.expected_jobs.add(jp)
        job = read(jp)
        need(job['program'] == program and job['policy'] == policy and job['case'] == case, 'episode inputs differ')
        need(job['scenario_parameters'] == candidate['parameters'], 'scenario parameters differ')
        need(job['implementation'] == m['implementation'] and job['manifest_sha256'] == m['sha256'], 'episode provenance differs')
        need(job['out'] == dest.relative_to(ROOT).as_posix() and job['budget_path'] == (out/'budget').relative_to(ROOT).as_posix(), 'episode paths differ')
        need(job['budget_limits'] == m['limits'] and job['budget_owner'] == m['budget_owner'], 'budget ownership differs')
        receipt = self.claim(job['claim'], 'rollout', digest({'program': program['sha256'], 'case': case,
                              'policy': policy, 'scenario_sha256': digest(spec)}))
        process = read(dest/'process.json')
        r = read(dest/'result.json') if (dest/'result.json').exists() else None
        valid = runtime_valid(dest, r, process)
        rec = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
               'result_sha256': sha(dest/'result.json') if r else None, 'valid': valid}
        need(read(dest/'receipt.json') == rec and receipt['evidence_sha256'] == sha(dest/'receipt.json'), 'physical receipt differs')
        costs = {'env_steps': r.get('env_steps') if r else None,
                 'public_state_queries': r.get('public_state_queries') if r else None,
                 'episode_wall_s_including_model_wait': r.get('total_wall_s') if r else None}
        need(receipt['costs'] == costs, 'paid cost differs')
        need(receipt['status'] == (('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'), 'disposition differs')
        if r:
            for p, h in r['evidence_sha256'].items(): need(sha(dest/p) == h, 'native evidence drift: '+label+'/'+p)
            need(r['program_sha256'] == program['sha256'] and read(dest/'program.json') == program, 'executed program differs')
            need(r['scenario_sha256'] == digest(spec) and read(dest/'scenario.json') == spec, 'executed scenario differs')
            need(r['implementation_sha256'] == digest(m['implementation']), 'executed implementation differs')
            need(r['model_calls'] == r['model_tokens'] == 0, 'unexpected model consumption')
            if 'env_steps' in r:
                actions = read(dest/'actions.json')
                need(r['env_steps'] == len(actions) <= program['max_episode_steps'], 'native horizon/action count differs')
                need([a['step'] for a in actions] == list(range(len(actions))), 'action clock differs')
                for action in actions:
                    need(np.array_equal(transformed_action(action['requested'], action['step'], spec), action['applied']), 'applied physical perturbation differs')
                need(r['public_state_queries'] == sum(e['name'] == 'view_env_state' for e in read(dest/'public_trace.json')), 'query cost differs')
            if valid: replay(dest, job)
        self.episodes.append({'path': label, 'task': program['task'], 'candidate': candidate['id'], 'seed': seed,
                              'valid': valid, 'success': bool(valid and r['success']),
                              'steps': costs['env_steps'], 'queries': costs['public_state_queries']})
        return {'valid': valid, 'result': r, 'receipt': rec, 'result_path': (dest/'result.json').relative_to(out).as_posix()}

    def pair(self, i, candidate, seed, label):
        rows = {name: self.episode(i, candidate, seed, label+'/'+name, policy)
                for name, policy in (('control', NONE), ('monitored', FIXED))}
        if all(r['valid'] for r in rows.values()): pair_check(rows['control']['result'], rows['monitored']['result'])
        events = intervention_events((self.out/rows['monitored']['result_path']).parent) if rows['monitored']['valid'] else []
        evidence = paired_evidence(rows['control'], rows['monitored'], events)
        record = {'program': i, 'candidate': candidate['id'], 'seed': seed,
                  'rows': rows, 'monitor_events': events, 'evidence': evidence}
        path = self.out/label/'pair.json'
        self.expected_pairs.add(path)
        need(read(path) == record, 'paired evidence differs')
        return {'candidate': candidate['id'], **evidence, 'pair_path': path.relative_to(self.out).as_posix(), 'pair_sha256': sha(path)}

    def run(self):
        m = self.m
        out = self.out
        report = read(out/'results.json')
        need(m['arms'] == list(ARMS) and m['programs'] == [0, 1, 2], 'study coverage differs')
        need(m['initial_count'] == 2 and m['adaptive_rounds'] == 6 and m['confirm_per_program'] == 2, 'search budget differs')
        need((m['development_seed'], m['confirmation_seed']) == (1280, 1283), 'scene split differs')
        pair = read(out/'seed-pair.json')
        need(pair == read(ROOT/PRIOR/'seed-pair.json'), 'historical pair differs')
        pools = {}
        for i in m['programs']:
            parent = read(out/'parents'/f'{i}.json')
            need(parent == read(ROOT/PRIOR/'parents'/f'{i}.json'), 'historical source differs')
            pools[i] = pool(parent['task'], parent['max_episode_steps'])
            need(read(out/'pools'/f'{i}.json') == pools[i], 'physical domain differs')
            app = compile_boundaries(parent, pair, {'path': PRIOR+'/seed-pair.json', 'sha256': sha(ROOT/PRIOR/'seed-pair.json')})
            need(read(out/'applications'/f'{i}.json') == app, 'candidate compilation differs')
            validate_program(app['program'])
            self.applications[i] = app
        shared = {i: [self.pair(i, c, m['development_seed'], f'shared/p{i}/{j}')
                      for j, c in enumerate(pools[i][:m['initial_count']])] for i in m['programs']}
        histories = {}
        for arm in ARMS:
            histories[arm] = {}
            for i in m['programs']:
                history = list(shared[i])
                horizon = read(out/'parents'/f'{i}.json')['max_episode_steps']
                for step in range(m['adaptive_rounds']):
                    label = f'search/{arm}/p{i}/round{step}'
                    d = choose(pools[i], history, mode=arm, random_seed=m['random_seed']+100*i+step, horizon=horizon)
                    path = out/label/'decision.json'
                    self.expected_decisions.add(path)
                    need(read(path) == d, 'adaptive/random decision differs: '+label)
                    c = next(c for c in pools[i] if c['id'] == d['selected'])
                    history.append(self.pair(i, c, m['development_seed'], label))
                histories[arm][str(i)] = history
        need(read(out/'histories.json') == histories and report['histories_sha256'] == sha(out/'histories.json'), 'search history differs')
        plan = {arm: {str(i): select_confirmation(histories[arm][str(i)], m['confirm_per_program'])
                      for i in m['programs']} for arm in ARMS}
        need(read(out/'confirmation-plan.json') == plan and report['confirmation_plan_sha256'] == sha(out/'confirmation-plan.json'), 'fresh-seed selection differs')
        confirmation = {arm: {str(i): [self.pair(i, next(c for c in pools[i] if c['id'] == cid),
                        m['confirmation_seed'], f'confirmation/{arm}/p{i}/{j}')
                        for j, cid in enumerate(plan[arm][str(i)])] for i in m['programs']} for arm in ARMS}
        need(report['confirmation'] == confirmation and report['status'] == 'finished', 'terminal results differ')
        need(set(out.rglob('pair.json')) == self.expected_pairs, 'unaccounted physical pair')
        need(set((out/'search').rglob('decision.json')) == self.expected_decisions, 'unaccounted search decision')
        return {'schema': 'counterexample-acquisition-audit-v1', 'audit_valid': True, 'complete_valid': True,
                'manifest_sha256': m['sha256'], 'results_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
                'native_replay_auditor_sha256': sha(ROOT/'scripts/report_monitor_factorial.py'),
                **self.finish_native(report), 'shared': shared, 'histories': histories,
                'confirmation': confirmation, 'episode_rows': self.episodes,
                'scope': 'adaptive physical acquisition versus random, fixed historical pair, fresh-seed confirmation, no joint or transfer claim'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    try: result = AcquisitionAudit(args.root.resolve()).run()
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('shared', 'histories', 'confirmation', 'episode_rows')}))
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
