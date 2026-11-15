"""Native fixed-code controls under the frozen physical displacement adapter."""
import argparse
import json
from functools import partial
from pathlib import Path
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read
from repro.program_learning.budget import BudgetLedger
from repro.adaptive_monitor import episode as native
from repro.recovery_disturbance.scenarios import DisplacementRecorder, specification


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job', type=Path, required=True)
    args = parser.parse_args()
    job = read(args.job)
    if job['policy'] not in (None, {'kind': 'fixed', 'action': 'check', 'max_model_calls': 0}):
        raise ValueError('only model-free fixed controls are allowed')
    ledger = BudgetLedger(ROOT/job['budget_path'], job['budget_limits'], owner=job['budget_owner'])
    with patch.object(native, 'specification', specification), patch.object(native, 'Recorder',
            partial(DisplacementRecorder, out=ROOT/job['out'])):
        result = native.execute(job['program'], job['case'], ROOT/job['out'], job['implementation'],
            parameters=job['scenario_parameters'], policy=job['policy'], ledger=ledger)
    print(json.dumps({key: result.get(key) for key in ('id', 'status', 'success', 'env_steps', 'error')}))
    return 0 if result['status'] == 'completed' and result['error'] is None else 2


if __name__ == '__main__':
    raise SystemExit(main())
