"""Freeze archived development CaP policies, execute them offline and audit scene pairs."""

import argparse
import contextlib
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import signal
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
RESULTS = ROOT / "results"
DEV = RESULTS / "agent-evaluation-development-v2-20261117"
FORMAL = RESULTS / "agent-evaluation-formal-v1-20261117"
ANALYSIS = RESULTS / "agent-evaluation-analysis-2700-v1-20261118/analysis.json"
RELEASE = RESULTS / "agent-evaluation-frozen-cap-v1-20261118"
FIELDS = ("initial_scene_sha256", "initial_observation_sha256", "initial_images", "trajectory_sha256")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, indent=2, sort_keys=True) + "\n").encode())


def check(ok, message):
    if not ok:
        raise ValueError(message)


def freeze():
    archive = DEV / "evidence.tar.gz"
    check(sha(archive) == read(DEV / "archive.json")["archive_sha256"], "development archive")
    plan = read(DEV / "protocol.json")
    audit = {r["task"]: r for r in read(DEV / "audit.json")["rows"] if r["method"] == "cap"}
    policies = {}
    with tarfile.open(archive) as tar:
        for case in plan["cases"]:
            if case["method"] != "cap":
                continue
            task = case["task"]
            check(task not in policies and case["seed"] == 0 and case["effort"] == "high", "selection")
            directory = case["id"] + "/episode/"
            result_bytes = tar.extractfile(directory + "result.json").read()
            check(hashlib.sha256(result_bytes).hexdigest() == audit[task]["result_sha256"], "result")
            result = json.loads(result_bytes)
            name = "workspace/cell_001.py"
            code = tar.extractfile(directory + name).read()
            digest = hashlib.sha256(code).hexdigest()
            check(
                result["case"] == case
                and result["evidence_sha256"][name] == digest
                and audit[task]["roles"] == {"policy_generation": 1},
                "executed development program",
            )
            path = RELEASE / "policies" / (task + ".py")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(code)
            policies[task] = dict(
                sha256=digest,
                development_case=case["id"],
                member=directory + name,
                requests=1,
                tokens=audit[task]["usage"]["total_tokens"]["known_sum"],
            )
    check(len(policies) == 10, "ten tasks")
    save(
        RELEASE / "protocol.json",
        dict(
            selection="All ten unique seed-0 CaP-high cells from development v2, irrespective of outcome; no edits, retries or selection using formal verdicts.",
            comparison="Post-hoc paired descriptive supplement to B0 CaP-high, using fresh process and live public state for each frozen deployment. Both / frozen only / fresh only / neither per task.",
            seeds=list(range(871000, 871010)),
            development_archive_sha256=sha(archive),
            formal_analysis_sha256=sha(ANALYSIS),
            programs=policies,
        ),
    )


def pairs():
    plan = read(RELEASE / "protocol.json")
    check(sha(ANALYSIS) == plan["formal_analysis_sha256"], "comparison analysis")
    selected = []
    for batch in read(ANALYSIS)["batch_provenance"]:
        if not batch["batch_id"].endswith("_B0"):
            continue
        audit = FORMAL / "batches" / batch["batch_id"] / "audit.json"
        check(sha(audit) == batch["audit_sha256"], "batch changed")
        for row in read(audit)["rows"]:
            c = row["case"]
            if c["method"] == "cap" and c["effort"] == "high":
                check(
                    c["condition"] == "clean"
                    and type(row["native_success"]) is bool
                    and row["requests"] == 1
                    and not row["infrastructure_failure"],
                    "formal pair",
                )
                selected.append((c["task"], c["seed"], row, batch["batch_id"]))
    expected = {(t, s) for t in plan["programs"] for s in plan["seeds"]}
    check(
        len(selected) == len(expected) == 100 and {(t, s) for t, s, _, _ in selected} == expected,
        "scene coverage",
    )
    return sorted(selected)


def execute(job):
    import repro.code_as_action
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.openai_runtime import _execute_with_deadline
    from repro.paired.scene import capture_initial_state, pinned_rng
    from repro.paired.suite import runtime_environment
    from repro.deployment.measurement import Recorder
    from repro.stress.scenarios import specification
    from repro.agent_evaluation.transport import encode

    task, seed, row, batch, scratch = job
    signal.alarm(960)
    folder = scratch / (task + "_" + str(seed))
    folder.mkdir()
    cell = host.Cell(task, seed=seed).with_budget()
    with pinned_rng(seed) if task == "ActiveTrack" else contextlib.nullcontext():
        backend, _ = host.boot(cell, folder)
    try:
        card = host.dump_card(backend, cell, folder)
        identity = capture_initial_state(
            backend,
            task=task,
            seed=seed,
            trajectory_seed=seed,
            images=card.images,
            out_dir=folder / "diagnostics",
        )
        identity = {k: identity[k] for k in FIELDS}
        runtime_hash = hashlib.sha256(encode(runtime_environment())).hexdigest()
        check(all(v == row["pairing"][k] for k, v in identity.items()), f"scene mismatch {task} {seed}")
        check(runtime_hash == row["pairing"]["runtime_sha256"], "runtime mismatch")
        recorder = Recorder(backend, specification("clean"))
        workspace = folder / "workspace"
        workspace.mkdir()
        robo = host.robot_cls_for(task)(backend)
        toolkit = ArmToolkit(
            robo, arm="cells", workspace=workspace, feedback="pure", images="on-demand", max_turns=None
        )
        path = RELEASE / "policies" / (task + ".py")
        digest = sha(path)
        check(digest == read(RELEASE / "protocol.json")["programs"][task]["sha256"], "policy changed")
        os.chdir(workspace)
        result = _execute_with_deadline(
            toolkit,
            "python",
            {"code": path.read_bytes().decode()},
            900,
            lambda: robo._stop_episode("timeout"),
        )
        status = (
            "policy_error" if any(k in result.result for k in ("error", "exception")) else "completed"
        )
        toolkit.execute_tool(
            "finish", {"status": "unknown", "summary": "CaP policy execution ended: " + status}
        )
        check(sha(workspace / "cell_001.py") == digest, "executed code mismatch")
        final = recorder.states()
        success = bool(backend.solved())
        steps = backend.env_steps()
        check(
            all(
                bool(s["success"] or (task == "ActiveTrack" and s["truncated"] and not s["lost"]))
                == success
                and s["step"] == steps
                for s in final
            ),
            "verdict mismatch",
        )

        # Keep primitive boundaries for independent inspection of discordant trajectories.
        def state(s):
            return {
                k: s[k]
                for k in ("step", "holding", "success", "truncated", "lost", "achieved_goal")
                if k in s
            }

        trace = [
            {"tool": p["name"], "after": [state(s) for s in p["after"]]} for p in recorder.primitives
        ]
        receipt = dict(
            task=task,
            seed=seed,
            policy_sha256=digest,
            initial=identity,
            runtime_sha256=runtime_hash,
            frozen_success=success,
            frozen_steps=steps,
            status=status,
            final=[state(s) for s in final],
            fresh_success=row["native_success"],
            fresh_steps=row["env_steps"],
            batch=batch,
            fresh_result_sha256=row["result_sha256"],
            fresh_case=row["case"]["id"],
            trace=trace,
        )
        save(folder / "receipt.json", receipt)
        return receipt
    finally:
        os.chdir(ROOT)
        backend.close()
        signal.alarm(0)


def run(workers):
    import repro.code_as_action
    from pyrualean.hosts import surrol_native
    from repro.deployment.measurement import Recorder

    with tempfile.TemporaryDirectory() as tmp:
        jobs = [(t, s, r, b, Path(tmp)) for t, s, r, b in pairs()]
        with mp.get_context("fork").Pool(workers, maxtasksperchild=1) as pool:
            rows = []
            completed = pool.imap_unordered(execute, jobs, chunksize=1)
            for _ in jobs:
                rows.append(completed.next(timeout=1020))
                if len(rows) % 10 == 0:
                    print(f"{len(rows)}/100 complete", flush=True)
        save(RELEASE / "pairs.json", sorted(rows, key=lambda r: (r["task"], r["seed"])))
    summarize()


def checked_summary():
    receipts = read(RELEASE / "pairs.json")
    source = {(t, s): (r, b) for t, s, r, b in pairs()}
    protocol = read(RELEASE / "protocol.json")
    fresh_requests = sum(r["requests"] for r, b in source.values())
    fresh_tokens = sum(r["meter_usage"]["total_tokens"]["known_sum"] for r, b in source.values())
    names = ("both", "frozen_only", "fresh_only", "neither")
    summary = {}
    for row in receipts:
        task = row["task"]
        ref, batch = source.pop((task, row["seed"]))
        check(
            row["batch"] == batch
            and row["fresh_case"] == ref["case"]["id"]
            and row["runtime_sha256"] == ref["pairing"]["runtime_sha256"],
            "pair identity",
        )
        check(
            type(row["frozen_success"]) is bool
            and bool(row["final"])
            and all(
                bool(s["success"] or (task == "ActiveTrack" and s["truncated"] and not s["lost"]))
                == row["frozen_success"]
                and s["step"] == row["frozen_steps"]
                for s in row["final"]
            ),
            "saved verdict",
        )
        check(
            row["initial"] == {k: ref["pairing"][k] for k in FIELDS}
            and row["fresh_result_sha256"] == ref["result_sha256"]
            and row["fresh_success"] == ref["native_success"]
            and row["policy_sha256"] == protocol["programs"][task]["sha256"]
            and row["policy_sha256"] == sha(RELEASE / "policies" / (task + ".py")),
            "receipt mismatch",
        )
        category = names[2 * int(not row["frozen_success"]) + int(not row["fresh_success"])]
        counts = summary.setdefault(task, dict.fromkeys(names, 0))
        counts[category] += 1
    check(not source and len(receipts) == 100, "incomplete supplement")
    return dict(
        tasks=summary,
        total={k: sum(v[k] for v in summary.values()) for k in names},
        fresh_requests=fresh_requests,
        fresh_total_tokens=fresh_tokens,
        development_requests=sum(p["requests"] for p in protocol["programs"].values()),
        development_total_tokens=sum(p["tokens"] for p in protocol["programs"].values()),
        deployment_model_requests=0,
        protocol_sha256=sha(RELEASE / "protocol.json"),
        pairs_sha256=sha(RELEASE / "pairs.json"),
    )


def summarize():
    result = checked_summary()
    save(RELEASE / "summary.json", result)
    print(json.dumps(result["total"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "summarize"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.action == "freeze":
        freeze()
    elif args.action == "run":
        run(args.workers)
    else:
        summarize()
