"""Reconstruct native group search, paired learning, calibration and evaluation."""
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_skill_probe_coverage_snapshot import audit as execution_audit
from scripts.run_skill_probe_coverage import ARMS, summary
from repro.skill_probe_coverage.selection import probe_plan
from scripts.report_monitor_factorial import need
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.skill_group_learning_v3.proposal import SYSTEM, TOOL, validate_population
from repro.skill_group_learning_v3.engine import application, control_parity
from repro.skill_group_learning_v3.evidence import group_events, select_points, paired_sample, structure_metrics, select_candidate
from repro.skill_group_learning_v3.search import catalog, feedback_view, rows_for, fixed_plan, ATOMIC
from repro.skill_groups.routing import fit_router
from repro.monitor_factorial.learning import fitness
from repro.adaptive_monitor.scenarios import specification


class Audit:
    def __init__(self, out):
        self.out = out
        self.m = verify_seal(read(out/'manifest.json'))
        self.report = read(out/'results.json')
        need(self.report['status'] == 'finished', 'terminal study required')
        self.execution = execution_audit(out)
        self.budget = BudgetLedger(out/'budget', self.m['limits'], owner=self.m['budget_owner']).summary()
        need(self.budget['unsettled'] == 0, 'terminal unsettled attempts')
        self.verified = {r['path']: r for r in self.execution['episode_rows']}
        self.episodes, self.models, self.jobs, self.apps, self.matrices, self.auxiliary, self.accounted = set(), set(), set(), set(), set(), set(), set()
        self.records = []
        self.splits = {s: [c for c in self.m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}

    def expect(self, path, value):
        need(read(self.out/path) == value, 'reconstruction differs: '+path)
        self.auxiliary.add(path)
        return value

    def episode(self, case, label, program):
        out, m = self.out, self.m
        dest = out/label/case['id']
        rel = dest.relative_to(out).as_posix()
        need(rel in self.verified and rel not in self.episodes, 'unverified or repeated physical execution: '+rel)
        self.episodes.add(rel)
        jp = dest.parent/(dest.name+'-job.json')
        self.jobs.add(jp)
        job = read(jp)
        self.accounted.add(job['claim']['sha256'])
        spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
        need(job['program'] == program and job['policy'] is None and job['scenario_parameters'] == case['parameters'], 'program/scenario differs')
        need(job['case'] == {'id': rel, 'seed': case['seed'], 'condition': spec['condition']}, 'case identity differs')
        need(job['model_timeout_s'] == m['model_timeout_s'], 'model deadline differs')
        result = read(dest/'result.json') if (dest/'result.json').exists() else None
        return {'result': result, 'valid': self.verified[rel]['valid'], 'receipt': read(dest/'receipt.json'),
                'model_wall_s': 0 if result and result['model_calls'] == 0 else None,
                'result_path': rel+'/result.json'}

    def matrix(self, cases, label, candidate, policy, ref):
        apps = {}
        for i in sorted({c['program'] for c in cases}):
            app = application(read(self.out/'parents'/f'{i}.json'), candidate, policy, ref)
            path = f'applications/{label}/{i}.json'
            self.expect(path, app)
            self.apps.add(self.out/path)
            apps[i] = app
        rows = {c['id']: self.episode(c, label, apps[c['program']]['program']) for c in cases}
        path = 'matrices/'+label+'.json'
        self.expect(path, rows)
        self.matrices.add(self.out/path)
        return rows, apps

    def acquire(self, cases, label, candidate, ref, original, *, fit, selector=None):
        observed, apps = self.matrix(cases, 'development/'+label+'/observed', candidate,
                                     {'kind': 'fixed', 'version': 'original'}, ref)
        parity = all(app['kind'] == 'compiled' for app in apps.values()) and control_parity(self.out, original, observed)
        self.expect('learning/'+label+'/parity.json', {'valid': parity})
        if not parity:
            record = {'status': 'invalid_group_parity', 'candidate': candidate, 'ref': ref, 'observed': observed}
            return self.expect('learning/'+label+'/record.json', record)
        observations = {c['id']: group_events(self.out, observed[c['id']]) for c in cases}
        selector = label if selector is None else selector
        if selector == 'guard_feasible':
            plan = probe_plan(cases, candidate, observations, self.m['checkpoint_cap_per_case'])
            versions = {v['id']: v for v in candidate['versions']}
            jobs = [(j['case'], j['point'], versions[j['version']]) for j in plan['jobs']]
        elif selector == 'temporal':
            selected = {c['id']: select_points(observations[c['id']], self.m['checkpoint_cap_per_case']) for c in cases}
            jobs = [(c, p, v) for c in cases for p in selected[c['id']] for v in candidate['versions'] if v['scope'] == p['group']['scope']]
            plan = {'selected': selected, 'jobs': [{'case': c, 'point': p, 'version': v['id']} for c, p, v in jobs]}
        else: raise ValueError('undeclared acquisition arm')
        self.expect('learning/'+label+'/probe-plan.json', plan)
        probe_apps, interventions = {}, []
        for c, point, version in jobs:
            key = (c['program'], point['index'], version['id'])
            if key not in probe_apps:
                app = application(read(self.out/'parents'/f'{c["program"]}.json'), candidate,
                    {'kind': 'probe', 'index': point['index'], 'version': version['id']}, ref)
                need(app['kind'] == 'compiled', 'uncompiled development probe')
                path = f'applications/development/{label}/probe-{point["index"]}-{version["id"]}/{c["program"]}.json'
                self.expect(path, app)
                self.apps.add(self.out/path)
                probe_apps[key] = app
            row = self.episode(c, f'development/{label}/probe-{point["index"]}-{version["id"]}', probe_apps[key]['program'])
            sample, reason = paired_sample(self.out, c, version, point, observed[c['id']], row, label)
            interventions.append({'case': c['id'], 'point': point, 'version': version['id'], 'row': row,
                                  'sample': sample, 'excluded_reason': reason})
        self.expect('learning/'+label+'/probe-results.json', interventions)
        samples = [v['sample'] for v in interventions if v['sample'] is not None]
        self.expect('learning/'+label+'/samples.json', samples)
        fixed = {}
        for version in candidate['versions']:
            fixed[version['id']], _ = self.matrix(cases, f'development/{label}/fixed-{version["id"]}', candidate,
                                                  {'kind': 'fixed', 'version': version['id']}, ref)
        scores = {key: fitness(rows, original) for key, rows in fixed.items()}
        eligible = [key for key, value in scores.items() if value['eligible']]
        best = min(eligible, key=lambda key: (-scores[key]['successes'], scores[key]['regressions'], -scores[key]['utility'], key)) if eligible else None
        model = learned = None
        if fit:
            model = fit_router(samples)
            self.expect('learning/'+label+'/value-model.json', model)
            learned, _ = self.matrix(cases, 'development/'+label+'/learned', candidate,
                                    {'kind': 'learned', 'models': model['models'], 'threshold': 0.}, ref)
        all_rows = [*observed.values(), *[r['row'] for r in interventions], *[r for rows in fixed.values() for r in rows.values()],
                    *([] if learned is None else learned.values())]
        known = all(r.get('result') and r['result'].get('env_steps') is not None and r['result'].get('public_state_queries') is not None for r in all_rows)
        cost = sum(r['result']['env_steps']+2*r['result']['public_state_queries'] for r in all_rows) if known else None
        record = {'status': 'valid_candidate', 'candidate': candidate, 'ref': ref, 'label': label, 'observed': observed,
            'fixed': fixed, 'fixed_scores': scores, 'best_fixed_version': best, 'learned': learned, 'model': model,
            'learned_score': fitness(learned, original) if learned is not None else None,
            'samples_path': f'learning/{label}/samples.json', 'metrics': structure_metrics(apps, samples),
            'native_validation_attempts': len(all_rows), 'validation_resource_units': cost,
            'scope': 'full paid group-version trials; original parity and single-group physical prefixes verified; shared source/model history is accounted separately'}
        self.expect('learning/'+label+'/record.json', record)
        self.records.append({'label': label, 'samples': len(samples), 'native_attempts': len(all_rows),
                             'best_fixed': best, 'fixed_scores': scores, 'learned_score': record['learned_score']})
        return record

    def run(self):
        out, m = self.out, self.m
        need(m['arms'] == list(ARMS) and all(c['split'] == 'development' for c in m['cases']), 'acquisition scope differs')
        need(self.budget['consumed']['model_call'] == 0, 'unexpected model cost')
        original, _ = self.matrix(m['cases'], 'development/original', None, None, None)
        seed = read(out/'seed-candidate.json')
        scores = {}
        for label in ARMS:
            record = self.acquire(m['cases'], label, seed['candidate'], seed['ref'], original, fit=True)
            scores[label] = summary(out, record)
        expected = {'schema': 'skill-probe-coverage-results-v1', 'status': 'finished',
            'manifest_sha256': m['sha256'], 'scores': scores, 'budget': self.budget}
        self.expect('results.json', expected)
        need(self.episodes == set(self.verified), 'unaccounted physical execution')
        need(not self.execution['model_results'], 'unaccounted model request')
        need(self.accounted == {e['claim']['sha256'] for e in self.budget['attempts']}, 'unaccounted cost claim')
        need(self.jobs == set(out.rglob('*-job.json')), 'unaccounted job')
        need(self.apps == set((out/'applications').rglob('*.json')), 'unaccounted application')
        need(self.matrices == set((out/'matrices').rglob('*.json')), 'unaccounted matrix')
        need(set((out/'learning').rglob('*.json')) <= {out/p for p in self.auxiliary}, 'unaccounted learning artifact')
        return {'schema': 'skill-probe-coverage-audit-v1', 'audit_valid': True,
            'manifest_sha256': m['sha256'], 'results_sha256': sha(out/'results.json'),
            'auditor_sha256': sha(__file__), 'execution_auditor_sha256': sha(ROOT/'scripts/audit_skill_probe_coverage_snapshot.py'),
            'execution': self.execution, 'learning_records': self.records, 'scores': scores,
            'learning_artifact_sha256': {p: sha(out/p) for p in sorted(self.auxiliary) if p.startswith('learning/')},
            'scope': 'paid native execution, version-specific acquisition, paired prefixes, complete continuation, competence refit and cost reconstruction; exposed development only'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = Audit(args.root.resolve()).run()
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('execution', 'learning_records')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
