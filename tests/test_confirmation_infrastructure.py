import copy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.confirmation_infrastructure import ROOT, registry, validate_fault, usage_parts
from scripts.compare_confirmation import arm_summary, totals, TOKEN_FIELDS
from tests.test_confirmation_comparison import row


class ConfirmationInfrastructure(unittest.TestCase):
    def records(self):
        root=ROOT/'runs/confirmation-main-v1-20261112'
        manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
        entries,_=registry(ROOT/'results/efficiency-recovery-20261112/confirmation-infrastructure-disposition-v1.json',root,manifest)
        return [(entry,json.loads((root/name/'result.json').read_text(encoding='utf-8')),
                 json.loads((root/name/'process.json').read_text(encoding='utf-8'))) for name,entry in entries.items()]

    def test_real_outage_preserves_achieved_endpoint_and_partial_usage(self):
        records=self.records()
        outcomes=[validate_fault(*x) for x in records]
        self.assertEqual(sum(x['unknown_policy_endpoint'] for x in outcomes),1)
        self.assertEqual(sum(x['observed_backend_success'] for x in outcomes),1)
        rows=[]
        for (entry,result,process),fault in zip(records,outcomes):
            item=row(result['task'],result['seed'],'online',success=result['success'],steps=result['env_steps'])
            item.update({f:result['accounting'][f] for f in TOKEN_FIELDS})
            item.update(infrastructure_fault=fault,request_usage=usage_parts(result['accounting']['model_records']))
            rows.append(item)
        summary=arm_summary(rows)
        self.assertEqual(summary['successes'],1)
        self.assertEqual(summary['infrastructure_faults'],2)
        self.assertEqual(summary['completion_sensitivity_count_bounds'],[1,2])
        self.assertEqual(totals(rows,('total_tokens',))['total_tokens'],{'reported_sum':10606,'unknown_episodes':2})
        self.assertEqual(sum(r['request_usage']['total_tokens']['unknown_records'] for r in rows),2)

    def test_algorithm_fault_and_extra_retry_cannot_be_classified_as_outage(self):
        entry,result,process=self.records()[0]
        changed=copy.deepcopy(result)
        changed['protocol_error']='invalid proposal'
        with self.assertRaisesRegex(ValueError,'runtime/protocol'):
            validate_fault(entry,changed,process)
        changed=copy.deepcopy(result)
        changed['accounting']['model_records'].append(copy.deepcopy(changed['accounting']['model_records'][-1]))
        with self.assertRaisesRegex(ValueError,'terminate'):
            validate_fault(entry,changed,process)
        with self.assertRaisesRegex(ValueError,'process'):
            validate_fault(entry,result,{**process,'timed_out':True})
        changed=copy.deepcopy(result)
        changed['accounting']['model_records'][-1]['http_status']=400
        with self.assertRaisesRegex(ValueError,'HTTP'):
            validate_fault(entry,changed,process)

    def test_changed_original_evidence_is_rejected(self):
        root=ROOT/'runs/confirmation-main-v1-20261112'
        manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
        disposition=ROOT/'results/efficiency-recovery-20261112/confirmation-infrastructure-disposition-v1.json'
        name=self.records()[0][0]['id']
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/name
            folder.mkdir()
            (folder/'result.json').write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'evidence changed'):
                registry(disposition,Path(tmp),manifest)


if __name__=='__main__':
    unittest.main()
