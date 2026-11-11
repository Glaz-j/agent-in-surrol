import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.campaign_cost_ledger import add_provider, totals, sha, provider_slots


class CostLedgerTest(unittest.TestCase):
    def test_parameter_candidates_are_not_missing_provider_attempts(self):
        slots=[{"id":"parameter_candidate"}]
        self.assertEqual(provider_slots({"schema":"efficiency-parameters-v1","model_calls":0,"slots":slots}),[])
        self.assertEqual(provider_slots({"schema":"efficiency-generation-v1","slots":slots}),slots)
        with self.assertRaises(ValueError):
            provider_slots({"schema":"unknown-plan","slots":slots})

    def test_unknown_usage_is_not_zero_and_token_subsets_are_separate(self):
        result = totals([{"tokens":None}, {"tokens":{"input_tokens":100,"output_tokens":20,
            "total_tokens":120,"cached_input_tokens":80,"reasoning_output_tokens":10}}])
        self.assertEqual(result["total_tokens"], {"reported_sum":120,"known_records":1,"unknown_records":1})
        self.assertEqual(result["cached_input_tokens"]["reported_sum"],80)

    def test_fresh_helper_nested_discovery_is_charged_once(self):
        with tempfile.TemporaryDirectory() as temp, patch("scripts.campaign_cost_ledger.ROOT",Path(temp)):
            root=Path(temp)
            (root/"request.body").write_text('{}')
            payload={"model":"gpt-6-astra","usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}}
            (root/"response.body").write_text(json.dumps(payload))
            record={"status":"valid_reply","request_sha256":sha(root/"request.body"),
                    "response_sha256":sha(root/"response.body"),"wall_s":.2,
                    "tokens":{"input_tokens":10,"output_tokens":5,"total_tokens":15,
                              "cached_input_tokens":None,"reasoning_output_tokens":None}}
            path=root/"record.json"
            path.write_text(json.dumps(record))
            records={}
            add_provider(records,path,record)
            add_provider(records,path,record)
            self.assertEqual(len(records),1)
            self.assertEqual(totals(list(records.values()))["total_tokens"]["reported_sum"],15)
            (root/"response.body").write_text('{}')
            with self.assertRaises(ValueError):
                add_provider({},path,record)


if __name__ == "__main__":
    unittest.main()
