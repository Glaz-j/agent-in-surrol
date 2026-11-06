"""Versioned candidate format and conservative, non-executing policy checks.

This is an experiment-contract check, NOT a proof that Python is sealed.
Allowed native modules expose large dynamic APIs. The unchanged native sandbox,
process watchdog, source identity and post-run evidence audit remain necessary.
P0 is never converted through this format: its full recorded sequence is replayed
unchanged. The initial candidate parent is the digest of the entire source policy.
"""
from __future__ import annotations

import ast
import copy
import json
import re

from repro.offline.identity import digest
from repro.paired.suite import TASKS
from pyrualean.sandbox import ALLOWED_MODULES, audit_source

SCHEMA = "pyrua-surrol-repair-policy-v1"
STATIC_CHECK_VERSION = "repair-static-v2"
STATIC_CHECK_LIMITATIONS = (
    "Conservative static checks are not a complete Python security boundary or a "
    "proof of absence of scene memorization; native sandbox, watchdog, frozen "
    "evaluator and evidence auditing are still required. Lexical provenance uses "
    "bounded abstract flow (100000 operations; 32 loop joins), not execution. "
    "Classes, decorated/async/yield-based/recursive helpers, generator expressions, try/finally, comprehension "
    "assignment expressions, unresolved argument unpacking and unsupported "
    "statements (including match, except*, async for/with) are rejected. "
    "Use list comprehensions instead of generator expressions. External-library callback and mutation "
    "semantics are not comprehensively modeled."
)
MAX_CELLS = 16
_SESSION_NAMES = frozenset({"robo", "display", "log", "np", "numpy", "math", "time"})
_SESSION_MODULES = {"np": "numpy", "numpy": "numpy", "math": "math", "time": "time"}
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_FIELDS = frozenset({"schema", "task", "source_bundle_sha256", "parent_policy_sha256",
                     "cells", "finish"})

# Explicit public surfaces, checked against the frozen adapter source by tests.
# PSM image/show/artifact/world_map are ABSENT_MEMBERS, not usable observations.
PSM_ROBOT_PROPERTIES = frozenset({"done", "task", "world_scale", "n_arms"})
ECM_ROBOT_PROPERTIES = frozenset({"done", "task", "world_scale", "mode"})
PSM_ROBOT_METHODS = {"state": "State", "move_to": "Move", "move_to_both": "MovePair",
                     "set_gripper": "Gripper", "home": "Move"}
ECM_ROBOT_METHODS = {"state": "EcmState", "move_to": "EcmMove", "roll_to": "Roll",
                     "roll_by": "Roll", "look": "View", "image": "image",
                     "cvc": "Cvc", "track": "Track", "show": None, "artifact": "bytes"}
PUBLIC_DATA_FIELDS = {
    "State": frozenset("step steps_left tip_pos tip_euler jaw_opening object_pos object_yaw "
        "grasp_point achieved_goal desired_goal goal_dist holding success terminated truncated "
        "world_scale place_point arm n_arms tip_to_goal tip_to_achieved".split()),
    "Move": frozenset("target_xyz start_xyz final_xyz final_dist reached steps_used max_steps "
        "terminated truncated final_angle angle_error angle_reached rot_kind final_yaw yaw_error yaw_reached".split()),
    "MovePair": frozenset({"first", "second"}),
    "Gripper": frozenset("close steps_used jaw_opening_start jaw_opening_final jaws_blocked "
        "grasp_constraint terminated truncated".split()),
    "EcmState": frozenset("step steps_left eef_pos misorientation roll_deg achieved_goal desired_goal "
        "goal_dist success_radius success terminated truncated mode world_scale in_view target_ndc "
        "image_err_px wz lost".split()),
    "EcmMove": frozenset("target_xyz start_xyz final_xyz final_dist reached steps_used max_steps "
        "terminated truncated".split()),
    "Roll": frozenset("target_deg start_deg final_deg error_deg reached misorientation_before "
        "misorientation_after steps_used max_steps terminated truncated".split()),
    "View": frozenset("in_view target_ndc target_px error_px wz objects step artifact_name".split()),
    "Cvc": frozenset("action steps_used start_ndc final_ndc error_px_before error_px_after "
        "terminated lost truncated".split()),
    "Track": frozenset("ok steps_used steps_left start_px final_px mean_px worst_px lost "
        "success terminated truncated".split()),
}

# These names are refused even when aliased from an otherwise permitted module.
# Memory-only serialization (json.loads/dumps, BytesIO) stays available; file
# serializers, dynamic loaders/constructors and module escape handles do not.
_FORBIDDEN = frozenset("open open_code open_memmap FileIO BufferedReader BufferedWriter "
    "TextIOWrapper fileinput fromfile tofile memmap load save savez savez_compressed "
    "loadtxt savetxt genfromtxt dump read write read_text write_text read_bytes write_bytes "
    "readlines writelines loadmat savemat mmread mmwrite readsav netcdf_file imread imwrite "
    "imreadmulti imwritemulti VideoCapture VideoWriter imshow waitKey namedWindow "
    "destroyAllWindows exec eval compile getattr setattr delattr hasattr vars globals locals dir "
    "type super object help input breakpoint exit quit __import__ import_module reload "
    "FunctionType CodeType MethodType new_class prepare_class resolve_bases "
    "attrgetter methodcaller format format_map reset close_env seed_env set_state setstate getstate "
    "backend ledger toolkit primitives env host workspace source_bundle manifest metadata "
    "os sys subprocess socket requests urllib http importlib builtins ctypes ctypeslib pickle "
    "getsource getfile getmodule currentframe stack modules environ getenv system popen "
    "connect request urlopen geturl download fetch retrieve register unregister finish "
    "DataSource Repository FileStorage load_library read_file write_file imread_collection".split())
_CASE_NAMES = frozenset({"seed", "seeds", "case_id", "caseid", "scenario_id", "scenario_seed",
                         "trajectory_seed", "eval_seed", "episode_id", "scene_id"})
_RNG_SEED_PATHS = frozenset({"random.seed", "numpy.random.seed"})
_EXTERNAL_DATA_MODULES = ("scipy.datasets", "scipy.misc", "skimage.data", "skimage.io",
                          "PIL.ImageShow", "cv2.samples", "cv2.utils.fs")
_ECM_TASKS = frozenset({"ECMReach", "MisOrient", "StaticTrack", "ActiveTrack"})


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _exact_keys(value, keys, where):
    _need(type(value) is dict and set(value) == set(keys), f"{where}: invalid fields or object type")


def _text(value, where):
    _need(type(value) is str and bool(value.strip()), f"{where}: expected nonempty string")


def candidate_hash(payload):
    """Canonical identity, excluding only the self-identifying hash field."""
    _need(type(payload) is dict, "candidate must be an object")
    return digest({key: value for key, value in payload.items() if key != "candidate_sha256"})


class _Bindings(ast.NodeVisitor):
    """Collect one Python lexical scope, never a nested function's locals."""

    def __init__(self, body=(), args=None):
        self.names, self.globals, self.nonlocals = set(), set(), set()
        if args is not None:
            for arg in args.posonlyargs + args.args + args.kwonlyargs:
                self.names.add(arg.arg)
            for arg in (args.vararg, args.kwarg):
                if arg:
                    self.names.add(arg.arg)
        for statement in body:
            self.visit(statement)
        self.names -= self.globals | self.nonlocals

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.names.add(node.id)

    def visit_FunctionDef(self, node):
        self.names.add(node.name)
        for value in node.args.defaults + [v for v in node.args.kw_defaults if v]:
            self.visit(value)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node):
        for value in node.args.defaults + [v for v in node.args.kw_defaults if v]:
            self.visit(value)

    def visit_ClassDef(self, node):
        self.names.add(node.name)

    def visit_Import(self, node):
        self.names.update(alias.asname or alias.name.split(".")[0] for alias in node.names)

    def visit_ImportFrom(self, node):
        self.names.update(alias.asname or alias.name for alias in node.names)

    def visit_ExceptHandler(self, node):
        if node.name:
            self.names.add(node.name)
        for statement in node.body:
            self.visit(statement)

    def visit_Global(self, node):
        self.globals.update(node.names)

    def visit_Nonlocal(self, node):
        self.nonlocals.update(node.names)

    # Comprehension iteration targets belong to their own implicit scope.
    def visit_ListComp(self, node):
        self.visit(node.generators[0].iter)

    visit_SetComp = visit_GeneratorExp = visit_DictComp = visit_ListComp


class _Scope:
    def __init__(self, parent=None, bindings=None):
        self.parent = parent
        self.bindings = bindings or _Bindings()


class _Function:
    def __init__(self, node, parent, defaults):
        self.node, self.parent, self.defaults = node, parent, defaults


# Values retain every known provenance at control-flow joins. An unknown value
# never erases a known Robot/module/result alternative. No user code is run.
_UNKNOWN = frozenset({("unknown", None)})


def _value(tag, value):
    return frozenset({(tag, value)})


def _union(values):
    return frozenset(item for value in values for item in value) or _UNKNOWN


class _PolicyAudit:
    def __init__(self, task, trees):
        self.trees = trees
        ecm = task in _ECM_TASKS
        self.properties = ECM_ROBOT_PROPERTIES if ecm else PSM_ROBOT_PROPERTIES
        self.methods = ECM_ROBOT_METHODS if ecm else PSM_ROBOT_METHODS
        self.module = _Scope()
        self.state = {self.module: {"robo": _value("kind", "robot"),
                                  **{k: _value("module", v) for k, v in _SESSION_MODULES.items()}}}
        self.functions, self.called, self.active = {}, set(), set()
        self.return_states = []
        self.loop_controls = []
        self.exception_states = []
        self.operations = 0

    def _tick(self):
        self.operations += 1
        _need(self.operations <= 100000, "static analysis complexity limit exceeded")

    def _exception_point(self, state):
        # Any expression/statement in a protected body may raise. Join its
        # current bindings, not merely try-entry and successful terminal state.
        for collector in self.exception_states:
            if collector:
                collector[0] = self._join((collector[0], state))
            else:
                collector.append(self._copy(state))

    @staticmethod
    def _copy(state):
        return {scope: dict(values) for scope, values in state.items()}

    @staticmethod
    def _join(states):
        result = {}
        for state in states:
            for scope in state:
                result.setdefault(scope, {})
        for scope, values in result.items():
            names = set().union(*(set(state.get(scope, {})) for state in states))
            for name in names:
                values[name] = _union(state.get(scope, {}).get(name, _UNKNOWN) for state in states)
        return result

    def _owner(self, scope, name):
        if name in scope.bindings.globals:
            return self.module
        if name in scope.bindings.nonlocals:
            outer = scope.parent
            while outer is not None and outer is not self.module:
                if name in outer.bindings.names:
                    return outer
                outer = outer.parent
            return self.module  # compile() normally rejects this case.
        return scope

    def _lookup(self, scope, name, state):
        owner = self._owner(scope, name)
        if owner is not scope:
            return state.get(owner, {}).get(name, _UNKNOWN)
        if name in state.get(scope, {}):
            return state[scope][name]
        if name in scope.bindings.names:
            return _UNKNOWN  # Local-before-assignment is not an outer binding.
        return self._lookup(scope.parent, name, state) if scope.parent else _UNKNOWN

    @staticmethod
    def _protected(value):
        return any(tag == "module" or (tag == "kind" and item == "robot") for tag, item in value)

    def _bind(self, scope, name, value, state, *, imported=False):
        # Re-importing the exact native public module is harmless. Parameters,
        # function names and aliases cannot shadow the native session bindings.
        _need(name not in _SESSION_NAMES or
              (imported and value == _value("module", _SESSION_MODULES.get(name))),
              f"cannot rebind native session name: {name}")
        owner = self._owner(scope, name)
        if owner is not scope:
            _need(not self._protected(self._lookup(scope, name, state)),
                  "cannot rebind host/module globals")
        state.setdefault(owner, {})[name] = value

    def _assign(self, target, value, scope, state):
        if isinstance(target, ast.Name):
            self._bind(scope, target.id, value, state)
        elif isinstance(target, (ast.Tuple, ast.List)):
            sequences = [items for tag, items in value if tag == "sequence"]
            for index, child in enumerate(target.elts):
                selected = [items[index] for items in sequences if index < len(items)]
                self._assign(child, _union(selected), scope, state)
        elif isinstance(target, ast.Starred):
            self._assign(target.value, _UNKNOWN, scope, state)
        elif isinstance(target, ast.Subscript):
            owner = self._expr(target.value, scope, state)
            self._expr(target.slice, scope, state)
            _need(not self._protected(owner), "module/Robot subscript mutation is forbidden")
        else:
            _need(False, "attribute mutation or unsupported assignment target is forbidden")

    @staticmethod
    def check_import(path):
        parts = path.split(".")
        _need(parts[0] in ALLOWED_MODULES, f"module is outside native whitelist: {path}")
        _need(not any(p in _FORBIDDEN or (p.startswith("_") and p != "__future__")
                      for p in parts), f"forbidden module member: {path}")
        _need(not any(p in _CASE_NAMES for p in parts) or path in _RNG_SEED_PATHS,
              f"case identity import forbidden: {path}")
        _need(not any(path == prefix or path.startswith(prefix + ".") for prefix in _EXTERNAL_DATA_MODULES),
              f"external-data/host module forbidden: {path}")

    def _lexical_checks(self):
        """Deny prohibited syntax even in unreachable/uncalled code."""
        for tree in self.trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    _need(node.id not in _FORBIDDEN and not node.id.startswith("__"),
                          f"forbidden policy name: {node.id}")
                elif isinstance(node, ast.Attribute):
                    _need(isinstance(node.ctx, ast.Load), "attribute mutation is forbidden")
                    _need(node.attr not in _FORBIDDEN and not node.attr.startswith("_"),
                          f"forbidden policy attribute: {node.attr}")
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    # Blocks direct dictionary indexing/formatting with host
                    # identity names as well as reflective string probes.
                    _need(node.value not in _CASE_NAMES and node.value not in _FORBIDDEN
                          and not node.value.startswith("__"),
                          f"forbidden identity/host literal: {node.value}")
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        self.check_import(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    _need(node.level == 0 and node.module is not None, "relative imports are forbidden")
                    self.check_import(node.module)
                    for alias in node.names:
                        _need(alias.name != "*", "wildcard imports are forbidden")
                        self.check_import(node.module + "." + alias.name)
                elif isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef, ast.Await, ast.Yield,
                                       ast.YieldFrom, ast.GeneratorExp)):
                    _need(False, "classes, async and generators are outside static analysis; use list comprehensions")
                elif isinstance(node, ast.Try) and node.finalbody:
                    _need(False, "try/finally is outside static analysis; ordinary try/except is supported")
                elif isinstance(node, (ast.FunctionDef, ast.Lambda)):
                    _need(not getattr(node, "decorator_list", []),
                          "decorated helpers are outside static analysis")
                    args = node.args
                    names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
                    names += [a.arg for a in (args.vararg, args.kwarg) if a]
                    if isinstance(node, ast.FunctionDef):
                        names.append(node.name)
                    _need(not any(name in _SESSION_NAMES for name in names),
                          "cannot rebind native session name in helper signature")
                elif isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                    _need(not any(isinstance(child, ast.NamedExpr) for child in ast.walk(node)),
                          "comprehension assignment expressions are outside static analysis")
                if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                    _need(node.id not in _SESSION_NAMES,
                          f"cannot rebind native session name: {node.id}")

    def _attribute(self, owner, attr):
        result = []
        for tag, item in owner:
            if tag == "module":
                path = item + "." + attr
                self.check_import(path)
                result.append(_value("module", path))
            elif tag == "kind" and item == "robot":
                _need(attr in self.properties or attr in self.methods, f"not a public Robot member: {attr}")
                result.append(_value("method", attr) if attr in self.methods else _value("property", attr))
            elif tag == "kind" and item in PUBLIC_DATA_FIELDS:
                _need(attr in PUBLIC_DATA_FIELDS[item], f"not a public {item} field: {attr}")
                result.append(_value("kind", "Move") if item == "MovePair" else _UNKNOWN)
            else:
                result.append(_UNKNOWN)
        _need(attr not in _CASE_NAMES or
              all(tag == "module" and path in _RNG_SEED_PATHS for tag, path in _union(result)),
              f"case identity attribute forbidden: {attr}")
        _need(attr != "show" or owner == _value("kind", "robot"),
              "external display/process APIs are forbidden")
        return _union(result)

    def _define(self, node, scope, state):
        args = node.args
        for arg in args.posonlyargs + args.args + args.kwonlyargs + [
                a for a in (args.vararg, args.kwarg) if a]:
            self._expr(arg.annotation, scope, state)
        self._expr(getattr(node, "returns", None), scope, state)
        positional = args.posonlyargs + args.args
        defaults = dict(zip((a.arg for a in positional[len(positional) - len(args.defaults):]),
                            (self._expr(v, scope, state) for v in args.defaults)))
        defaults.update((a.arg, self._expr(v, scope, state))
                        for a, v in zip(args.kwonlyargs, args.kw_defaults) if v is not None)
        key = (node, scope, tuple(defaults.items()))
        if key not in self.functions:
            self.functions[key] = _Function(node, scope, defaults)
        return _value("function", self.functions[key])

    def _call(self, function, positional, keywords, state):
        node = function.node
        _need(node not in self.active, "recursive helpers are outside bounded static analysis")
        self.active.add(node)
        self.called.add(function)
        self.return_states.append([])
        try:
            args = node.args
            body = node.body if isinstance(node, ast.FunctionDef) else []
            scope = _Scope(function.parent, _Bindings(body, args))
            state[scope] = {}
            parameters = args.posonlyargs + args.args
            for index, arg in enumerate(parameters):
                value = positional[index] if index < len(positional) else keywords.get(
                    arg.arg, function.defaults.get(arg.arg, _UNKNOWN))
                self._bind(scope, arg.arg, value, state)
            for arg in args.kwonlyargs:
                self._bind(scope, arg.arg, keywords.get(arg.arg, function.defaults.get(arg.arg, _UNKNOWN)), state)
            if args.vararg:
                self._bind(scope, args.vararg.arg, _value("sequence", tuple(positional[len(parameters):])), state)
            if args.kwarg:
                used = {a.arg for a in parameters + args.kwonlyargs}
                self._bind(scope, args.kwarg.arg, _value("mapping", tuple((k, v) for k, v in keywords.items()
                                                                        if k not in used)), state)
            if isinstance(node, ast.Lambda):
                return self._expr(node.body, scope, state)
            returned, _ = self._block(body, scope, state)
            if self.return_states[-1]:
                completed = self._join([state] + self.return_states[-1])
                state.clear()
                state.update(completed)
            return _union(returned)
        finally:
            self.return_states.pop()
            self.active.remove(node)

    def _expr(self, node, scope, state):
        self._tick()
        self._exception_point(state)
        if node is None:
            return _UNKNOWN
        if isinstance(node, ast.Name):
            value = self._lookup(scope, node.id, state)
            _need(node.id not in _CASE_NAMES or
                  all(tag == "module" and item in _RNG_SEED_PATHS for tag, item in value),
                  f"case identity name forbidden: {node.id}")
            return value
        if isinstance(node, ast.Attribute):
            return self._attribute(self._expr(node.value, scope, state), node.attr)
        if isinstance(node, ast.NamedExpr):
            value = self._expr(node.value, scope, state)
            self._assign(node.target, value, scope, state)
            return value
        if isinstance(node, ast.Lambda):
            return self._define(node, scope, state)
        if isinstance(node, ast.IfExp):
            self._expr(node.test, scope, state)
            left, right = self._copy(state), self._copy(state)
            value = _union((self._expr(node.body, scope, left), self._expr(node.orelse, scope, right)))
            state.clear()
            state.update(self._join((left, right)))
            return value
        if isinstance(node, ast.BoolOp):
            results, endings = [], []
            for value in node.values:
                results.append(self._expr(value, scope, state))
                endings.append(self._copy(state))
            state.clear()
            state.update(self._join(endings))
            return _union(results)
        if isinstance(node, ast.Compare):
            self._expr(node.left, scope, state)
            endings = []
            for value in node.comparators:
                self._expr(value, scope, state)
                endings.append(self._copy(state))
            state.clear()
            state.update(self._join(endings))
            return _UNKNOWN
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return _value("sequence", tuple(self._expr(v, scope, state) for v in node.elts))
        if isinstance(node, ast.Dict):
            values = []
            for key, val in zip(node.keys, node.values):
                self._expr(key, scope, state)
                value = self._expr(val, scope, state)
                values.append((key.value if isinstance(key, ast.Constant) else None, value))
            return _value("mapping", tuple(values))
        if isinstance(node, ast.Subscript):
            value = self._expr(node.value, scope, state)
            self._expr(node.slice, scope, state)
            selected = []
            key = node.slice.value if isinstance(node.slice, ast.Constant) else None
            for tag, items in value:
                if tag == "sequence":
                    selected.extend([items[key]] if type(key) is int and -len(items) <= key < len(items) else items)
                elif tag == "mapping":
                    selected.extend(v for k, v in items if key is None or k is None or key == k)
            return _union(selected)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            inner = _Scope(scope)
            state[inner] = {}
            for generator in node.generators:
                iterable = self._expr(generator.iter, scope if generator is node.generators[0] else inner, state)
                self._assign(generator.target, self._elements(iterable), inner, state)
                for condition in generator.ifs:
                    self._expr(condition, inner, state)
            if isinstance(node, ast.DictComp):
                self._expr(node.key, inner, state)
                return _value("mapping", ((None, self._expr(node.value, inner, state)),))
            return _value("sequence", (self._expr(node.elt, inner, state),))
        if isinstance(node, ast.Call):
            callable_value = self._expr(node.func, scope, state)
            positional, keywords = [], {}
            for arg in node.args:
                if isinstance(arg, ast.Starred):
                    expanded = self._expr(arg.value, scope, state)
                    sequences = [items for tag, items in expanded if tag == "sequence"]
                    _need(len(sequences) == 1 and len(expanded) == 1,
                          "dynamic positional unpacking is outside static analysis")
                    positional.extend(sequences[0])
                else:
                    positional.append(self._expr(arg, scope, state))
            for kw in node.keywords:
                value = self._expr(kw.value, scope, state)
                if kw.arg is None:
                    maps = [items for tag, items in value if tag == "mapping"]
                    _need(len(maps) == 1 and len(value) == 1 and all(type(k) is str for k, v in maps[0]),
                          "dynamic keyword unpacking is outside static analysis")
                    keywords.update(maps[0])
                else:
                    keywords[kw.arg] = value
            results, branches = [], []
            for tag, item in callable_value:
                branch = self._copy(state)
                if tag == "method":
                    results.append(_value("kind", self.methods[item]) if self.methods[item] else _UNKNOWN)
                elif tag == "property":
                    _need(False, "Robot properties are not callable")
                elif tag == "function":
                    results.append(self._call(item, positional, keywords, branch))
                else:
                    if tag == "module" and item in _RNG_SEED_PATHS:
                        values = node.args + [kw.value for kw in node.keywords]
                        _need(len(values) == 1 and isinstance(values[0], ast.Constant)
                              and type(values[0].value) is int,
                              "policy RNG seed must be one literal integer, not scene data or entropy")
                    results.append(_UNKNOWN)
                branches.append(branch)
            state.clear()
            state.update(self._join(branches))
            return _union(results)
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.expr):
                self._expr(child, scope, state)
        return _UNKNOWN

    @staticmethod
    def _elements(value):
        return _union(v for tag, items in value if tag == "sequence" for v in items)

    def _check_tail(self, statements, scope, state):
        # Contract restrictions apply to dead source too. Inspect it on a
        # disposable flow state; its returns/mutations do not affect callers.
        if statements:
            self.return_states.append([])
            loops, exceptions = self.loop_controls, self.exception_states
            self.loop_controls, self.exception_states = [], []
            try:
                self._block(statements, scope, self._copy(state))
            finally:
                self.loop_controls, self.exception_states = loops, exceptions
                self.return_states.pop()

    def _block(self, body, scope, state):
        returned = []
        for index, node in enumerate(body):
            self._tick()
            self._exception_point(state)
            if isinstance(node, ast.Expr):
                self._expr(node.value, scope, state)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                if isinstance(node, ast.AnnAssign):
                    self._expr(node.annotation, scope, state)
                    if node.value is None:
                        continue  # A bare annotation does not overwrite a value.
                value = self._expr(node.value, scope, state)
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    self._assign(target, value, scope, state)
            elif isinstance(node, ast.AugAssign):
                self._expr(node.target, scope, state)
                self._expr(node.value, scope, state)
                self._assign(node.target, _UNKNOWN, scope, state)
            elif isinstance(node, ast.Delete):
                for target in node.targets:
                    self._assign(target, _UNKNOWN, scope, state)
            elif isinstance(node, ast.FunctionDef):
                self._bind(scope, node.name, self._define(node, scope, state), state)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    path = alias.name if isinstance(node, ast.Import) else node.module + "." + alias.name
                    name = alias.asname or (alias.name.split(".")[0] if isinstance(node, ast.Import) else alias.name)
                    if isinstance(node, ast.Import) and not alias.asname:
                        path = path.split(".")[0]
                    self._bind(scope, name, _value("module", path), state, imported=True)
            elif isinstance(node, (ast.Global, ast.Nonlocal)):
                _need(not any(self._protected(self._lookup(scope, name, state)) for name in node.names),
                      "cannot rebind host/module globals")
            elif isinstance(node, ast.If):
                self._expr(node.test, scope, state)
                branches = []
                for statements in (node.body, node.orelse):
                    branch = self._copy(state)
                    values, falls = self._block(statements, scope, branch)
                    returned.extend(values)
                    if falls:
                        branches.append(branch)
                if not branches:
                    self._check_tail(body[index + 1:], scope, state)
                    return returned, False
                state.clear()
                state.update(self._join(branches))
            elif isinstance(node, (ast.For, ast.While)):
                if isinstance(node, ast.For):
                    iterable = self._expr(node.iter, scope, state)
                entry = self._copy(state)
                breaks, test_exits = [], []
                for _ in range(32):
                    branch = self._copy(state)
                    if isinstance(node, ast.For):
                        self._assign(node.target, self._elements(iterable), scope, branch)
                    else:
                        self._expr(node.test, scope, branch)
                        test_exits.append(self._copy(branch))
                    control = {"break": [], "continue": []}
                    self.loop_controls.append(control)
                    try:
                        values, falls = self._block(node.body, scope, branch)
                    finally:
                        self.loop_controls.pop()
                    returned.extend(values)
                    breaks.extend(control["break"])
                    joined = self._join([entry] + ([branch] if falls else []) + control["continue"])
                    # Function-call frames are private; only preexisting scopes
                    # determine the loop's fixed point, avoiding unbounded frames.
                    stable = all(joined.get(s) == state.get(s) for s in entry)
                    state.clear()
                    state.update(joined)
                    if stable:
                        break
                else:
                    _need(False, "loop provenance did not converge within static analysis limit")
                if test_exits:
                    merged = self._join([state] + test_exits)
                    state.clear()
                    state.update(merged)
                values, _ = self._block(node.orelse, scope, state)
                returned.extend(values)
                if breaks:
                    merged = self._join([state] + breaks)
                    state.clear()
                    state.update(merged)
            elif isinstance(node, ast.Try):
                entry, branches = self._copy(state), []
                branch = self._copy(state)
                intermediate = []
                self.exception_states.append(intermediate)
                try:
                    values, falls = self._block(node.body, scope, branch)
                finally:
                    self.exception_states.pop()
                returned.extend(values)
                exceptional = self._join([entry, branch] + intermediate)
                if falls:
                    values, falls = self._block(node.orelse, scope, branch)
                    returned.extend(values)
                    if falls:
                        branches.append(branch)
                for handler in node.handlers:
                    branch = self._copy(exceptional)
                    self._expr(handler.type, scope, branch)
                    if handler.name:
                        self._bind(scope, handler.name, _UNKNOWN, branch)
                    values, falls = self._block(handler.body, scope, branch)
                    returned.extend(values)
                    if falls:
                        branches.append(branch)
                state.clear()
                state.update(self._join(branches or [exceptional]))
                values, final_falls = self._block(node.finalbody, scope, state)
                returned.extend(values)
                if not branches or not final_falls:
                    self._check_tail(body[index + 1:], scope, state)
                    return returned, False
            elif isinstance(node, ast.With):
                for item in node.items:
                    value = self._expr(item.context_expr, scope, state)
                    if item.optional_vars:
                        self._assign(item.optional_vars, value, scope, state)
                values, falls = self._block(node.body, scope, state)
                returned.extend(values)
                if not falls:
                    self._check_tail(body[index + 1:], scope, state)
                    return returned, False
            elif isinstance(node, ast.Return):
                returned.append(self._expr(node.value, scope, state))
                if self.return_states:
                    self.return_states[-1].append(self._copy(state))
                self._check_tail(body[index + 1:], scope, state)
                return returned, False
            elif isinstance(node, ast.Raise):
                self._expr(node.exc, scope, state)
                self._expr(node.cause, scope, state)
                self._check_tail(body[index + 1:], scope, state)
                return returned, False
            elif isinstance(node, (ast.Break, ast.Continue)):
                if self.loop_controls:
                    kind = "break" if isinstance(node, ast.Break) else "continue"
                    self.loop_controls[-1][kind].append(self._copy(state))
                self._check_tail(body[index + 1:], scope, state)
                return returned, False
            elif isinstance(node, ast.Assert):
                self._expr(node.test, scope, state)
                self._expr(node.msg, scope, state)
            elif not isinstance(node, ast.Pass):
                _need(False, f"unsupported static statement: {type(node).__name__}")
        return returned, True

    def check(self):
        self._lexical_checks()
        for tree in self.trees:
            self._block(tree.body, self.module, self.state)
        # Check known direct accesses in uncalled helpers too, using unknown
        # actual arguments and their captured defaults. Their hypothetical
        # side effects never alter the persistent module's flow state.
        checked = set()
        review_states = {}
        while True:
            pending = [fn for fn in self.functions.values() if fn not in self.called and fn not in checked]
            if not pending:
                break
            for function in pending:
                if function in self.called:
                    continue  # An earlier helper's analysis may have called it.
                checked.add(function)
                before = set(self.functions.values())
                hypothetical = self._copy(review_states.get(function, self.state))
                self._call(function, [], {}, hypothetical)
                for nested in set(self.functions.values()) - before:
                    # A nested uncalled helper needs its parent's hypothetical
                    # locals, not a same-name binding from the module.
                    review_states[nested] = self._copy(hypothetical)


def validate_candidate(payload):
    """Return a deep copy with its verified canonical hash; never execute code."""
    _need(type(payload) is dict, "candidate must be an object")
    _need(set(payload) in (_FIELDS, _FIELDS | {"candidate_sha256"}), "candidate has invalid fields")
    _need(payload["schema"] == SCHEMA, "unsupported candidate schema")
    _need(type(payload["task"]) is str and payload["task"] in TASKS, "unknown candidate task")
    for field in ("source_bundle_sha256", "parent_policy_sha256"):
        _need(type(payload[field]) is str and _SHA.fullmatch(payload[field]), f"invalid {field}")
    cells = payload["cells"]
    _need(type(cells) is list and 1 <= len(cells) <= MAX_CELLS, "candidate requires 1-16 Python cells")
    trees = []
    for index, cell in enumerate(cells):
        _exact_keys(cell, {"title", "code"}, f"cell {index}")
        _text(cell["title"], f"cell {index} title")
        _text(cell["code"], f"cell {index} code")
        try:
            tree = ast.parse(cell["code"], filename=f"<candidate-cell-{index + 1}>", mode="exec")
            compile(tree, f"<candidate-cell-{index + 1}>", "exec", dont_inherit=True)
        except (SyntaxError, ValueError, TypeError) as exc:
            raise ValueError(f"cell {index} does not compile: {exc}") from exc
        flags = audit_source(cell["code"])
        _need(not flags, f"cell {index} native audit flags: {flags}")
        trees.append(tree)
    _PolicyAudit(payload["task"], trees).check()
    _exact_keys(payload["finish"], {"status", "summary"}, "finish")
    _need(type(payload["finish"]["status"]) is str and
          payload["finish"]["status"] in {"success", "failure", "stuck"}, "invalid native finish status")
    _text(payload["finish"]["summary"], "finish summary")
    expected = candidate_hash(payload)
    if "candidate_sha256" in payload:
        _need(type(payload["candidate_sha256"]) is str and payload["candidate_sha256"] == expected,
              "candidate hash does not match content")
    normalized = copy.deepcopy(payload)
    normalized["candidate_sha256"] = expected
    return normalized


def verify_source_parent(payload, bundle, ancestors=()):
    """Check direct-parent-to-P0 ancestry; this does not certify gate acceptance.

    Caller must independently verify the frozen bundle and persist all ancestors.
    The final link identifies the FULL original policy, not its response list.
    """
    normalized = validate_candidate(payload)
    _need(normalized["source_bundle_sha256"] == bundle.get("bundle_sha256"), "different source bundle")
    task = normalized["task"]
    _need(type(bundle.get("policies")) is dict and task in bundle["policies"], "source task missing")
    _need(type(ancestors) in (list, tuple), "ancestors must be an ordered list or tuple")
    seen = {normalized["candidate_sha256"]}
    parent = normalized["parent_policy_sha256"]
    for raw_ancestor in ancestors:
        ancestor = validate_candidate(raw_ancestor)
        _need(ancestor["task"] == task and ancestor["source_bundle_sha256"] == bundle["bundle_sha256"],
              "ancestor task/source differs")
        _need(ancestor["candidate_sha256"] not in seen, "duplicate or cyclic ancestor")
        _need(parent == ancestor["candidate_sha256"], "ancestor chain has a missing or unordered link")
        seen.add(ancestor["candidate_sha256"])
        parent = ancestor["parent_policy_sha256"]
    _need(parent == digest(bundle["policies"][task]),
          "parent must identify the full original P0 policy object")


def candidate_responses(payload):
    """One native Python call per cell and one finish; no source-sequence rewrite."""
    policy = validate_candidate(payload)
    response = []
    prefix = policy["candidate_sha256"][:16]
    calls = [("python", {"code": cell["code"]}) for cell in policy["cells"]]
    calls.append(("finish", policy["finish"]))
    for index, (name, arguments) in enumerate(calls, 1):
        response.append({"role": "assistant", "content": None, "tool_calls": [{
            "id": f"repair_{prefix}_{index:02d}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False,
                sort_keys=True, separators=(",", ":"), allow_nan=False)}}]})
    return response
