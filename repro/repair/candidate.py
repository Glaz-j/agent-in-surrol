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
STATIC_CHECK_VERSION = "repair-static-v1"
STATIC_CHECK_LIMITATIONS = (
    "Conservative static checks are not a complete Python security boundary or a "
    "proof of absence of scene memorization; native sandbox, watchdog, frozen "
    "evaluator and evidence auditing are still required."
)
MAX_CELLS = 16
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


class _PolicyAudit:
    def __init__(self, task, trees):
        self.trees = trees
        ecm = task in _ECM_TASKS
        self.properties = ECM_ROBOT_PROPERTIES if ecm else PSM_ROBOT_PROPERTIES
        self.methods = ECM_ROBOT_METHODS if ecm else PSM_ROBOT_METHODS
        self.types = {"robo": "robot"}
        self.modules = {"np": "numpy", "numpy": "numpy", "math": "math", "time": "time"}
        self.functions = {}

    def path(self, node):
        if isinstance(node, ast.Name):
            return self.modules.get(node.id)
        if isinstance(node, ast.Attribute):
            root = self.path(node.value)
            return f"{root}.{node.attr}" if root else None
        return None

    def kind(self, node):
        if isinstance(node, ast.Name):
            return self.types.get(node.id)
        if isinstance(node, ast.Attribute):
            owner = self.kind(node.value)
            if owner == "robot" and node.attr in self.methods:
                return "method:" + node.attr
            if owner == "MovePair" and node.attr in ("first", "second"):
                return "Move"
        if isinstance(node, ast.Call):
            called = self.kind(node.func)
            if called and called.startswith("method:"):
                return self.methods[called.split(":", 1)[1]]
        return None

    def imports(self):
        for tree in self.trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.check_import(alias.name)
                        self.modules[alias.asname or alias.name.split(".")[0]] = (
                            alias.name if alias.asname else alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    _need(node.level == 0 and node.module is not None, "relative imports are forbidden")
                    self.check_import(node.module)
                    for alias in node.names:
                        _need(alias.name != "*", "wildcard imports are forbidden")
                        path = node.module + "." + alias.name
                        self.check_import(path)
                        self.modules[alias.asname or alias.name] = path
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.functions[node.name] = node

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

    def infer(self):
        # Conservative cross-cell union: later assignments do not erase an
        # earlier robot/result alias. Propagate simple aliases and helper args.
        nodes = [node for tree in self.trees for node in ast.walk(tree)]
        for _ in range(len(nodes) + 1):
            before = (dict(self.types), dict(self.modules))
            for node in nodes:
                if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    value = node.value
                    for target in targets:
                        if isinstance(target, ast.Name) and value is not None:
                            kind, path = self.kind(value), self.path(value)
                            if kind:
                                self.types.setdefault(target.id, kind)
                            if path:
                                self.modules.setdefault(target.id, path)
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    function = self.functions.get(node.func.id)
                    if function is not None:
                        params = function.args.posonlyargs + function.args.args
                        bindings = list(zip((p.arg for p in params), node.args))
                        bindings += [(kw.arg, kw.value) for kw in node.keywords if kw.arg]
                        for name, value in bindings:
                            if self.kind(value):
                                self.types.setdefault(name, self.kind(value))
                            if self.path(value):
                                self.modules.setdefault(name, self.path(value))
            if before == (self.types, self.modules):
                break

    def check(self):
        self.imports()
        self.infer()
        for tree in self.trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    _need(node.id not in _FORBIDDEN and not node.id.startswith("__"),
                          f"forbidden policy name: {node.id}")
                    _need(node.id not in _CASE_NAMES or self.modules.get(node.id) in _RNG_SEED_PATHS,
                          f"case identity name forbidden: {node.id}")
                elif isinstance(node, ast.Attribute):
                    _need(isinstance(node.ctx, ast.Load), "attribute mutation is forbidden")
                    _need(node.attr not in _FORBIDDEN and not node.attr.startswith("_"),
                          f"forbidden policy attribute: {node.attr}")
                    _need(node.attr not in _CASE_NAMES or self.path(node) in _RNG_SEED_PATHS,
                          f"case identity attribute forbidden: {node.attr}")
                    owner = self.kind(node.value)
                    path = self.path(node)
                    if path:
                        self.check_import(path)
                    _need(node.attr != "show" or owner == "robot", "external display/process APIs are forbidden")
                    if owner == "robot":
                        _need(node.attr in self.properties or node.attr in self.methods,
                              f"not a public Robot member: {node.attr}")
                    elif owner in PUBLIC_DATA_FIELDS:
                        _need(node.attr in PUBLIC_DATA_FIELDS[owner],
                              f"not a public {owner} field: {node.attr}")
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    # Blocks direct dictionary indexing/formatting with host
                    # identity names as well as reflective string probes.
                    _need(node.value not in _CASE_NAMES and node.value not in _FORBIDDEN
                          and not node.value.startswith("__"),
                          f"forbidden identity/host literal: {node.value}")
                elif isinstance(node, ast.Subscript) and not isinstance(node.ctx, ast.Load):
                    _need(self.path(node.value) is None and self.kind(node.value) != "robot",
                          "module/Robot subscript mutation is forbidden")
                elif isinstance(node, (ast.Global, ast.Nonlocal)):
                    _need(not any(name in self.modules or self.types.get(name) == "robot"
                                  for name in node.names), "cannot rebind host/module globals")
                elif isinstance(node, ast.Call):
                    path = self.path(node.func)
                    if path in _RNG_SEED_PATHS:
                        values = node.args + [kw.value for kw in node.keywords]
                        _need(len(values) == 1 and isinstance(values[0], ast.Constant)
                              and type(values[0].value) is int,
                              "policy RNG seed must be one literal integer, not scene data or entropy")
                    if isinstance(node.func, ast.Attribute) and self.kind(node.func.value) == "robot":
                        _need(node.func.attr in self.methods, "Robot properties are not callable")
                if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                    _need(node.id not in {"robo", "display", "log", "np", "numpy", "math", "time"},
                          f"cannot rebind native session name: {node.id}")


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
