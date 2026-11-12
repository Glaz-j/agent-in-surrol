"""Reconstruct every sequential update, task-prefix view and sealed checkpoint."""
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_skill_group_reachable_learning import Audit as GroupAudit
from scripts.audit_skill_group_continual_v4_snapshot import audit as execution_audit
from scripts.report_monitor_factorial import need
from scripts.run_adaptive_monitor_controls import summarize
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.skill_group_reachable.continual import (BRANCHES, ORDERS, ORIGINAL, prefix, make_view,
    validate_update, choose_update, deployment, acceptance, FIXED_STRUCTURE, proposal_contract)


class Audit(GroupAudit):
    def __init__(self, out):
        self.out = out
        self.m = verify_seal(read(out/'manifest.json'))
        self.report = read(out/'results.json')
        need(self.report['status'] == 'finished', 'terminal continual study required')
        self.execution = execution_audit(out)
        self.budget = BudgetLedger(out/'budget', self.m['limits'], owner=self.m['budget_owner']).summary()
        need(self.budget['unsettled'] == 0, 'terminal unsettled attempts')
        self.verified = {r['path']: r for r in self.execution['episode_rows']}
        self.episodes, self.models, self.jobs, self.apps, self.matrices, self.auxiliary, self.accounted = set(), set(), set(), set(), set(), set(), set()
        self.records, self.stage_records = [], []
        self.splits = {s: [c for c in self.m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}

    def acquire(self, cases, label, candidate, ref, original, *, fit):
        return super().acquire(cases, label, candidate, ref, original, fit=fit, selector='guard_feasible')

    def paid_prefix(self):
        entries = [e for e in self.budget['attempts'] if e['claim']['sha256'] in self.accounted]
        for kind in self.m['limits']:
            slots = sorted(e['claim']['slot'] for e in entries if e['claim']['kind'] == kind)
            need(slots == list(range(len(slots))), 'checkpoint is not a chronological paid prefix')
        return {**self.budget, 'attempts': entries, 'unsettled': 0,
                'consumed': {kind: sum(e['claim']['kind'] == kind for e in entries) for kind in self.m['limits']}}

    def proposal(self, cases, incumbent, current, *, order_index, new_programs, branch, stage, label, rejected, registry):
        out, m = self.out, self.m
        namespace = 'o'+str(order_index)+'_'+branch+'_s'+str(stage)+'_'
        system, tool = proposal_contract(FIXED_STRUCTURE if branch == 'fixed' else None, candidate_prefix=namespace)
        for chars in (2400, 1200, 600):
            view = make_view(out, m, cases, incumbent, current, order_index=order_index,
                new_programs=new_programs, branch=branch, stage=stage, rejected=rejected, registry=registry, chars=chars)
            raw = request_bytes([{'role': 'system', 'content': system},
                                 {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], tool)
            if len(raw) <= 128000: break
        need(len(raw) <= 128000, 'oversized task-prefix view')
        base = 'search/'+label
        self.expect(base+'/view.json', view)
        need((out/base/'request.planned.json').read_bytes() == raw, 'planned task-prefix request differs')
        pd = out/base/'proposal'
        need((pd/'request.body.json').read_bytes() == raw, 'executed task-prefix request differs')
        self.models.add(pd.relative_to(out).as_posix())
        self.accounted.add(read(pd/'claim.json')['sha256'])
        result = read(pd/'result.json')
        parents = {i: read(out/'parents'/f'{i}.json') for i in sorted({c['program'] for c in cases})}
        if result['status'] != 'valid_proposal':
            rejection = {'status': result['status'], 'error_type': result['error_type'], 'stage': result['error_stage']}
            if result['error_stage'] == 'submission_validation':
                try:
                    response = read(pd/'response.body')
                    value = json.loads(response['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
                    validate_update(value, parents, current, branch, registry, candidate_prefix=namespace)
                except (ValueError, TypeError, KeyError, IndexError, SyntaxError) as exc:
                    rejection['validation_feedback'] = str(exc)[:400]
            self.expect(base+'/rejection.json', rejection)
            return [], None, rejection
        value = read(pd/'submission.json')
        validate_update(value, parents, current, branch, registry, candidate_prefix=namespace)
        ref = {'study_manifest_sha256': m['sha256'], 'path': (pd/'submission.json').relative_to(out).as_posix(),
               'sha256': sha(pd/'submission.json')}
        return value['candidates'], ref, None

    def stage(self, cases, calibration_cases, original, current, *, order_index, new_programs, branch, stage, label, rejected, registry):
        if current['candidate'] is None:
            incumbent = {c['id']: original[c['id']] for c in cases}
            incumbent_apps = {}
            self.expect('stages/'+label+'/incumbent-reference.json',
                        {'matrix': 'matrices/development/original.json', 'cases': [c['id'] for c in cases]})
        else:
            incumbent, incumbent_apps = self.matrix(cases, 'development/'+label+'/incumbent',
                                                   current['candidate'], current['policy'], current['ref'])
        reference = {c['id']: original[c['id']] for c in cases}
        values, ref, rejection = self.proposal(cases, incumbent, current, order_index=order_index,
            new_programs=new_programs, branch=branch, stage=stage, label=label, rejected=rejected, registry=registry)
        registry = {'candidate_ids': sorted(set(registry['candidate_ids']) | {c['id'] for c in values}),
                    'version_ids': sorted(set(registry['version_ids']) | {v['id'] for c in values for v in c['versions']})}
        records = {f'candidate{index}': self.acquire(cases, label+'/candidate'+str(index), value, ref,
                   reference, fit=branch != 'single') for index, value in enumerate(values)}
        decision = choose_update(records, incumbent, reference, incumbent_apps, branch)
        self.expect('stages/'+label+'/development-selection.json', decision)
        selected = decision['selected']
        if selected in (None, 'incumbent'):
            result = {'plan': current, 'development_selection': selected, 'accepted': False,
                      'reason': 'no eligible improved development candidate'}
        else:
            proposal = deployment(records[selected], branch)
            before, _ = self.matrix(calibration_cases, 'calibration/'+label+'/incumbent', current['candidate'], current['policy'], current['ref'])
            after, _ = self.matrix(calibration_cases, 'calibration/'+label+'/proposed', proposal['candidate'], proposal['policy'], proposal['ref'])
            gate = acceptance(before, after, [c['id'] for c in calibration_cases if c['program'] not in new_programs])
            self.expect('stages/'+label+'/calibration.json', gate)
            result = {'plan': proposal if gate['accepted'] else current, 'development_selection': selected,
                      'accepted': gate['accepted'], 'proposed_plan': proposal, 'calibration': gate}
        if result['plan']['candidate'] is not None:
            registry['candidate_ids'] = sorted(set(registry['candidate_ids']) | {result['plan']['candidate']['id']})
        self.expect('stages/'+label+'/checkpoint.json', {'result': result, 'registry': registry, 'budget': self.paid_prefix()})
        self.stage_records.append({'label': label, 'accepted': result['accepted'], 'development_selection': selected,
                                   'proposal_rejection': rejection})
        return result['plan'], rejection, registry

    def run(self):
        out, m = self.out, self.m
        need(m['orders'] == [[list(batch) for batch in order] for order in ORDERS], 'task arrival orders differ')
        need(m['branches'] == list(BRANCHES), 'continual controls differ')
        original, _ = self.matrix(self.splits['development'], 'development/original', None, None, None)
        checkpoints = {}
        for order_index, order in enumerate(m['orders']):
            for branch in m['branches']:
                current, rejected = copy.deepcopy(ORIGINAL), None
                registry = {'candidate_ids': [], 'version_ids': []}
                for stage, batch in enumerate(order):
                    label = f'order{order_index}/{branch}/stage{stage}'
                    seen = prefix(order, stage)
                    cases = [c for c in self.splits['development'] if c['program'] in seen]
                    calibration = [c for c in self.splits['calibration'] if c['order'] == order_index and c['stage'] == stage]
                    current, rejected, registry = self.stage(cases, calibration, original, current, order_index=order_index,
                        new_programs=batch, branch=branch, stage=stage, label=label, rejected=rejected, registry=registry)
                    checkpoints[label] = {'plan': copy.deepcopy(current), 'seen_programs': list(seen),
                                          'new_programs': batch, 'order': order_index, 'branch': branch, 'stage': stage}
        self.expect('evaluation-plan.json', seal({'checkpoints': checkpoints, 'budget_before_evaluation': self.paid_prefix()}))
        rows, _ = self.matrix(self.splits['evaluation'], 'evaluation/original', None, None, None)
        scores = {'original': summarize(rows, self.splits['evaluation'])}
        for label, checkpoint in checkpoints.items():
            plan = checkpoint['plan']
            rows, _ = self.matrix(self.splits['evaluation'], 'evaluation/'+label, plan['candidate'], plan['policy'], plan['ref'])
            scores[label] = summarize(rows, self.splits['evaluation'])
        self.expect('results.json', {'schema': 'skill-group-continual-results-v1', 'status': 'finished',
            'manifest_sha256': m['sha256'], 'scores': scores, 'budget': self.budget,
            'evaluation_plan_sha256': sha(out/'evaluation-plan.json')})
        need(self.episodes == set(self.verified), 'unaccounted physical execution')
        need(self.models == {r['path'] for r in self.execution['model_results']}, 'unaccounted model request')
        need(self.accounted == {e['claim']['sha256'] for e in self.budget['attempts']}, 'unaccounted cost claim')
        need(self.jobs == set(out.rglob('*-job.json')), 'unaccounted jobs')
        need(self.apps == set((out/'applications').rglob('*.json')), 'unaccounted applications')
        need(self.matrices == set((out/'matrices').rglob('*.json')), 'unaccounted matrices')
        for directory in ('learning', 'calibration', 'stages'):
            need(set((out/directory).rglob('*.json')) <= {out/p for p in self.auxiliary}, 'unaccounted '+directory+' artifact')
        for pattern in ('view.json', 'rejection.json'):
            need(set((out/'search').rglob(pattern)) <= {out/p for p in self.auxiliary}, 'unaccounted proposal evidence')
        return {'schema': 'skill-group-continual-audit-v4', 'audit_valid': True, 'continual_complete': True,
            'manifest_sha256': m['sha256'], 'results_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
            'execution_auditor_sha256': sha(ROOT/'scripts/audit_skill_group_continual_v4_snapshot.py'),
            'group_learning_auditor_sha256': sha(ROOT/'scripts/audit_skill_group_reachable_learning.py'),
            'execution': self.execution, 'learning_records': self.records, 'stages': self.stage_records, 'scores': scores,
            'matrix_sha256': {p.relative_to(out).as_posix(): sha(p) for p in sorted(self.matrices)},
            'checkpoint_sha256': {p.relative_to(out).as_posix(): sha(p) for p in sorted((out/'stages').rglob('checkpoint.json'))},
            'scope': 'all task-prefix proposals, retained-version registries, native paired learning, empirical regression gates, chronological paid checkpoints and sealed held-out evaluations reconstructed'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = Audit(args.root.resolve()).run()
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('execution', 'learning_records', 'stages', 'scores')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
