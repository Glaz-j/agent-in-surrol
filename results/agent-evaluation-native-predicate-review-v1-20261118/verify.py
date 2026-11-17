"""Verify a sealed, read-only BiPegTransfer predicate review; no simulator/model."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import tarfile


def check(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(root, review):
    releases = root / "results/agent-evaluation-formal-v1-20261117"
    protocol = json.loads((releases / "protocol.json").read_bytes())
    check(protocol["sha256"] == review["protocol_sha256"], "protocol differs")
    expected_sources = {"resources/official_code/SurRoL/surrol/tasks/peg_transfer_bimanual.py",
        "resources/official_code/SurRoL/surrol/tasks/psm_env.py",
        "resources/official_code/SurRoL/surrol/gym/surrol_env.py", "repro/code_as_action/surrol_adapter.py"}
    check(set(review["source_sha256"]) == expected_sources, "source coverage differs")
    check(review["verifier_sha256"] == sha(Path(__file__).read_bytes()), "verifier source differs")
    pinned = protocol["sources"]["agent_runtime"]["shared_sources_and_assets"]["files"]
    for name, digest in review["source_sha256"].items():
        check(pinned[name] == digest == sha((root / name).read_bytes()), "frozen source differs: " + name)
    batch = releases / "batches" / review["batch_id"]
    receipt = json.loads((batch / "archive.json").read_bytes())
    packed = (batch / "evidence.tar.gz").read_bytes()
    check(sha(packed) == receipt["archive_sha256"] == review["archive_sha256"], "archive differs")
    audit_raw = (batch / "audit.json").read_bytes()
    check(sha(audit_raw) == receipt["audit_sha256"] == review["audit_sha256"], "audit differs")
    audit = json.loads(audit_raw)
    indexed = {r["case"]["id"]: r for r in audit["rows"]}
    check(audit["attempted_in_full"] and audit["protocol_sha256"] == protocol["sha256"], "batch not fully audited")
    expected = {f"B2_BiPegTransfer_s871001_{m}_high_r0" for m in ("direct", "react", "cap", "codeact", "pyrua")}
    check(len(review["cases"]) == 5 and {c["case_id"] for c in review["cases"]} == expected,
          "paired scene coverage differs")
    checked = []
    with tarfile.open(batch / "evidence.tar.gz", "r:gz") as archive:
        members = archive.getmembers()
        by_name = {m.name: m for m in members}
        check(len(members) == len(by_name), "duplicate archive member")

        def read_member(name):
            member = by_name[name]
            check(member.isfile(), "source member is not a regular file")
            return archive.extractfile(member).read()

        for row in review["cases"]:
            identity = row["case_id"]
            prefix = review["batch_id"] + "/" + identity + "/episode/"
            result_raw = read_member(prefix + "result.json")
            state_raw = read_member(prefix + "final_state.json")
            check(sha(result_raw) == row["result_sha256"] == indexed[identity]["result_sha256"], "result differs")
            result = json.loads(result_raw)
            check(sha(state_raw) == row["final_state_sha256"] == result["evidence_sha256"]["final_state.json"],
                  "final state differs")
            states = json.loads(state_raw)
            s = states[0]
            check(len(states) == 2 and all(v["achieved_goal"] == s["achieved_goal"]
                and v["desired_goal"] == s["desired_goal"] for v in states), "arm goal views differ")
            check(s["achieved_goal"] == s["object_pos"], "goal point differs from object base")
            check(row["achieved_goal"] == s["achieved_goal"] and row["desired_goal"] == s["desired_goal"],
                  "reviewed coordinates differ")
            scale = s["world_scale"]
            check(scale == row["world_scale"] == 5, "scale differs")
            xy = math.dist(s["achieved_goal"][:2], s["desired_goal"][:2])
            z = abs(s["achieved_goal"][2] - s["desired_goal"][2])
            for key, value in (("xy_error", xy), ("absolute_z_error", z),
                               ("xy_tolerance", .005*scale), ("z_tolerance", .004*scale)):
                check(math.isclose(row[key], value, rel_tol=0, abs_tol=1e-12), "arithmetic differs: " + key)
            x_pass, z_pass = xy < .005*scale, z < .004*scale
            check(row["xy_pass"] is x_pass and row["z_pass"] is z_pass, "predicate term differs")
            native = result["success"]
            check(native is indexed[identity]["native_success"] is s["success"] is row["native_success"],
                  "native verdict differs")
            check(native is (x_pass and z_pass), "rounded endpoint disagrees with native verdict")
            check(result["env_steps"] == row["environment_steps"], "step count differs")
            checked.append(identity)
    return {"verified_cases": len(checked), "frozen_source_files": len(review["source_sha256"]),
            "model_calls_added": 0, "environment_executions_added": 0, "scoring_changed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--review", type=Path, default=Path(__file__).with_name("review.json"))
    args = parser.parse_args()
    print(json.dumps(verify(args.repo.resolve(), json.loads(args.review.read_bytes()))))
