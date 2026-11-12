"""Immutable cost claims: failed and unknown attempts never return a slot."""
from __future__ import annotations

from pathlib import Path
import re

from .artifacts import read, write_new, seal, verify_seal, digest


class BudgetLedger:
    def __init__(self,root,limits,*,owner,create=False):
        self.root=Path(root)
        if (not owner or set(limits)!={'model_call','rollout'}
                or any(type(v) is not int or v<0 for v in limits.values())):
            raise ValueError('explicit per-owner nonnegative call/rollout caps required')
        config=seal({'schema':'program-learning-budget-v1','owner':owner,'limits':limits})
        if create:
            self.root.mkdir(parents=True,exist_ok=False)
            write_new(self.root/'budget.json',config)
        self.config=verify_seal(read(self.root/'budget.json'))
        if self.config!=config:raise ValueError('budget configuration drift')

    def claim(self,kind,proposal_sha256):
        if kind not in self.config['limits'] or not re.fullmatch('[0-9a-f]{64}',proposal_sha256):
            raise ValueError('claim kind/proposal digest invalid')
        for slot in range(self.config['limits'][kind]):
            name=f'{kind}-{slot:04d}'
            path=self.root/(name+'.claim.json')
            value=seal({'id':name,'kind':kind,'slot':slot,'owner':self.config['owner'],
                'budget_sha256':self.config['sha256'],'proposal_sha256':proposal_sha256})
            try:
                write_new(path,value)
                return value
            except FileExistsError:
                continue
        raise RuntimeError('budget exhausted; rejected and unknown attempts retain their slots')

    def settle(self,claim,*,status,evidence_sha256,costs):
        verify_seal(claim)
        name=claim['id']
        if not re.fullmatch('(model_call|rollout)-[0-9]{4}',name):raise ValueError('bad claim id')
        if read(self.root/(name+'.claim.json'))!=claim or claim['budget_sha256']!=self.config['sha256']:
            raise ValueError('foreign or altered claim')
        if status not in ('completed','task_failure','invalid_proposal','provider_error','timeout','runtime_error','unknown'):
            raise ValueError('unknown disposition')
        if not re.fullmatch('[0-9a-f]{64}',evidence_sha256):raise ValueError('evidence digest required')
        for key,value in costs.items():
            if value is not None and (type(value) not in (int,float) or value<0):raise ValueError('bad cost')
        receipt=seal({'claim_sha256':claim['sha256'],'status':status,
            'evidence_sha256':evidence_sha256,'costs':costs})
        write_new(self.root/(name+'.receipt.json'),receipt)
        return receipt

    def summary(self):
        rows=[]
        for path in sorted(self.root.glob('*.claim.json')):
            claim=verify_seal(read(path))
            if claim['budget_sha256']!=self.config['sha256']:raise ValueError('foreign claim in ledger')
            receipt=self.root/(claim['id']+'.receipt.json')
            settled=verify_seal(read(receipt)) if receipt.exists() else None
            if settled and settled['claim_sha256']!=claim['sha256']:raise ValueError('receipt claim mismatch')
            rows.append({'claim':claim,'receipt':settled})
        return {'owner':self.config['owner'],'limits':self.config['limits'],
            'consumed':{kind:sum(x['claim']['kind']==kind for x in rows) for kind in self.config['limits']},
            'unsettled':sum(x['receipt'] is None for x in rows),'attempts':rows}
