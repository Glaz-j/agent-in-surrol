"""Synthetic policy contracts only: no model, environment or robot execution."""
import ast
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from repro.repair import candidate as module
from repro.offline.identity import digest


def policy(code="print(1)", *, task="NeedleReach"):
    return {"schema": module.SCHEMA, "task": task, "source_bundle_sha256": "a" * 64,
            "parent_policy_sha256": "b" * 64, "cells": [{"title": "Synthetic check", "code": code}],
            "finish": {"status": "stuck", "summary": "Synthetic fixture only."}}


class CandidateTests(unittest.TestCase):
    def test_normalization_is_copy_and_hash_is_order_independent(self):
        original = policy()
        normalized = module.validate_candidate(original)
        self.assertNotIn("candidate_sha256", original)
        self.assertEqual(normalized["candidate_sha256"], module.candidate_hash(dict(reversed(list(original.items())))))
        self.assertEqual(module.validate_candidate(normalized), normalized)
        original["cells"][0]["code"] = "print(2)"
        self.assertEqual(normalized["cells"][0]["code"], "print(1)")

    def test_hash_covers_title_code_parent_finish_and_order(self):
        baseline = module.validate_candidate(policy())
        for field in ("title", "code"):
            changed = copy.deepcopy(baseline)
            changed["cells"][0][field] += " "
            with self.assertRaisesRegex(ValueError, "hash"):
                module.validate_candidate(changed)
        changed = copy.deepcopy(baseline)
        changed["parent_policy_sha256"] = "c" * 64
        self.assertNotEqual(module.candidate_hash(changed), baseline["candidate_sha256"])

    def test_strict_schema_and_scalar_types(self):
        changes = ({"extra": 1}, {"schema": False}, {"task": "Unknown"},
                   {"source_bundle_sha256": "A" * 64}, {"parent_policy_sha256": 1},
                   {"cells": ()}, {"cells": []}, {"finish": {"status": True, "summary": "x"}},
                   {"finish": {"status": "completed", "summary": "x"}},
                   {"finish": {"status": "success", "summary": " "}},
                   {"candidate_sha256": False})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                module.validate_candidate({**policy(), **change})
        for cell in ({"title": "x", "code": "pass", "extra": 1},
                     {"title": False, "code": "pass"}, {"title": "x", "code": " "}):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                module.validate_candidate({**policy(), "cells": [cell]})

    def test_cell_count_and_compile_without_execute(self):
        p = policy("raise RuntimeError('must never execute')")
        p["cells"] *= 16
        module.validate_candidate(p)
        p["cells"].append(p["cells"][0])
        with self.assertRaises(ValueError):
            module.validate_candidate(p)
        for code in ("return 1", "if:", "a = '\x00'"):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, "compile"):
                module.validate_candidate(policy(code))

    def test_every_native_allowed_module_can_be_imported_statically(self):
        for name in module.ALLOWED_MODULES:
            with self.subTest(name=name):
                module.validate_candidate(policy("import " + name))

    def test_import_escape_and_dynamic_file_io_are_rejected(self):
        codes = ("import os", "import own_workspace_helper", "from . import helper", "from math import *",
                 "from numpy import load as innocent\ninnocent('data')", "import numpy as n\nn.save('x', [1])",
                 "import io\nf = io.open\nf('x')", "import scipy.io\nscipy.io.loadmat('x')",
                 "import PIL.Image as im\nim.open('x')", "import numpy.ctypeslib", "open('x', 'w')",
                 "import types\nfn = types.FunctionType", "import operator\nf = operator.attrgetter('x')",
                 "import numpy as n\nx = n.lib.npyio.DataSource()", "import cv2\ncv2.FileStorage('x', 1)",
                 "import scipy\nscipy.datasets.face()", "from skimage import data\ndata.camera()",
                 "import PIL.Image as im\nim.new('RGB', (1, 1)).show()")
        for code in codes:
            with self.subTest(code=code), self.assertRaises(ValueError):
                module.validate_candidate(policy(code))

    def test_all_native_audit_flags_are_fatal(self):
        with patch.object(module, "audit_source", return_value=["synthetic:new-flag"]):
            with self.assertRaisesRegex(ValueError, "native audit"):
                module.validate_candidate(policy())

    def test_host_private_reflection_and_session_rebinding_are_rejected(self):
        codes = ("robo._backend", "robo.backend", "robo.reset()", "robo.done = True", "robo = None",
                 "getattr(robo, 'task')", "vars(robo)", "type(robo)", "eval('1')", "exec('pass')",
                 "robo.state.__globals__", "np.random.seed = lambda x: None", "np.sctypeDict['x'] = 1",
                 "'{0._backend}'.format(robo)", "x = {'case_id': 1}", "finish('success')")
        for code in codes:
            with self.subTest(code=code), self.assertRaises(ValueError):
                module.validate_candidate(policy(code))

    def test_scene_identifiers_rejected_but_literal_policy_rng_seed_allowed(self):
        for code in ("print(seed)", "print(case_id)", "x = robo.seed", "x = info['trajectory_seed']",
                     "import random\nrandom.seed()", "np.random.seed(None)",
                     "np.random.seed(robo.state().step)"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                module.validate_candidate(policy(code))
        for code in ("import random\nrandom.seed(7)", "np.random.seed(8)",
                     "from random import seed as init_rng\ninit_rng(9)",
                     "import random\nrng = random.Random(13)\nprint(rng.random())"):
            with self.subTest(code=code):
                module.validate_candidate(policy(code))

    def test_public_properties_and_state_result_fields(self):
        module.validate_candidate(policy("s = robo.state()\nprint(robo.done, robo.task, robo.n_arms, robo.world_scale)\n"
            "print(s.steps_left, s.holding, s.tip_to_goal, s.object_pos)"))
        module.validate_candidate(policy("print(robo.mode, robo.task, robo.done)\ns = robo.state()\n"
            "print(s.image_err_px, s.lost)\nv = robo.look()\nprint(v.target_ndc)", task="ActiveTrack"))
        module.validate_candidate(policy("pair = robo.move_to_both([0,0,0], [0,0,0])\n"
            "print(pair.first.reached, pair.second.final_dist)", task="BiPegTransfer"))
        for code, task in (("robo.mode", "NeedleReach"), ("robo.n_arms", "ActiveTrack"),
                           ("robo.image()", "NeedleReach"), ("robo.world_map()", "ActiveTrack"),
                           ("robo.NAME", "NeedleReach"), ("robo.state().mystery", "NeedleReach"),
                           ("robo.done()", "NeedleReach")):
            with self.subTest(code=code), self.assertRaises(ValueError):
                module.validate_candidate(policy(code, task=task))

    def test_aliases_and_cross_cell_results_keep_public_contract(self):
        p = policy("bot = robo\nquery = bot.state\nsnapshot = query()")
        p["cells"].append({"title": "Read", "code": "print(snapshot.steps_left, bot.done)"})
        module.validate_candidate(p)
        p["cells"][1]["code"] = "print(snapshot.mystery)"
        with self.assertRaises(ValueError):
            module.validate_candidate(p)
        for code in ("bot = robo\nbot.mystery", "def inspect_bot(b):\n    return b.mystery\ninspect_bot(robo)"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                module.validate_candidate(policy(code))

    def test_helpers_loops_and_exception_handling_compile(self):
        module.validate_candidate(policy("def distance(x):\n    return math.sqrt(sum([v*v for v in x]))\n"
            "try:\n    for i in range(2):\n        print(distance([i, 1]))\nexcept ValueError:\n    print('bad value')"))

    def test_responses_preserve_cell_bytes_and_native_finish(self):
        p = policy("print('合成')\n")
        p["cells"].append({"title": "Second", "code": "print(2)"})
        responses = module.candidate_responses(p)
        self.assertEqual(responses, module.candidate_responses(p))
        self.assertEqual(len(responses), 3)
        self.assertEqual(len({r["tool_calls"][0]["id"] for r in responses}), 3)
        for index, response in enumerate(responses):
            self.assertEqual(response["role"], "assistant")
            self.assertEqual(len(response["tool_calls"]), 1)
            function = response["tool_calls"][0]["function"]
            self.assertEqual(function["name"], "python" if index < 2 else "finish")
            expected = {"code": p["cells"][index]["code"]} if index < 2 else p["finish"]
            self.assertEqual(json.loads(function["arguments"]), expected)

    def test_public_data_fields_match_source_without_importing_simulator(self):
        root = Path(__file__).resolve().parents[1]
        files = (root / "repro/code_as_action/surrol_adapter.py", root / "repro/code_as_action/surrol_ecm_adapter.py")
        found = {}
        for file in files:
            for node in ast.parse(file.read_text(encoding="utf-8")).body:
                if isinstance(node, ast.ClassDef) and node.name in module.PUBLIC_DATA_FIELDS:
                    fields = {n.target.id for n in node.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
                    fields |= {n.name for n in node.body if isinstance(n, ast.FunctionDef)
                               and any(isinstance(d, ast.Name) and d.id == "property" for d in n.decorator_list)}
                    found[node.name] = frozenset(fields)
        self.assertEqual(found, module.PUBLIC_DATA_FIELDS)

    def test_robot_allowlists_match_rendered_source_surface(self):
        root = Path(__file__).resolve().parents[1]

        def members(relative, name):
            classes = ast.parse((root / relative).read_text(encoding="utf-8")).body
            cls = next(node for node in classes if isinstance(node, ast.ClassDef) and node.name == name)
            public = {node.name: ("property" if any(isinstance(d, ast.Name) and d.id == "property"
                      for d in node.decorator_list) else "method") for node in cls.body
                      if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")}
            absent = set()
            for node in cls.body:
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ABSENT_MEMBERS"
                                                        for t in node.targets):
                    absent = set(ast.literal_eval(node.value.args[0]))
            return public, absent

        base, _ = members("resources/external/PyRUA-Lean-main/src/pyrualean/_robot.py", "RobotBase")
        for path, cls, properties, methods in (
                ("repro/code_as_action/surrol_adapter.py", "SurrolRobot", module.PSM_ROBOT_PROPERTIES, module.PSM_ROBOT_METHODS),
                ("repro/code_as_action/surrol_ecm_adapter.py", "EcmRobot", module.ECM_ROBOT_PROPERTIES, module.ECM_ROBOT_METHODS)):
            own, absent = members(path, cls)
            surface = {key: value for key, value in {**base, **own}.items() if key not in absent}
            self.assertEqual(set(properties), {key for key, value in surface.items() if value == "property"})
            self.assertEqual(set(methods), {key for key, value in surface.items() if value == "method"})


class ScopeFlowTests(unittest.TestCase):
    """Regression cases for lexical provenance, never policy execution."""

    def accept(self, code, *other_cells):
        p = policy(code, task="BiPegTransfer")
        p["cells"] += [{"title": "Persistent cell", "code": c} for c in other_cells]
        return module.validate_candidate(p)

    def reject(self, code, pattern="public|forbidden|cannot|outside|limit|native audit"):
        with self.assertRaisesRegex(ValueError, pattern):
            self.accept(code)

    def test_independent_function_locals_and_definition_order(self):
        travel = "def travel():\n    result = robo.move_to([0,0,0])\n    return result.reached\n"
        jaws = "def jaws():\n    result = robo.set_gripper(True)\n    return result.jaws_blocked\n"
        pair = "def pair():\n    result = robo.move_to_both([0,0,0], [1,1,1])\n    return result.first.reached\n"
        for definitions in (travel + jaws + pair, pair + jaws + travel):
            self.accept(definitions + "travel()\njaws()\npair()")

    def test_sequential_reassignment_replaces_type_but_old_alias_retains_it(self):
        self.accept("r = robo.move_to([0,0,0])\nprint(r.reached)\nold = r\n"
                    "r = robo.set_gripper(True)\nprint(r.jaws_blocked, old.reached)")
        self.reject("r = robo.state()\nr = robo\nprint(r.holding)", "Robot member")
        self.reject("r = robo.move_to([0,0,0])\nold = r\nr = robo.set_gripper(True)\n"
                    "print(old.jaws_blocked)", "Move field")

    def test_sequential_module_reassignment_and_outer_scope_imports(self):
        self.accept("import scipy as m\nm = math\nprint(m.sqrt(4))")
        self.reject("import math as m\nimport scipy as m\nm.datasets.face()", "external-data")
        self.reject("import scipy as m\ndef f():\n    import math as m\n    return m.sqrt(1)\n"
                    "f()\nm.datasets.face()", "external-data")
        self.accept("def f():\n    import math as m\n    return m.sqrt(4)\n"
                    "def g():\n    import numpy as m\n    return m.sqrt(4)\nf()\ng()")

    def test_local_before_assignment_does_not_borrow_global_type(self):
        # This compiles but would raise UnboundLocalError if called. Static
        # acceptance is NOT a claim that the policy executes successfully.
        self.accept("r = robo\ndef f():\n    print(r.holding)\n    r = robo.state()\nf()")

    def test_function_parameters_are_per_definition_and_call(self):
        self.accept("def a(x):\n    return x.holding\n"
                    "def b(x):\n    return x.done\na(robo.state())\nb(robo)")
        self.reject("def f(x):\n    return x.holding\nf(robo.state())\nf(robo)", "Robot member")
        self.accept("def f(x):\n    result = x\n    print(result.reached)\n"
                    "    result = robo.set_gripper(True)\n    return result.jaws_blocked\n"
                    "f(robo.move_to([0,0,0]))")

    def test_defaults_capture_definition_values_globals_use_call_values(self):
        self.accept("r = robo.state()\ndef f(x=r):\n    return x.holding\nr = robo\nf()")
        self.reject("def f(x=robo):\n    return x.mystery\nf()", "Robot member")
        self.reject("r = robo.state()\ndef f():\n    return r.holding\nr = robo\nf()", "Robot member")
        self.reject("def f(*, x=robo):\n    return x.mystery\nf()", "Robot member")

    def test_return_and_closure_provenance(self):
        self.reject("def f():\n    return robo\nx = f()\nx.mystery", "Robot member")
        self.reject("def outer():\n    x = robo\n    def inner():\n        return x\n"
                    "    return inner\nf = outer()\nf().mystery", "Robot member")
        self.accept("def outer(x):\n    def inner():\n        return x\n    return inner\n"
                    "a = outer(robo.state())\nb = outer(robo)\nprint(a().holding, b().done)")
        self.reject("def outer(x):\n    def inner():\n        return x\n    return inner\n"
                    "a = outer(robo.state())\nb = outer(robo)\nprint(a().holding, b().holding)",
                    "Robot member")

    def test_same_name_nested_functions_use_lexical_identity(self):
        self.accept("def a():\n    def helper():\n        return robo.state()\n"
                    "    return helper().holding\n"
                    "def b():\n    def helper():\n        return robo\n"
                    "    return helper().done\na()\nb()")
        self.reject("def a():\n    def helper():\n        return robo.state()\n"
                    "    return helper().holding\n"
                    "def b():\n    def helper():\n        return robo\n"
                    "    return helper().holding\na()\nb()", "Robot member")

    def test_persistent_cross_cell_helpers_and_aliases(self):
        self.accept("bot = robo\nquery = bot.state\ndef inspect_now():\n    return query()",
                    "snapshot = inspect_now()\nprint(snapshot.steps_left, bot.done)")
        p = policy("def get_bot():\n    return robo")
        p["cells"].append({"title": "Read", "code": "bot = get_bot()\nbot.mystery"})
        with self.assertRaisesRegex(ValueError, "Robot member"):
            module.validate_candidate(p)

    def test_branch_union_preserves_restricted_alternatives(self):
        self.reject("if robo.done:\n    r = robo\nelse:\n    r = robo.state()\nr.holding", "Robot member")
        self.reject("r = robo if robo.done else unknown_value\nr.mystery", "Robot member")
        common = "if robo.done:\n    r = robo.move_to([0,0,0])\nelse:\n    r = robo.set_gripper(True)\n"
        self.accept(common + "print(r.terminated)")
        self.reject(common + "print(r.reached)", "Gripper field")
        self.reject("import math as m\nif robo.done:\n    import scipy as m\nm.datasets.face()",
                    "external-data")

    def test_early_returns_preserve_call_result_types(self):
        self.reject("def f():\n    if robo.done:\n        return robo\n    return robo.state()\n"
                    "f().holding", "Robot member")
        self.accept("def f():\n    if robo.done:\n        return robo.state()\n"
                    "    return robo.state()\nf().holding")

    def test_loop_fixed_point_and_iterable_aliases(self):
        self.reject("r = robo.state()\nfor i in range(2):\n    print(r.holding)\n    r = robo",
                    "Robot member")
        self.accept("for i in range(2):\n    r = robo.move_to([0,0,0])\n"
                    "    print(r.reached)\n    r = robo.set_gripper(True)\n    print(r.jaws_blocked)")
        self.reject("for bot in [robo.state(), robo]:\n    print(bot.holding)", "Robot member")

    def test_function_aliases_keywords_and_literal_unpacking(self):
        self.reject("def f(x):\n    return x.holding\ng = f\ng(x=robo)", "Robot member")
        self.reject("def f(x):\n    return x.mystery\nf(*[robo])", "Robot member")
        self.reject("def f(x):\n    return x.mystery\nf(**{'x': robo})", "Robot member")
        self.reject("def f(*xs):\n    return xs[0].mystery\nf(robo)", "Robot member")
        self.reject("def f(**kw):\n    return kw['x'].mystery\nf(x=robo)", "Robot member")
        self.accept("def f(x):\n    return x.done\nf(**{'x': robo})")

    def test_rng_names_are_resolved_in_their_own_scope(self):
        self.accept("def a():\n    import random as rng\n    rng.seed(0)\n"
                    "def b():\n    import numpy as rng\n    rng.random.seed(0)\na()\nb()")
        self.accept("import random\nrandom.seed(7)\nfrom random import seed as init_rng\ninit_rng(8)")
        self.reject("import random as rng\ndef f():\n    import numpy as rng\n    rng.seed(0)\nf()",
                    "case identity")
        self.reject("from random import seed as init_rng\ninit_rng(robo.state().step)", "literal integer")
        self.reject("import random\nrng = random if robo.done else unknown_value\nrng.seed(7)",
                    "case identity")

    def test_native_session_bindings_protected_beyond_name_store(self):
        for code in ("def f(robo):\n    pass", "def robo():\n    pass",
                     "def f(*np):\n    pass", "def f(**log):\n    pass",
                     "import scipy as np", "from math import sqrt as robo",
                     "try:\n    print(1)\nexcept ValueError as robo:\n    pass"):
            with self.subTest(code=code):
                self.reject(code, "cannot rebind")
        self.accept("import numpy\nimport math\nimport time\nimport numpy as np")

    def test_uncalled_helpers_still_check_known_public_and_private_access(self):
        self.reject("def f():\n    r = robo.move_to([0,0,0])\n    return r.jaws_blocked", "Move field")
        self.reject("def f(x):\n    return x._backend")
        self.reject("if robo.done:\n    def f():\n        import scipy.datasets", "external-data")

    def test_recursion_and_unsupported_scope_constructs_fail_explicitly(self):
        self.reject("def f():\n    return f()\nf()", "recursive helpers")
        self.reject("class Helper:\n    pass", "outside static")
        self.reject("@decorator\ndef f():\n    pass", "outside static")
        self.assertEqual(module.STATIC_CHECK_VERSION, "repair-static-v2")

    def test_global_and_nonlocal_module_rebinding_remain_forbidden(self):
        self.reject("import scipy as m\ndef f():\n    global m\n    m = math\nf()", "globals")
        self.reject("def f():\n    m = math\n    def g():\n        nonlocal m\n"
                    "        m = robo\n    g()\nf()", "globals")

    def test_ordinary_exceptions_do_not_become_access_violations(self):
        self.accept("def f():\n    raise ValueError('ordinary policy error')\nf()")
        self.accept("try:\n    r = robo.state()\nexcept ValueError:\n    r = robo.state()\n"
                    "print(r.holding)")
        self.reject("try:\n    r = robo\nexcept ValueError:\n    r = robo.state()\n"
                    "print(r.holding)", "Robot member")

    def test_short_circuit_assignment_does_not_erase_restricted_alternative(self):
        self.reject("r = robo\nrobo.done or (r := robo.state())\nr.holding", "Robot member")
        self.reject("r = robo\nr: int\nr.holding", "Robot member")
        self.accept("r = robo.state()\nr: int\nr.holding")

    def test_global_side_effects_on_return_branches_are_retained(self):
        self.reject("r = None\ndef f():\n    global r\n    if robo.done:\n"
                    "        r = robo\n        return\n    r = robo.state()\nf()\nr.holding",
                    "Robot member")

    def test_comprehension_walrus_is_explicitly_unsupported(self):
        self.reject("r = robo.state()\n[(r := robo) for i in range(1)]\nr.holding",
                    "outside static")

    def test_dead_source_still_cannot_probe_case_identity_or_external_data(self):
        self.reject("def f():\n    return 1\n    print(seed)", "case identity")
        self.reject("def f():\n    return 1\n    import scipy as m\n    m.datasets.face()",
                    "external-data")
        self.accept("def f():\n    return robo.state()\n    r = robo\n"
                    "print(f().holding)")

    def test_annotations_and_comprehension_result_provenance(self):
        self.reject("def f(x: robo.mystery):\n    pass", "Robot member")
        self.reject("def f() -> robo.mystery:\n    pass", "Robot member")
        self.reject("d = {key: robo for key in ['item']}\nd['item'].mystery", "Robot member")

    def test_uncalled_nested_helper_retains_outer_review_scope(self):
        self.reject("def outer():\n    r = robo\n    def inner():\n        return r.mystery",
                    "Robot member")
        self.accept("r = robo\ndef outer():\n    r = robo.state()\n"
                    "    def inner():\n        return r.holding")
        self.reject("def outer():\n    r = robo.state()\n    def inner():\n"
                    "        return r.holding\n    r = robo", "Robot member")

    def test_conditional_break_and_continue_states_reach_loop_boundary(self):
        for exit_statement in ("break", "continue"):
            with self.subTest(exit_statement=exit_statement):
                self.reject("r = robo.state()\nfor i in range(2):\n    if robo.done:\n"
                            "        r = robo\n        " + exit_statement +
                            "\n    r = robo.state()\nr.holding", "Robot member")
        self.reject("r = robo.state()\nfor i in range(2):\n    r = robo\n    break\n"
                    "else:\n    r = robo.state()\nr.holding", "Robot member")
        self.accept("for i in range(2):\n    r = robo.state()\n    if r.holding:\n"
                    "        break\n    print(r.steps_left)")

    def test_try_handler_observes_intermediate_provenance(self):
        self.reject("import scipy as lib\nr = math\ntry:\n    r = lib\n    1/0\n"
                    "    r = math\nexcept ZeroDivisionError:\n    r.datasets.face()", "external-data")
        self.reject("r = robo.state()\ntry:\n    r = robo\n    1/0\n    r = robo.state()\n"
                    "except ZeroDivisionError:\n    print(r.holding)", "Robot member")
        self.accept("r = robo.state()\ntry:\n    print(r.holding)\n"
                    "except ValueError:\n    print(r.steps_left)")

    def test_chained_comparison_short_circuit_retains_previous_binding(self):
        self.reject("r = robo\n1 > 2 > (r := robo.state())\nr.holding", "Robot member")
        self.accept("r = robo.state()\n1 > 2 > (r := robo.state())\nr.holding")

    def test_deferred_generator_expressions_are_explicitly_rejected(self):
        self.reject("import scipy as lib\nr = math\ng = (r.datasets.face() for i in [0])\n"
                    "r = lib\nnext(g)", "generators are outside")
        self.reject("sum(v*v for v in [1,2,3])", "generators are outside")
        self.accept("sum([v*v for v in [1,2,3]])")

    def test_finally_unwinding_is_explicitly_outside_static_contract(self):
        for control in ("break", "continue"):
            with self.subTest(control=control):
                self.reject("r = robo.state()\nfor i in range(2):\n    try:\n        " + control +
                            "\n    finally:\n        r = robo\nr.holding", "try/finally")
        self.reject("r = None\ndef f():\n    global r\n    try:\n        return 1\n"
                    "    finally:\n        r = robo\nf()\nr.holding", "try/finally")
        self.reject("def f():\n    r = None\n    def g():\n        nonlocal r\n"
                    "        try:\n            return 1\n        finally:\n            r = robo\n"
                    "    g()\n    return r.holding\nf()", "try/finally")


class ParentTests(unittest.TestCase):
    def setUp(self):
        self.raw_policy = {"responses": [{"role": "assistant", "content": "raw P0 must stay intact"}],
                           "source_status": "malformed", "extra_evidence": "kept"}
        self.bundle = {"bundle_sha256": "a" * 64, "policies": {"NeedleReach": self.raw_policy}}
        self.child = policy()
        self.child["parent_policy_sha256"] = digest(self.raw_policy)

    def test_parent_is_entire_p0_without_mutation_or_success_filter(self):
        original = copy.deepcopy(self.bundle)
        module.verify_source_parent(self.child, self.bundle)
        self.assertEqual(self.bundle, original)
        self.child["parent_policy_sha256"] = digest(self.raw_policy["responses"])
        with self.assertRaises(ValueError):
            module.verify_source_parent(self.child, self.bundle)

    def test_complete_two_generation_chain(self):
        parent = module.validate_candidate(self.child)
        child = policy("print(2)")
        child["parent_policy_sha256"] = parent["candidate_sha256"]
        module.verify_source_parent(child, self.bundle, ancestors=[parent])
        with self.assertRaises(ValueError):
            module.verify_source_parent(child, self.bundle)
        grandchild = policy("print(3)")
        grandchild["parent_policy_sha256"] = module.candidate_hash(child)
        module.verify_source_parent(grandchild, self.bundle, ancestors=[child, parent])
        with self.assertRaises(ValueError):
            module.verify_source_parent(grandchild, self.bundle, ancestors=[parent, child])

    def test_cross_task_source_duplicate_and_tampered_ancestors_rejected(self):
        parent = module.validate_candidate(self.child)
        child = policy("print(2)")
        child["parent_policy_sha256"] = parent["candidate_sha256"]
        cases = ([parent, parent], [{**parent, "task": "NeedlePick"}],
                 [{**parent, "source_bundle_sha256": "c" * 64}],
                 [{**parent, "cells": [{"title": "bad", "code": "open('x')"}]}])
        for ancestors in cases:
            with self.subTest(ancestors=ancestors), self.assertRaises(ValueError):
                module.verify_source_parent(child, self.bundle, ancestors=ancestors)
        with self.assertRaises(ValueError):
            module.verify_source_parent(self.child, {**self.bundle, "bundle_sha256": "c" * 64})
        for key, value in (("task", "NeedlePick"), ("source_bundle_sha256", "c" * 64)):
            changed = {k: v for k, v in parent.items() if k != "candidate_sha256"}
            changed[key] = value
            changed = module.validate_candidate(changed)
            child["parent_policy_sha256"] = changed["candidate_sha256"]
            with self.assertRaisesRegex(ValueError, "ancestor task/source differs"):
                module.verify_source_parent(child, self.bundle, ancestors=[changed])


if __name__ == "__main__":
    unittest.main()
