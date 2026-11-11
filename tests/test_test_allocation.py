import unittest
from scripts.test_allocation import METHODS, select


class AllocationTests(unittest.TestCase):
    def test_budgets_and_no_duplicate_queries(self):
        for method in METHODS:
            calls = []
            def query(candidate, scene):
                self.assertNotIn((candidate,scene), calls)
                calls.append((candidate,scene))
                return {"success": candidate != "bad", "env_steps": 25}
            result = select(["a","b","c","bad"], ["x","y","z"], 8, method, query)
            self.assertLessEqual(len(calls), 8)
            self.assertEqual(len(calls), result["queries"])
            self.assertNotEqual(result["selected"], "bad")

    def test_unqueried_values_do_not_affect_selection(self):
        def make_query(hidden_success):
            def query(candidate, scene):
                return {"success": True if scene == "first" else hidden_success, "env_steps": 30}
            return query
        for method in METHODS:
            a = select(["a","b"], ["first","unqueried"], 2, method, make_query(True))
            b = select(["a","b"], ["first","unqueried"], 2, method, make_query(False))
            self.assertEqual(a,b)

    def test_failure_cannot_win_by_exiting_early(self):
        result = select(["early_failure","success"], ["one"], 2, "uniform",
                        lambda c,s: {"success": c == "success", "env_steps": 50 if c == "success" else 0})
        self.assertEqual(result["selected"], "success")


if __name__ == "__main__":
    unittest.main()
