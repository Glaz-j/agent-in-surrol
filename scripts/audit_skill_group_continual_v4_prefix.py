"""Read-only reconstruction of completed sequential checkpoints during a live run."""
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.report_skill_group_continual_v4 import Audit as FullAudit
from scripts.audit_skill_group_continual_v4_snapshot import audit as execution_audit
from scripts.report_monitor_factorial import need
from repro.program_learning.artifacts import read, write_new, sha, verify_seal, seal
from repro.program_learning.budget import BudgetLedger
from repro.skill_group_reachable.continual import ORIGINAL, ORDERS, BRANCHES, prefix


class Pending(Exception):
    pass


class PrefixAudit(FullAudit):
    def __init__(self, out):
        self.out = out
        self.m = verify_seal(read(out/'manifest.json'))
        self.execution = execution_audit(out)
        self.budget = BudgetLedger(out/'budget', self.m['limits'], owner=self.m['budget_owner']).summary()
        self.verified = {r['path']: r for r in self.execution['episode_rows']}
        self.verified_models = {r['path'] for r in self.execution['model_results']}
        self.episodes, self.models, self.jobs, self.apps, self.matrices, self.auxiliary, self.accounted = set(), set(), set(), set(), set(), set(), set()
        self.records, self.stage_records = [], []
        self.splits = {s: [c for c in self.m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}

    def episode(self, case, label, program):
        path = label+'/'+case['id']
        if path not in self.verified: raise Pending('execution not in settled snapshot: '+path)
        return super().episode(case, label, program)

    def proposal(self, *args, **kwargs):
        path = 'search/'+kwargs['label']+'/proposal'
        if path not in self.verified_models: raise Pending('proposal not in settled snapshot: '+path)
        return super().proposal(*args, **kwargs)

    def stage(self, *args, **kwargs):
        path = self.out/'stages'/kwargs['label']/'checkpoint.json'
        if not path.exists(): raise Pending('checkpoint not complete: '+kwargs['label'])
        try: read(path)
        except json.JSONDecodeError: raise Pending('checkpoint still being written: '+kwargs['label'])
        return super().stage(*args, **kwargs)

    def run(self):
        out, m = self.out, self.m
        need(m['orders'] == [[list(batch) for batch in order] for order in ORDERS], 'arrival orders differ')
        need(m['branches'] == list(BRANCHES), 'continual branches differ')
        checkpoints, pending, evaluation_plan_verified = {}, None, False
        try:
            original, _ = self.matrix(self.splits['development'], 'development/original', None, None, None)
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
            if not (out/'evaluation-plan.json').exists(): raise Pending('evaluation plan not sealed yet')
            self.expect('evaluation-plan.json', seal({'checkpoints': checkpoints, 'budget_before_evaluation': self.paid_prefix()}))
            evaluation_plan_verified = True
        except Pending as exc:
            pending = str(exc)
        return {'schema': 'skill-group-continual-prefix-audit-v4', 'audit_valid': True, 'continual_complete': False,
            'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
            'full_auditor_sha256': sha(ROOT/'scripts/report_skill_group_continual_v4.py'),
            'acquisition_auditor_sha256': sha(ROOT/'scripts/audit_skill_group_reachable_learning.py'),
            'execution_auditor_sha256': sha(ROOT/'scripts/audit_skill_group_continual_v4_snapshot.py'),
            'execution_snapshot': self.execution, 'completed_checkpoints_reconstructed': len(checkpoints),
            'learning_native_attempts_reconstructed': len(self.episodes), 'learning_model_attempts_reconstructed': len(self.models),
            'evaluation_plan_verified': evaluation_plan_verified, 'stages': self.stage_records, 'learning_records': self.records,
            'pending': pending, 'scope': 'completed task-prefix learning, selection, version registry and paid checkpoints only; no final evaluation or continual benefit claim'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = PrefixAudit(args.root.resolve()).run()
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('execution_snapshot', 'learning_records', 'stages')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
