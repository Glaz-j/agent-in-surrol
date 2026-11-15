"""Check complete native compilation of fixed recovery controls on six sources."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, write_new, original_program, validate_program
from repro.recovery_native_sources.registry import registered
from repro.recovery_binding_learning.compiler import application, NONE
from repro.recovery_binding_learning.baseline_revision import PARTIAL
from repro.recovery_online_binding.compiler import application as online_application
from scripts import run_fresh_source_replay as replay
from scripts import run_binding_policy_preflight as binding

PROTOCOL = ROOT/'docs/recovery-fresh-source-controls-v1.md'
BASE = ROOT/'runs/recovery-binding-policy-preflight-v2-20261116/base.json'
ARMS = ('none', 'partial', 'xy', 'full', 'open_jaw')


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve()
    replay.verify(ROOT/'runs/recovery-fresh-source-replay-v1-20261116')
    base = read(BASE); ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    bodies = {'none': NONE, 'partial': PARTIAL,
              'xy': PARTIAL.replace("ops[index] = 'refresh'", "ops[index] = 'refresh_xy'")}
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with registered(replay.MAPPING):
        for source in (100, 101):
            for task in ('NeedlePick', 'PegTransfer', 'BiPegTransfer'):
                parent = original_program(source, task)
                for arm in ARMS:
                    row = {'source': source, 'task': task, 'arm': arm, 'parent_sha256': parent['sha256']}
                    try:
                        app = (online_application(parent, base, ref, arm) if arm in ('full', 'open_jaw')
                               else application(parent, base, ref, bodies[arm]))
                        validate_program(app['program'])
                    except Exception as exc:
                        row.update(status='compilation_rejected', error_type=type(exc).__name__, reason=str(exc))
                    else:
                        path = out/'applications'/f'{source}-{task}-{arm}.json'
                        write_new(path, app)
                        row.update(status='compiled', path=path.relative_to(ROOT).as_posix(), sha256=sha(path))
                    rows.append(row)
    inputs = [PROTOCOL, BASE, *[ROOT/path for path in replay.MAPPING.values()]]
    report = seal({'schema': 'fresh-source-control-compilation-v1',
        'implementation': {'replay': replay.implementation(), 'binding': binding.implementation(),
            'scripts/compile_fresh_source_controls.py': sha(__file__),
            'repro/recovery_binding_learning/baseline_revision.py': sha(ROOT/'repro/recovery_binding_learning/baseline_revision.py')},
        'inputs': {path.relative_to(ROOT).as_posix(): sha(path) for path in inputs},
        'rows': rows, 'source_denominator': 6, 'arm_denominator': 5, 'compiled': sum(r['status']=='compiled' for r in rows),
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Complete compiler and native checker eligibility; not runtime correctness or recovery transfer.'})
    write_new(out/'report.json', report)
    print(json.dumps({'compiled': report['compiled'], 'total': len(rows),
                      'rejections': [r for r in rows if r['status'] != 'compiled']}), flush=True)


if __name__ == '__main__': main()
