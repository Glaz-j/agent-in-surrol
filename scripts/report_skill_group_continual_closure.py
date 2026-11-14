"""Retain continual reconstruction and account for authenticated calibration JSON.

The frozen continual auditor checks its directory inventory inside run(), rather
than in finish(). Admit each physical episode only after its inherited semantic
reconstruction succeeds. The inherited terminal inventory check remains intact.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new
from scripts.report_skill_group_factorial_closure import physical_json_closure


def admit_episode(instance, relative):
    """Account only for calibration episodes already reconstructed and verified."""
    if not relative.startswith('calibration/'):
        return set()
    if relative not in instance.episodes or relative not in instance.verified:
        raise ValueError('calibration execution was not reconstructed and verified')
    dest = instance.out/relative
    job = dest.parent/(dest.name+'-job.json')
    if job not in instance.jobs:
        raise ValueError('calibration job was not reconstructed')
    paths = physical_json_closure(instance.out, relative, job)
    additional = paths - {instance.out/p for p in instance.auxiliary}
    instance.auxiliary.update(p.relative_to(instance.out).as_posix() for p in paths)
    return additional


def audit(out, version, prior=None):
    module = importlib.import_module('scripts.report_skill_group_continual_v'+str(version))
    if prior is not None:
        failed = read(prior)
        if failed.get('audit_valid') is not False or failed.get('message') != 'unaccounted calibration artifact':
            raise ValueError('prior audit must be the preserved matching inventory failure')
        if failed.get('auditor_sha256') != sha(module.__file__):
            raise ValueError('prior frozen auditor hash mismatch')

    class ClosureAudit(module.Audit):
        def __init__(self, root):
            self.calibration_files = set()
            self.calibration_episodes = set()
            super().__init__(root)

        def episode(self, case, label, program):
            row = super().episode(case, label, program)
            relative = (self.out/label/case['id']).relative_to(self.out).as_posix()
            additional = admit_episode(self, relative)
            if relative.startswith('calibration/'):
                self.calibration_episodes.add(relative)
                self.calibration_files.update(additional)
            return row

        def run(self):
            result = super().run()
            result['calibration_closure_amendment'] = {
                'schema': 'receipt-backed-continual-calibration-closure-v1',
                'supplemental_auditor_sha256': sha(__file__),
                'physical_closure_helper_sha256': sha(ROOT/'scripts/report_skill_group_factorial_closure.py'),
                'frozen_auditor_sha256': sha(module.__file__),
                'preserved_failure_path': prior.relative_to(ROOT).as_posix() if prior else None,
                'preserved_failure_sha256': sha(prior) if prior else None,
                'prior_status': 'preserved_inventory_failure' if prior else 'no_completed_prior_audit_supplied',
                'reconstructed_calibration_episodes': len(self.calibration_episodes),
                'additional_json_sha256': {p.relative_to(self.out).as_posix(): sha(p) for p in sorted(self.calibration_files)},
                'scope': 'All inherited reconstruction, task-prefix, checkpoint, cost and terminal inventory checks retained. Only receipt-authenticated physical calibration JSON and reconstructed jobs are added to the inventory after episode reconstruction.'}
            return result

    return ClosureAudit(out).run()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--version', type=int, choices=(3, 4), required=True)
    p.add_argument('--prior-audit', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise FileExistsError('refusing to replace an audit')
    try:
        result = audit(args.root.resolve(), args.version, args.prior_audit.resolve() if args.prior_audit else None)
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc),
                  'supplemental_auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: result.get(k) for k in ('audit_valid', 'continual_complete', 'error_type', 'message')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
