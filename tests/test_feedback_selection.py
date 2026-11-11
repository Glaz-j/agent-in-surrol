import copy
import unittest

from scripts.feedback_selection import METHODS, encode, select


def case(success, geometry):
    return {"success": success, "geometry": geometry, "events": [
        {"primitive": "move_to", "arguments": {"arm": 0},
         "outcome": {"reached": index != 4 or success},
         "after": [{"success": success and index == 7}], "before": [{"success": False}]}
        for index in range(8)]}


class FeedbackSelectionTests(unittest.TestCase):
    def setUp(self):
        self.cases = [case(False, [1,2,3]), case(True, [1,2,4]), case(True, [10,20,30])]

    def test_cap_whole_events_provenance_and_no_mutation(self):
        original = copy.deepcopy(self.cases)
        for method in METHODS:
            payload, provenance = select(self.cases, method, cap=1400)
            self.assertLessEqual(len(encode(payload)), 1400)
            self.assertEqual(provenance["used_utf8_bytes"], len(encode(payload)))
            self.assertGreater(len(payload["events"]), 0)
            for event in payload["events"]:
                original_event = self.cases[event["example"]]["events"][event["event"]]
                self.assertEqual({k:v for k,v in event.items() if k not in ("example","event")}, original_event)
            self.assertEqual((payload, provenance), select(self.cases, method, cap=1400))
        self.assertEqual(original, self.cases)

    def test_contrast_uses_nearest_success_and_paired_failure_location(self):
        payload, provenance = select(self.cases, "contrast", cap=1400)
        self.assertEqual(provenance["matches"], [(0,1)])
        self.assertIn((0,4), provenance["selected"])
        self.assertIn((1,4), provenance["selected"])

    def test_no_contrast_without_both_outcomes(self):
        with self.assertRaises(ValueError):
            select(self.cases[1:], "contrast")
        with self.assertRaises(ValueError):
            select(self.cases, "tail", cap=1)


if __name__ == "__main__":
    unittest.main()
