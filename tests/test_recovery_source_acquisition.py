import json
from pathlib import Path
import tempfile
import unittest

from scripts.acquire_recovery_source_programs import config,cases,observed_cost
from repro.paired.suite import episode_command


class SourceAcquisitionContracts(unittest.TestCase):
    def test_native_plan_has_no_synthetic_comparison_arm(self):
        cfg=config();plan=cases(cfg)
        self.assertEqual({(c['task'],c['seed'],c['interface']) for c in plan},
                         {(t,s,'cells') for t in ('NeedlePick','PegTransfer','BiPegTransfer') for s in (4100,4101)})
        self.assertEqual(len(plan),6)
        for c in plan:
            self.assertEqual(c['max_episode_steps'],50)
            self.assertEqual(c['budget_s'],1200 if c['task']=='BiPegTransfer' else 600)
            self.assertEqual(c['outer_timeout_s'],c['budget_s']+120)
            command=episode_command(Path('.'),Path('unused'),cfg,c)
            self.assertEqual(command[1:3],['-m','repro.paired.episode'])
            self.assertEqual(command[command.index('--model-reply-budget')+1],'40')
            self.assertNotIn('--fake',command)

    def test_incomplete_costs_remain_unknown(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);(root/'runtime').mkdir()
            (root/'execution.json').write_text(json.dumps({'wall_s':7.5}),encoding='utf-8')
            missing=observed_cost(root)
            self.assertFalse(missing['journal_present'])
            self.assertIsNone(missing['physical_steps'])
            responses=[{'valid_reply':True,'usage':{'prompt_tokens':10,'completion_tokens':4}},
                       {'valid_reply':False,'status_code':429,'usage':None}]
            (root/'runtime/responses.jsonl').write_text('\n'.join(json.dumps(r) for r in responses),encoding='utf-8')
            (root/'result.json').write_text(json.dumps({'accounting':{'env_steps':'unknown'}}),encoding='utf-8')
            cost=observed_cost(root)
            self.assertEqual(cost['journaled_http_attempts'],2)
            self.assertEqual(cost['valid_model_replies'],1)
            self.assertEqual(cost['known_tokens']['total_tokens'],14)
            self.assertEqual(cost['attempts_without_usage'],1)
            self.assertIsNone(cost['physical_steps'])


if __name__=='__main__':unittest.main()
