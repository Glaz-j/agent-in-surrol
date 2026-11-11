"""The predeclared matrix; independent seeds are never opened by preparation."""
import hashlib
from functools import lru_cache
from pathlib import Path

from repro.deployment.suite import SOURCES, implementation as deployment_identity
from repro.library_contract_runtime.transport import static_contract
from repro.offline.bundle import read
from repro.offline.identity import digest
from repro.paired.suite import TASKS
from .program import configuration

ROOT = Path(__file__).resolve().parents[2]
ARMS = ("p0", "speed", "recover", "fusion", "simple")
STRESS_TASKS = ("NeedlePick", "PegTransfer", "BiPegTransfer")
STRESS_CONDITIONS = ("position6", "attenuation_long", "attenuation_strong")


@lru_cache(maxsize=1)
def dependencies():
    # Each episode is a fresh process. Hash the actual shared dependency graph
    # once at its entry, rather than rewalking it through unrelated helper suites.
    return {"deployment": deployment_identity(), "static_checker_contract": static_contract(),
            "static_contract_source_sha256": hashlib.sha256((ROOT / "repro/library_contract_runtime/transport.py").read_bytes()).hexdigest()}


def implementation():
    # Keep this package's hashes fresh on every call, including freeze validation.
    return {**dependencies(),
            "confirmation_sources": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(Path(__file__).parent.glob("*.py"))}}


def selections(stage):
    if stage == "parity":
        return [(s, t, s, "clean", "p0", "parity") for s in (0, 1, 2) for t in TASKS]
    if stage != "confirmation":
        raise ValueError("unknown confirmation stage")
    cases = []
    for source in (0, 1, 2):
        for seed in range(1000, 1010 if source == 0 else 1003):
            cases.extend((source, task, seed, "clean", arm, "normal") for task in TASKS for arm in ARMS)
        for seed in range(1000, 1004):
            cases.extend((source, task, seed, condition, arm, "stress")
                         for task in STRESS_TASKS for condition in STRESS_CONDITIONS for arm in ARMS)
    # The native reference has no cached source. Source zero here is a provenance
    # placeholder only; its replies come entirely from the current model calls.
    for seed in range(1000, 1010):
        cases.extend((0, task, seed, "clean", "online", "native_normal") for task in TASKS)
    for seed in range(1000, 1004):
        for task in STRESS_TASKS:
            for condition in STRESS_CONDITIONS:
                cases.append((0, task, seed, condition, "online", "native_stress"))
                cases.extend((0, task, seed, condition, arm, "scheduling") for arm in ("hybrid", "periodic", "trigger"))
    return cases


def cases(stage):
    bundles = {s:read(ROOT / path) for s,path in SOURCES.items()}
    result = []
    for source, task, seed, condition, policy, group in selections(stage):
        bundle = bundles[source]
        result.append({"id":f"{task}_r{source}_s{seed}_{condition}_{policy}", "task":task,
            "source":source, "seed":seed, "condition":condition, "policy":policy, "analysis_group":group,
            "bundle_path":SOURCES[source], "bundle_sha256":bundle["bundle_sha256"],
            "configuration":configuration(task,policy)})
    if len({c["id"] for c in result}) != len(result):
        raise ValueError("duplicate confirmation episode")
    return result


def validate_freeze(path):
    freeze = read(path)
    if freeze["schema"] != "confirmation-freeze-v1" or freeze["sha256"] != digest({k:v for k,v in freeze.items() if k != "sha256"}):
        raise ValueError("confirmation freeze identity")
    if freeze["implementation"] != implementation() or freeze["cases"] != cases("confirmation"):
        raise ValueError("frozen algorithm/matrix changed")
    for evidence in freeze["evidence"]:
        if hashlib.sha256((ROOT / evidence["path"]).read_bytes()).hexdigest() != evidence["sha256"]:
            raise ValueError("freeze evidence changed: " + evidence["path"])
    return freeze
