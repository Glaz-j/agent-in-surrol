"""Reconstruct joint acquisition, fitting, selection and all native executions.

--prefix audits only completed search records observed before the execution
snapshot. It cannot certify calibration, evaluation, or whole-study completion.
Neither mode runs physics, writes into the study, or calls a model.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_adaptive_monitor_snapshot import audit as execution_audit
from scripts.run_adaptive_monitor_factorial import proposal_view, BRANCHES
from scripts.run_monitor_factorial import NONE, FIXED, NOOP, points, select_points, priority, sample, pair_check
from scripts.report_monitor_factorial import need
from repro.program_learning.artifacts import read, write_new, sha, digest, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.adaptive_monitor.engine import application, physical_parity, NO_CUT
from repro.adaptive_monitor.scenarios import specification, ECM
from repro.adaptive_monitor.proposal import SYSTEM, TOOL, validate_population
from repro.adaptive_monitor.acquisition import choose as acquire_choice
from repro.adaptive_monitor.evidence import observed_alarms, pair_value, risk_summary
from repro.adaptive_monitor.selection import select, calibrate
from repro.monitor_factorial.learning import fitness, fit_values, learned_policy, archive
from repro.counterexample_search.domain import pool


class Audit:
    def __init__(self, out, prefix=False):
        self.out = out
        self.m = verify_seal(read(out/'manifest.json'))
        self.prefix = prefix
        if not prefix: need(read(out/'results.json')['status'] == 'finished', 'terminal results required; use --prefix for live evidence')
        # Capture completed records BEFORE auditing the live ledger. Later
        # arrivals cannot accidentally widen this prefix to unaudited attempts.
        self.completed = {p.relative_to(out).as_posix() for p in (out/'learning').rglob('record.json')}
        self.execution = execution_audit(out)
        self.verified = {e['path']: e for e in self.execution['episode_rows']}
        self.models = {r['path']: r for r in self.execution['model_results']}
        self.jobs, self.apps, self.matrices, self.episodes = set(), set(), set(), set()
        self.online_models, self.proposals, self.records, self.auxiliary = set(), set(), [], set()
        self.accounted = set()
        self.terminal_budget = None if prefix else BudgetLedger(out/'budget', self.m['limits'], owner=self.m['budget_owner']).summary()
        self.splits = {s: [c for c in self.m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}
        for i in range(3):
            parent = read(out/'parents'/f'{i}.json')
            need(read(out/'pools'/f'{i}.json') == pool(parent['task'], parent['max_episode_steps']), 'counterexample pool differs')

    def expect(self, path, value):
        need(read(self.out/path) == value, 'reconstruction differs: '+path)
        self.auxiliary.add(path)
        return value

    def episode(self, c, label, program, policy):
        out, m = self.out, self.m
        dest = out/label/c['id']
        rel = dest.relative_to(out).as_posix()
        need(rel in self.verified and rel not in self.episodes, 'unverified or repeated physical attempt: '+rel)
        self.episodes.add(rel)
        jp = dest.parent/(dest.name+'-job.json')
        job = read(jp)
        self.jobs.add(jp)
        self.accounted.add(job['claim']['sha256'])
        spec = specification(c['parameters'], program['task'], program['max_episode_steps'])
        need(job['program'] == program and job['policy'] == policy and job['scenario_parameters'] == c['parameters'], 'candidate/policy/scenario differs')
        need(job['case'] == {'id': rel, 'seed': c['seed'], 'condition': spec['condition']}, 'physical case differs')
        need(job['model_timeout_s'] == m['model_timeout_s'], 'runtime model deadline differs')
        r = read(dest/'result.json') if (dest/'result.json').exists() else None
        rec = read(dest/'receipt.json')
        models = [p.parent for p in sorted((dest/'allocation/models').glob('*/result.json'))]
        for p in models:
            key = p.relative_to(out).as_posix()
            need(key in self.models and key not in self.online_models, 'unverified or repeated online model attempt')
            self.online_models.add(key)
            self.accounted.add(read(p/'claim.json')['sha256'])
        wall = sum(read(p/'result.json')['wall_s'] for p in models) if r and len(models) == r['model_calls'] else None
        row = {'result': r, 'valid': rec['valid'], 'receipt': rec, 'model_wall_s': wall,
               'result_path': (dest/'result.json').relative_to(out).as_posix()}
        need(row['valid'] == self.verified[rel]['valid'], 'execution snapshot validity differs')
        return row

    def matrix(self, cases, label, candidate, policy, ref):
        programs, rows = {}, {}
        for i in sorted({c['program'] for c in cases}):
            app = application(read(self.out/'parents'/f'{i}.json'), candidate, ref)
            path = self.out/'applications'/label/f'{i}.json'
            need(read(path) == app, 'candidate compilation differs: '+path.relative_to(self.out).as_posix())
            self.apps.add(path)
            if 'program' in app: programs[i] = app['program']
        for c in cases:
            if c['program'] not in programs:
                rows[c['id']] = {'valid': False, 'result': None, 'model_wall_s': None, 'compilation_error': True}
            else:
                program = programs[c['program']]
                effective = None if candidate is None or program['task'] in ECM else policy
                rows[c['id']] = self.episode(c, label, program, effective)
        path = self.out/'matrices'/(label+'.json')
        need(read(path) == rows, 'matrix reconstruction differs: '+label)
        self.matrices.add(path)
        return rows

    def probes(self, cases, pid, stage, control, programs, models):
        selected = {c['id']: select_points(points(self.out, control[c['id']]), self.m['checkpoint_cap_per_case']) for c in cases}
        jobs = []
        for c in cases:
            for point in selected[c['id']]:
                for action in ('check', 'repair', 'refresh'):
                    if action == 'refresh' and point['features'][7] <= .5: continue
                    jobs.append((c, point, action))
        if models:
            for i in range(3):
                options = [(c, p) for c in cases if c['program'] == i for p in selected[c['id']]]
                if options:
                    c, p = min(options, key=lambda cp: (bool(control[cp[0]['id']]['result']['success']), priority(cp[1]), cp[0]['id'], cp[1]['index']))
                    jobs.append((c, p, 'model'))
        base = f'learning/{pid}/{stage}'
        self.expect(base+'/probe-plan.json', {'selected': selected, 'jobs': [{'case': c, 'point': p, 'action': a} for c, p, a in jobs]})
        results = []
        for c, p, action in jobs:
            label = f'development/{pid}/{stage}/probe-{p["index"]}-{action}'
            row = self.episode(c, label, programs[c['program']], {'kind': 'probe', 'checkpoint': p['index'],
                'action': action, 'max_model_calls': int(action == 'model')})
            value, reason = sample(self.out, c, action, p, control[c['id']], row, pid+'/'+stage)
            results.append({'case': c['id'], 'point': p, 'action': action, 'row': row, 'sample': value, 'excluded_reason': reason})
        self.expect(base+'/probe-results.json', results)
        return [r['sample'] for r in results if r['sample'] is not None]

    def pair(self, c, left, right, label):
        if left['valid'] and right['valid']: pair_check(left['result'], right['result'])
        evidence = observed_alarms((self.out/right['result_path']).parent) if right['valid'] else None
        value = pair_value(left, right, evidence)
        r = {'program': c['program'], 'candidate': c['condition'], 'seed': c['seed'],
             'rows': {'control': left, 'monitored': right}, 'monitor_events': evidence, 'evidence': value}
        path = label+'/pair.json'
        self.expect(path, r)
        return {'candidate': c['condition'], **value, 'pair_path': path, 'pair_sha256': sha(self.out/path)}

    def acquire(self, pid, candidate, ref, original, branch):
        out, m, dev = self.out, self.m, self.splits['development']
        base = 'development/'+pid
        control = self.matrix(dev, base+'/none', candidate, NONE, ref)
        if pid != 'seed':
            unsplit = self.matrix(dev, base+'/unsplit', {**candidate, 'layout': NO_CUT}, NONE, ref)
            parity = physical_parity(out, control, unsplit)
            self.expect('learning/'+pid+'/parity.json', {'valid': parity})
            if not parity:
                r = {'status': 'invalid_layout_parity', 'candidate': candidate, 'pid': pid, 'ref': ref}
                self.expect('learning/'+pid+'/record.json', r)
                self.records.append({'pid': pid, 'status': r['status']})
                return r
        fixed = self.matrix(dev, base+'/fixed', candidate, FIXED, ref)
        programs = {i: read(out/'applications'/base/'none'/f'{i}.json')['program'] for i in range(3)}
        samples = self.probes(dev, pid, 'warm', control, programs, True)
        warm_model = fit_values(samples) if branch in ('seed', 'joint') else None
        if warm_model is not None: self.expect('learning/'+pid+'/warm-model.json', warm_model)
        search_policy = learned_policy(warm_model) if branch == 'joint' else FIXED
        warm_search = self.matrix(dev, base+'/warm_search', candidate, search_policy, ref) if branch == 'joint' else fixed
        histories = {i: [] for i in range(3)}
        for c in dev:
            histories[c['program']].append(self.pair(c, control[c['id']], warm_search[c['id']], f'acquisition/{pid}/warm/'+c['id']))
        new_cases, new_control = [], {}
        if branch != 'seed':
            self.expect('learning/'+pid+'/acquisition-policy.json', search_policy)
            for i in range(3):
                candidates = read(out/'pools'/f'{i}.json')
                parent = read(out/'parents'/f'{i}.json')
                for step in range(m['acquisition_rounds']):
                    d = acquire_choice(candidates, histories[i], mode='random' if branch == 'random_search' else 'adaptive',
                        random_seed=m['random_seed']+100*i+step, horizon=parent['max_episode_steps'])
                    label = f'acquisition/{pid}/p{i}/round{step}'
                    self.expect(label+'/decision.json', d)
                    selected = next(c for c in candidates if c['id'] == d['selected'])
                    c = {'id': f'adaptive-p{i}-round{step}', 'split': 'acquisition', 'program': i,
                         'seed': m['development_seed'], 'condition': selected['id'], 'parameters': selected['parameters'],
                         'cluster': f'p{i}-s{m["development_seed"]}'}
                    self.expect(label+'/case.json', c)
                    left = self.episode(c, label+'/none', programs[i], NONE)
                    right = self.episode(c, label+'/monitored', programs[i], search_policy)
                    histories[i].append(self.pair(c, left, right, label))
                    new_cases.append(c)
                    new_control[c['id']] = left
            samples += self.probes(new_cases, pid, 'acquired', new_control, programs, False)
        self.expect('learning/'+pid+'/histories.json', {str(k): v for k, v in histories.items()})
        self.expect('learning/'+pid+'/samples.json', samples)
        model = fit_values(samples) if branch in ('seed', 'joint') else None
        if model is not None: self.expect('learning/'+pid+'/value-model.json', model)
        policy = learned_policy(model) if model is not None else {'kind': 'periodic', 'max_model_calls': 0}
        aux = self.matrix(dev, base+'/aux', candidate, policy, ref)
        record = {'status': 'valid_candidate', 'candidate': candidate, 'ref': ref, 'pid': pid,
            'none': control, 'fixed': fixed, 'aux': aux, 'model': model,
            'fixed_score': fitness(fixed, original), 'aux_score': fitness(aux, original),
            'fixed_risk': risk_summary(out, fixed), 'aux_risk': risk_summary(out, aux),
            'samples_path': f'learning/{pid}/samples.json', 'histories_path': f'learning/{pid}/histories.json'}
        self.expect('learning/'+pid+'/record.json', record)
        self.records.append({'pid': pid, 'status': record['status'], 'samples': len(samples),
            'scene_clusters': len({s['cluster'] for s in samples}), 'acquired_pairs': len(new_cases),
            'fixed_score': record['fixed_score'], 'aux_score': record['aux_score']})
        return record

    def proposal(self, records, branch, rnd):
        for examples, chars in ((3, 4000), (2, 2500), (1, 1200)):
            view = proposal_view(self.out, records, branch, rnd, examples=examples, chars=chars)
            raw = request_bytes([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], TOOL)
            if len(raw) <= 128000: break
        need(len(raw) <= 128000, 'proposal exceeds request cap')
        base = f'search/{branch}/round{rnd}'
        self.expect(base+'/view.json', view)
        need((self.out/base/'request.planned.json').read_bytes() == (self.out/base/'proposal/request.body.json').read_bytes() == raw, 'proposal view differs')
        key = base+'/proposal'
        need(key in self.models and key not in self.proposals, 'unverified or repeated search request')
        self.proposals.add(key)
        self.accounted.add(read(self.out/key/'claim.json')['sha256'])
        result = read(self.out/key/'result.json')
        if result['status'] != 'valid_proposal': return [], None
        value = validate_population(read(self.out/key/'submission.json'), used_ids=[r['candidate']['pair']['id'] for r in records.values()])
        ref = {'path': (self.out/key/'submission.json').relative_to(ROOT).as_posix(), 'sha256': sha(self.out/key/'submission.json')}
        return value['candidates'], ref

    def selection(self, branch, records, original, original_risk):
        key, rk = ('aux_score', 'aux_risk') if branch == 'joint' else ('fixed_score', 'fixed_risk')
        scores, risks = {'original': fitness(original, original)}, {'original': original_risk}
        for name, r in records.items():
            if r.get('status') == 'valid_candidate': scores[name], risks[name] = r[key], r[rk]
        selected = select(scores, risks)
        need(selected is not None, 'no eligible selection')
        self.expect('search/'+branch+'/selection.json', {'selected': selected, 'scores': scores, 'risks': risks, 'cost_quality_archive': archive(scores)})
        return {'candidate': None, 'ref': None, 'model': None, 'pid': 'original', 'samples_path': None} if selected == 'original' else records[selected]

    def checkpoint_budget(self):
        b = self.terminal_budget
        rows = [r for r in b['attempts'] if r['claim']['sha256'] in self.accounted]
        need(len(rows) == len(self.accounted), 'checkpoint contains uncharged attempt')
        return {'owner': b['owner'], 'limits': b['limits'],
            'consumed': {kind: sum(r['claim']['kind'] == kind for r in rows) for kind in b['limits']},
            'unsettled': sum(r['receipt'] is None for r in rows), 'attempts': rows}

    def finish(self, full, **extra):
        execution = self.execution
        return {'schema': 'adaptive-monitor-factorial-audit-v1', 'audit_valid': True, 'complete_valid': full,
            'manifest_sha256': self.m['sha256'], 'auditor_sha256': sha(__file__),
            'execution_auditor_sha256': sha(ROOT/'scripts/audit_adaptive_monitor_snapshot.py'),
            'execution_snapshot': {k: v for k, v in execution.items() if k not in ('episode_rows', 'model_results')},
            'physical_attempts': execution['physical_attempts_verified'], 'invalid_executions': execution['invalid_executions'],
            'model_attempts': execution['model_attempts_verified'], 'known_tokens': execution['known_tokens'],
            'unknown_token_attempts': execution['unknown_token_attempts'],
            'simulation_steps': sum(e['steps'] or 0 for e in execution['episode_rows']),
            'state_queries': sum(e['queries'] or 0 for e in execution['episode_rows']),
            'learning_records': self.records, 'learning_physical_attempts_reconstructed': len(self.episodes),
            'episode_rows': execution['episode_rows'], 'model_results': execution['model_results'],
            'scope': 'complete execution/acquisition/fitting/selection/calibration/evaluation audit' if full else
                     'completed search prefix and settled execution snapshot only; not final calibration/evaluation evidence', **extra}

    def run(self):
        out, m, dev = self.out, self.m, self.splits['development']
        if self.prefix and 'learning/seed/record.json' not in self.completed:
            return self.finish(False, pending='seed')
        original = self.matrix(dev, 'parity/original', None, None, None)
        maximal = self.matrix(dev, 'parity/maximal', {'pair': NOOP, 'layout': {
            'priority_expression': 'move + grip + observe + both', 'max_new_boundaries': 12}}, NONE, {'kind': 'maximal_layout_parity'})
        need(physical_parity(out, original, maximal), 'maximal layout changes native physics')
        self.expect('parity.json', {'valid': True, 'episodes': 18})
        original_risk = risk_summary(out, original)
        seed = read(out/'seed-candidate.json')
        common = self.acquire('seed', seed, m['prior_ref'], original, 'seed')
        branches = {}
        for branch in BRANCHES:
            records = {'seed': common}
            for rnd in range(m['rounds']):
                if self.prefix and f'search/{branch}/round{rnd}/proposal' not in self.models:
                    return self.finish(False, pending=f'{branch}/round{rnd}')
                candidates, ref = self.proposal(records, branch, rnd)
                for candidate in candidates:
                    name = candidate['pair']['id']
                    pid = branch+'/'+name
                    if self.prefix and 'learning/'+pid+'/record.json' not in self.completed:
                        return self.finish(False, pending=pid)
                    records[name] = self.acquire(pid, candidate, ref, original, branch)
            if self.prefix and not (out/'search'/branch/'selection.json').exists():
                return self.finish(False, pending=branch+'/selection')
            branches[branch] = self.selection(branch, records, original, original_risk)
        if self.prefix: return self.finish(False, pending='calibration_and_evaluation')
        a = branches['A']
        stack_model = fit_values(read(out/a['samples_path'])) if a['samples_path'] else None
        self.expect('stack-fit.json', {'A_selection_sha256': sha(out/'search/A/selection.json'), 'model': stack_model,
            'source_samples_sha256': sha(out/a['samples_path']) if a['samples_path'] else None})
        learned = {'B': (common, common['model']), 'stack': (a, stack_model), 'joint': (branches['joint'], branches['joint']['model'])}
        calibrated = {}
        for name, (record, model) in learned.items():
            if record['candidate'] is None:
                calibrated[name] = None
                self.expect('calibration/'+name+'/selection.json', {'fallback': 'original', 'threshold': None})
                continue
            reference = self.matrix(self.splits['calibration'], f'calibration/{name}/fixed', record['candidate'], FIXED, record['ref'])
            options = {t: self.matrix(self.splits['calibration'], f'calibration/{name}/t{t}', record['candidate'], learned_policy(model, t), record['ref']) for t in m['thresholds']}
            decision = calibrate(out, options, reference)
            self.expect('calibration/'+name+'/selection.json', decision)
            calibrated[name] = FIXED if decision['threshold'] is None else learned_policy(model, decision['threshold'])
        plans = {'original': {'candidate': None, 'policy': None, 'ref': None},
                 'seed_fixed': {'candidate': seed, 'policy': FIXED, 'ref': m['prior_ref']}}
        for name in ('A', 'random_search'):
            record = branches[name]
            plans[name] = {'candidate': record['candidate'], 'policy': FIXED if record['candidate'] else None, 'ref': record['ref']}
        for name, (record, model) in learned.items():
            plans[name] = {'candidate': record['candidate'], 'policy': calibrated[name], 'ref': record['ref']}
        control = branches['joint'] if branches['joint']['candidate'] is not None else common
        for name in ('threshold', 'periodic', 'direct_replan'):
            plans[name] = {'candidate': control['candidate'], 'ref': control['ref'], 'policy': {'kind': name, 'max_model_calls': int(name == 'direct_replan')}}
        self.expect('evaluation-plan.json', plans)
        evaluation, scores, risks = {}, {}, {}
        for name, plan in plans.items():
            evaluation[name] = self.matrix(self.splits['evaluation'], 'evaluation/'+name, plan['candidate'], plan['policy'], plan['ref'])
            scores[name] = fitness(evaluation[name], evaluation['original'])
            risks[name] = risk_summary(out, evaluation[name])
            checkpoint = read(out/'checkpoints'/f'evaluation-{name}.json')
            need(checkpoint == {'score': scores[name], 'risk': risks[name], 'budget': self.checkpoint_budget()}, 'evaluation checkpoint/budget differs')
        budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
        need(budget['unsettled'] == 0 and self.execution['pending_at_start'] == 0, 'unfinished claims')
        need(len(budget['attempts']) == len(self.verified)+len(self.models), 'ledger changed during terminal audit')
        self.expect('results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'evaluation_plan_sha256': sha(out/'evaluation-plan.json'), 'scores': scores, 'risks': risks, 'budget': budget})
        need(self.episodes == set(self.verified), 'unaccounted physical attempts')
        need(self.proposals | self.online_models == set(self.models), 'unaccounted model attempts')
        need(set(out.rglob('*-job.json')) == self.jobs, 'unexpected physical jobs')
        need(set((out/'applications').rglob('*.json')) == self.apps, 'unexpected application artifacts')
        need(set((out/'matrices').rglob('*.json')) == self.matrices, 'unexpected matrices')
        need(set((out/'checkpoints').glob('*.json')) == {out/'checkpoints'/f'evaluation-{n}.json' for n in plans}, 'unexpected evaluation checkpoints')
        need({p for p in (out/'acquisition').rglob('*.json') if p.name in ('decision.json', 'case.json', 'pair.json')}
             == {out/p for p in self.auxiliary if p.startswith('acquisition/')}, 'unexpected acquisition artifacts')
        for folder in ('learning', 'search', 'calibration'):
            expected = {out/p for p in self.auxiliary if p.startswith(folder+'/')}
            actual = {p for p in (out/folder).rglob('*.json') if not any(
                part in ('proposal', 'allocation', 'native_runtime', 'workspace', 'host_diagnostics') for part in p.relative_to(out).parts)
                and (folder == 'learning' or p.name in ('view.json', 'selection.json'))}
            need(expected == actual, 'unexpected learning/selection artifact in '+folder)
        return self.finish(True, results_sha256=sha(out/'results.json'), scores=scores, risks=risks,
                           selections={k: r['pid'] for k, r in branches.items()},
                           matrix_sha256={p.relative_to(out).as_posix(): sha(p) for p in sorted(self.matrices)})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--prefix', action='store_true')
    args = p.parse_args()
    try: result = Audit(args.root.resolve(), args.prefix).run()
    except Exception as exc:
        result = {'audit_valid': False, 'complete_valid': False, 'error_type': type(exc).__name__,
                  'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('episode_rows', 'model_results')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
