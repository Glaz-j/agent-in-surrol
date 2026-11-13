"""Supplement frozen factorial audits with receipt-backed calibration file accounting.

The frozen auditors reconstruct calibration executions, but their final directory
check only admits metadata reconstructed through expect(). Physical calibration
files and paid job files share that directory. This wrapper retains every frozen
check and additionally accounts for those already reconstructed physical files.
It neither changes a study nor accepts arbitrary files under an episode folder.
"""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new


def physical_json_closure(out, relative, job):
    """Return only JSON files authenticated by a reconstructed execution receipt."""
    dest = out/relative
    if not dest.resolve().is_relative_to(out.resolve()):
        raise ValueError('episode path escapes study')
    receipt = read(dest/'receipt.json')
    if sha(job) != receipt['job_sha256'] or sha(dest/'process.json') != receipt['process_sha256']:
        raise ValueError('calibration job/process receipt mismatch')
    paths = {job, dest/'receipt.json', dest/'process.json'}
    result_path = dest/'result.json'
    if result_path.exists():
        if sha(result_path) != receipt['result_sha256']:
            raise ValueError('calibration result receipt mismatch')
        paths.add(result_path)
        for name, expected in read(result_path)['evidence_sha256'].items():
            path = dest/name
            if Path(name).is_absolute() or not path.resolve().is_relative_to(dest.resolve()):
                raise ValueError('calibration evidence escapes episode')
            if sha(path) != expected:
                raise ValueError('calibration evidence hash mismatch: '+name)
            if path.suffix == '.json':
                paths.add(path)
    elif receipt['result_sha256'] is not None:
        raise ValueError('calibration result missing')
    return paths


def audit(out, version, prior):
    module = importlib.import_module('scripts.report_skill_group_factorial_v'+str(version))
    failed = read(prior)
    if failed.get('audit_valid') is not False or failed.get('message') != 'unaccounted calibration artifact':
        raise ValueError('requires the preserved matching frozen audit failure')
    if failed.get('auditor_sha256') != sha(module.__file__):
        raise ValueError('prior frozen auditor hash mismatch')

    class ClosureAudit(module.Audit):
        def finish(self, expected, complete):
            admitted = set()
            count = 0
            for relative in sorted(self.episodes):
                if not relative.startswith('calibration/'):
                    continue
                if relative not in self.verified:
                    raise ValueError('calibration execution was not verified')
                dest = self.out/relative
                job = dest.parent/(dest.name+'-job.json')
                if job not in self.jobs:
                    raise ValueError('calibration job was not reconstructed')
                admitted.update(physical_json_closure(self.out, relative, job))
                count += 1
            before = {self.out/p for p in self.auxiliary}
            uncovered = set((self.out/'calibration').rglob('*.json')) - before - admitted
            if uncovered:
                raise ValueError('unaccounted calibration files remain: '+', '.join(sorted(p.relative_to(self.out).as_posix() for p in uncovered)))
            self.auxiliary.update(p.relative_to(self.out).as_posix() for p in admitted)
            result = super().finish(expected, complete)
            result['calibration_closure_amendment'] = {
                'schema': 'receipt-backed-calibration-closure-v1',
                'supplemental_auditor_sha256': sha(__file__),
                'frozen_auditor_sha256': sha(module.__file__),
                'preserved_failure_path': prior.relative_to(ROOT).as_posix(),
                'preserved_failure_sha256': sha(prior),
                'reconstructed_calibration_episodes': count,
                'additional_json_sha256': {p.relative_to(self.out).as_posix(): sha(p) for p in sorted(admitted-before)},
                'scope': 'All frozen semantic, cost, selection and evaluation checks retained; only authenticated physical calibration JSON and already reconstructed jobs are added to the final artifact inventory.'}
            return result

    return ClosureAudit(out).run()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--version', choices=(3, 4, 5), type=int, required=True)
    parser.add_argument('--prior-audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError('refusing to replace an audit')
    try:
        result = audit(args.root.resolve(), args.version, args.prior_audit.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc),
                  'supplemental_auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: result.get(k) for k in ('audit_valid', 'factorial_complete', 'error_type', 'message')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
