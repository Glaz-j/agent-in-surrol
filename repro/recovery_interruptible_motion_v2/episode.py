"""Native recorded replay with instance-local angle-free motion segmentation."""
import argparse
from functools import partial
import json
from pathlib import Path
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read
from repro.program_learning.budget import BudgetLedger
from repro.recovery_native_sources.registry import registered
from repro.adaptive_monitor import episode as native
from repro.recovery_gripper_fault.scenarios import specification, GripperFaultRecorder
from pyrualean.hosts import surrol_native as host
from repro.recovery_interruptible_motion.control import SegmentedMotion


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--job', type=Path, required=True)
    a = p.parse_args(); job = read(a.job); program = job['program']
    if job['policy'] is not None:
        raise ValueError('model-free recorded execution required')
    ledger = BudgetLedger(ROOT/job['budget_path'], job['budget_limits'], owner=job['budget_owner'])
    factory = host.robot_cls_for
    def instrumented_factory(task):
        cls = factory(task)
        def create(backend):
            robo = cls(backend)
            SegmentedMotion(robo, ROOT/job['out']/'segmentation')
            return robo
        return create
    with registered({program['source']: program['bundle_path']}), \
            patch.object(native, 'specification', specification), \
            patch.object(native, 'Recorder', partial(GripperFaultRecorder, out=ROOT/job['out'])), \
            patch.object(host, 'robot_cls_for', instrumented_factory):
        result = native.execute(program, job['case'], ROOT/job['out'], job['implementation'],
            parameters=job['scenario_parameters'], policy=None, ledger=ledger)
    print(json.dumps({k: result.get(k) for k in ('id', 'status', 'success', 'env_steps', 'error')}))
    return 0 if result['status'] == 'completed' and result['error'] is None else 2


if __name__ == '__main__':
    raise SystemExit(main())
