"""The same immutable cost ledger with five-digit rollout slots and fast claims."""
import re
from threading import Lock

from repro.program_learning.budget import BudgetLedger
from repro.program_learning.artifacts import read, write_new, seal, verify_seal


class ContinualBudget(BudgetLedger):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._lock = Lock()
        self._next = {kind: 0 for kind in self.config['limits']}

    def claim(self, kind, proposal_sha256):
        if kind not in self.config['limits'] or not re.fullmatch('[0-9a-f]{64}', proposal_sha256):
            raise ValueError('claim kind/proposal digest invalid')
        with self._lock:
            for slot in range(self._next[kind], self.config['limits'][kind]):
                name = f'{kind}-{slot:04d}'
                value = seal({'id': name, 'kind': kind, 'slot': slot, 'owner': self.config['owner'],
                              'budget_sha256': self.config['sha256'], 'proposal_sha256': proposal_sha256})
                self._next[kind] = slot+1
                try: write_new(self.root/(name+'.claim.json'), value)
                except FileExistsError: continue
                return value
        raise RuntimeError('budget exhausted; rejected and unknown attempts retain their slots')

    def settle(self, claim, *, status, evidence_sha256, costs):
        verify_seal(claim)
        name = claim['id']
        if not re.fullmatch('(model_call|rollout)-[0-9]{4,5}', name): raise ValueError('bad claim id')
        if read(self.root/(name+'.claim.json')) != claim or claim['budget_sha256'] != self.config['sha256']:
            raise ValueError('foreign or altered claim')
        if status not in ('completed', 'task_failure', 'invalid_proposal', 'provider_error', 'timeout', 'runtime_error', 'unknown'):
            raise ValueError('unknown disposition')
        if not re.fullmatch('[0-9a-f]{64}', evidence_sha256): raise ValueError('evidence digest required')
        if any(value is not None and (type(value) not in (int, float) or value < 0) for value in costs.values()):
            raise ValueError('bad cost')
        receipt = seal({'claim_sha256': claim['sha256'], 'status': status, 'evidence_sha256': evidence_sha256, 'costs': costs})
        write_new(self.root/(name+'.receipt.json'), receipt)
        return receipt
