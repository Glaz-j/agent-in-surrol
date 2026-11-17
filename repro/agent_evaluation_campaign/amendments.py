"""One explicit source amendment; original cases, protocol and attempts stay sealed."""
from __future__ import annotations

import copy
import hashlib
import io
import json
from pathlib import Path
import tarfile

from repro.agent_evaluation.transport import encode

ROOT = Path(__file__).resolve().parents[2]
NAME = "ecm-language-cache-v1"
RELATIVE = Path("amendments") / (NAME + ".json")
START = 1506
PARENT = "4f2b63e2cc0b33d239b349c06f38d2a38388a7549f2270e596e05b2f4773cc5c"
CHANGES = frozenset(("repro/agent_evaluation_panels/language.py",
    "repro/agent_evaluation_campaign/protocol.py", "repro/agent_evaluation_campaign/runner.py",
    "repro/agent_evaluation_campaign/worker.py", "repro/agent_evaluation_campaign/amendments.py"))
SUPPORT = frozenset(("scripts/publish_agent_evaluation_batch.py",
    "scripts/check_agent_evaluation_language.py", "tests/test_agent_evaluation_amendment.py",
    "scripts/index_agent_evaluation_outcomes.py", "tests/test_agent_evaluation_outcomes.py",
    "scripts/register_ecm_language_amendment.py"))
ARTIFACTS = frozenset(NAME + suffix for suffix in
    ("-sources.tar.gz", "-validation.json", "-validation-evidence.tar.gz"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError("source amendment: " + message)


def load(base, plan, *, actual_sources=None, required=False):
    """Validate a closed source delta and its evidence, optionally against disk."""
    path = Path(base) / RELATIVE
    if not path.exists():
        require(not required, "registered manifest missing")
        return None
    manifest = json.loads(path.read_bytes())
    require(sha(encode({k: v for k, v in manifest.items() if k != "sha256"})) == manifest["sha256"], "manifest digest")
    require(manifest["schema"] == "surrol-source-amendment-v1" and manifest["name"] == NAME, "unrecognized amendment")
    require(manifest["parent_protocol_sha256"] == plan["sha256"] == PARENT, "parent protocol")
    require(manifest["effective_start_index"] == START, "effective boundary")
    require(plan["cases"][START-1]["id"] == "B1_ActiveTrack_s871009_codeact_high_r0", "failure boundary")
    require(set(manifest["changes"]) == CHANGES and set(manifest["support_sources"]) == SUPPORT, "source scope")
    require(set(manifest["artifacts"]) == ARTIFACTS, "artifact scope")
    parent = plan["sources"]["campaign_and_panels"]
    expected = copy.deepcopy(plan["sources"])
    for name, delta in manifest["changes"].items():
        require(delta["before"] == parent.get(name), "parent source: " + name)
        expected["campaign_and_panels"][name] = delta["after"]
    raw_artifacts = {}
    for name, digest in manifest["artifacts"].items():
        raw = (path.parent / name).read_bytes()
        require(sha(raw) == digest, "artifact hash: " + name)
        raw_artifacts[name] = raw
    validation = json.loads(raw_artifacts[NAME + "-validation.json"])
    require(validation["parent_protocol_sha256"] == PARENT and validation["checks"] == 40
        and validation["all_checks_passed"] and validation["model_requests"] == 0
        and validation["development_seeds_only"] == [0, 1]
        and validation["legacy_psm_successes"] == 24 and validation["legacy_ecm_attribute_errors"] == 16,
        "non-model validation")
    require(validation["fixed_source_sha256"] == manifest["changes"]["repro/agent_evaluation_panels/language.py"]["after"], "validated fix differs")
    require(validation["validation_source_sha256"] == manifest["support_sources"]["scripts/check_agent_evaluation_language.py"], "validation script differs")
    expected_members = {}
    for name, delta in manifest["changes"].items():
        if delta["before"] is not None:
            expected_members["before/" + name] = delta["before"]
        expected_members["after/" + name] = delta["after"]
    expected_members.update({"after/" + k: v for k, v in manifest["support_sources"].items()})
    with tarfile.open(fileobj=io.BytesIO(raw_artifacts[NAME + "-sources.tar.gz"]), mode="r:gz") as bundle:
        members = bundle.getmembers()
        require(len(members) == len(expected_members) and {m.name for m in members} == set(expected_members), "source bundle members")
        for member in members:
            require(member.isfile() and sha(bundle.extractfile(member).read()) == expected_members[member.name], "source bundle hash")
    if actual_sources is not None:
        require(actual_sources == expected, "unregistered implementation change")
        for name, digest in manifest["support_sources"].items():
            require(sha((ROOT / name).read_bytes()) == digest, "support source differs: " + name)
    return manifest


def mirror(protocol, root, plan):
    """Copy the registered sidecar and evidence into the immutable run root."""
    base, root = Path(protocol).parent, Path(root)
    manifest = load(base, plan)
    if manifest is None:
        return None
    for relative in (RELATIVE, *(RELATIVE.parent / n for n in manifest["artifacts"])):
        raw, target = (base / relative).read_bytes(), root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            require(target.read_bytes() == raw, "run amendment mirror changed")
        else:
            with target.open("xb") as stream:
                stream.write(raw)
    return manifest


def receipt(plan, index, manifest):
    if index < START:
        return None
    require(manifest is not None, "new case has no source amendment")
    return {"schema": "surrol-case-source-amendment-v1", "protocol_sha256": plan["sha256"],
        "amendment_sha256": manifest["sha256"], "index": index,
        "case_sha256": sha(encode(plan["cases"][index]))}


def verify_case(folder, plan, index, manifest, *, process=None):
    path = Path(folder) / "source-amendment.json"
    expected = receipt(plan, index, manifest)
    if expected is None:
        require(not path.exists() and (process is None or "source_amendment_sha256" not in process), "legacy attempt was relabeled")
    else:
        require(path.exists() and json.loads(path.read_bytes()) == expected, "case receipt differs")
        if process is not None:
            require(process.get("source_amendment_sha256") == manifest["sha256"], "process source binding differs")
