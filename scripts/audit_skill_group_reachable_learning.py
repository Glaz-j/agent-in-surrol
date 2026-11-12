"""Learning reconstruction mixin for the corrective native skill implementation."""
from repro.program_learning.artifacts import read, sha
from repro.skill_group_reachable.engine import application, control_parity
from repro.skill_probe_coverage.selection import probe_plan
from repro.skill_group_learning_v3.evidence import group_events, select_points, paired_sample, structure_metrics
from repro.skill_groups.routing import fit_router
from repro.monitor_factorial.learning import fitness
from repro.adaptive_monitor.scenarios import specification
from scripts.report_monitor_factorial import need


class Audit:
    """Concrete study auditors supply the verified execution snapshot and ledger."""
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

