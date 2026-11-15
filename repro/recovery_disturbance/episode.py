"""Reuse the native episode in an isolated child with a host-only recorder."""
import argparse
import json
from functools import partial
from pathlib import Path
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read
from repro.program_learning.budget import BudgetLedger
from repro.adaptive_monitor import episode as native
from .scenarios import DisplacementRecorder, specification


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job', type=Path, required=True)
    args = parser.parse_args()
    job = read(args.job)
    if job['policy'] is not None:
        raise ValueError('this physical preflight only supports unchanged original programs')
    ledger = BudgetLedger(ROOT/job['budget_path'], job['budget_limits'], owner=job['budget_owner'])
    recorder = partial(DisplacementRecorder, out=ROOT/job['out'])
    with patch.object(native, 'specification', specification), patch.object(native, 'Recorder', recorder):
        result = native.execute(job['program'], job['case'], ROOT/job['out'], job['implementation'],
            parameters=job['scenario_parameters'], policy=None, ledger=ledger)
    print(json.dumps({key: result.get(key) for key in ('id', 'status', 'success', 'env_steps', 'error')}))
    return 0 if result['status'] == 'completed' and result['error'] is None else 2


if __name__ == '__main__':
    raise SystemExit(main())
