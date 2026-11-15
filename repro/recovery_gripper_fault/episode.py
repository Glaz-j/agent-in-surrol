"""Recorded native code under an independently specified gripper command fault."""
import argparse
from functools import partial
import json
from pathlib import Path
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read
from repro.program_learning.budget import BudgetLedger
from repro.recovery_native_sources.registry import registered
from repro.adaptive_monitor import episode as native
from .scenarios import specification, GripperFaultRecorder


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--job', type=Path, required=True)
    args = p.parse_args(); job = read(args.job); program = job['program']
    if job['policy'] is not None: raise ValueError('this worker supports recorded model-free execution only')
    ledger = BudgetLedger(ROOT/job['budget_path'], job['budget_limits'], owner=job['budget_owner'])
    with registered({program['source']: program['bundle_path']}), \
            patch.object(native, 'specification', specification), \
            patch.object(native, 'Recorder', partial(GripperFaultRecorder, out=ROOT/job['out'])):
        result = native.execute(program, job['case'], ROOT/job['out'], job['implementation'],
            parameters=job['scenario_parameters'], policy=None, ledger=ledger)
    print(json.dumps({k: result.get(k) for k in ('id', 'status', 'success', 'env_steps', 'error')}))
    return 0 if result['status'] == 'completed' and result['error'] is None else 2


if __name__ == '__main__': raise SystemExit(main())
