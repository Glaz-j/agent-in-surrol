import ast
import unittest
from repro.recovery_grasp_repair_v2.baseline import BODY as ORIGINAL
from repro.recovery_grasp_tolerance.baseline import BODY


class ToleranceOnly(unittest.TestCase):
    def test_exactly_contact_tolerance_changes(self):
        original, revised = ast.parse(ORIGINAL), ast.parse(BODY)
        def contact(tree):
            return [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute) and n.func.attr == 'move_to'
                and n.args and isinstance(n.args[0], ast.Name) and n.args[0].id == 'grasp']
        self.assertEqual(len(contact(original)), 1); self.assertEqual(len(contact(revised)), 1)
        old = next(k for k in contact(original)[0].keywords if k.arg == 'tol')
        new = next(k for k in contact(revised)[0].keywords if k.arg == 'tol')
        self.assertEqual(ast.dump(new.value), ast.dump(ast.parse('0.0005*state.world_scale', mode='eval').body))
        new.value = old.value
        self.assertEqual(ast.dump(original), ast.dump(revised))


if __name__ == '__main__': unittest.main()
